import json
import logging
import os
import re
import threading
from datetime import date
from typing import Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.item import FoundItem, LostItem
from app.models.match import Match
from app.services.notification_service import notify_match_found

logger = logging.getLogger(__name__)

_model_lock = threading.Lock()
_cached_model = None
_model_attempted = False
_model_failed = False

STOPWORDS = {
    "a", "an", "the", "near", "close", "to", "at", "in", "on", "by", "of", "with",
    "and", "or", "from", "around", "outside", "inside", "my", "lost", "found",
}

COLOUR_GROUPS = {
    "black": {"black", "charcoal", "ebony", "dark", "onyx", "jet"},
    "brown": {"brown", "dark brown", "light brown", "tan", "leather", "camel", "chestnut", "mahogany", "chocolate"},
    "blue": {"blue", "navy", "dark blue", "light blue", "sky blue", "teal", "cobalt", "denim"},
    "red": {"red", "maroon", "burgundy", "crimson", "scarlet", "wine", "rose"},
    "white": {"white", "cream", "ivory", "beige", "off-white", "pearl"},
    "grey": {"grey", "gray", "silver", "slate", "ash"},
    "green": {"green", "olive", "emerald", "forest", "mint", "lime"},
    "yellow": {"yellow", "gold", "golden", "mustard", "amber"},
    "purple": {"purple", "violet", "lavender", "plum"},
    "orange": {"orange", "peach", "coral"},
    "pink": {"pink", "magenta", "rose"},
}

DARK_NEUTRALS = {"black", "charcoal", "dark brown", "brown", "navy", "dark grey", "dark gray"}


def _get_sentence_transformer():
    """Load and cache the SentenceTransformer model safely; return None if unavailable."""
    global _cached_model, _model_attempted, _model_failed
    settings = get_settings()
    if not settings.AI_ENABLE_MODEL:
        return None
    if _cached_model is not None:
        return _cached_model
    if _model_failed:
        return None

    # Avoid blocking an HTTP request if background warm-up is still downloading weights.
    if not _model_lock.acquire(blocking=False):
        return None

    try:
        if _cached_model is not None:
            return _cached_model
        if _model_failed:
            return None
        _model_attempted = True
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        from sentence_transformers import SentenceTransformer

        _cached_model = SentenceTransformer(settings.AI_MODEL_NAME)
        logger.info("Loaded SentenceTransformer model: %s", settings.AI_MODEL_NAME)
        return _cached_model
    except Exception as exc:
        _model_failed = True
        logger.warning(
            "SentenceTransformer model '%s' unavailable (%s). Falling back to TF-IDF cosine similarity.",
            settings.AI_MODEL_NAME,
            exc,
        )
        return None
    finally:
        _model_lock.release()


def warm_up_model_in_background() -> None:
    """Preload the SentenceTransformer model in a background daemon thread at startup."""
    settings = get_settings()
    if not settings.AI_ENABLE_MODEL or _cached_model is not None or _model_failed:
        return
    thread = threading.Thread(target=_get_sentence_transformer, daemon=True, name="ai-model-warmup")
    thread.start()


def _tokenize(text: str) -> set[str]:
    tokens = set(re.findall(r"[a-z0-9]+", (text or "").lower()))
    return {t for t in tokens if t not in STOPWORDS and len(t) > 1}


def _compute_description_similarities(
    lost_texts: List[str],
    found_texts: List[str],
) -> Tuple[np.ndarray, str]:
    """Compute pairwise cosine similarity matrix [len(lost) x len(found)] in [0, 1]."""
    model = _get_sentence_transformer()
    if model is not None:
        try:
            lost_emb = model.encode(lost_texts, normalize_embeddings=True)
            found_emb = model.encode(found_texts, normalize_embeddings=True)
            matrix = cosine_similarity(lost_emb, found_emb)
            return np.clip(matrix, 0.0, 1.0), "sentence-transformers"
        except Exception as exc:
            logger.warning("SentenceTransformer encoding failed (%s); using TF-IDF fallback.", exc)

    # Fallback: combined word + char_wb TF-IDF cosine similarity + token overlap boost
    corpus = lost_texts + found_texts
    try:
        word_vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        word_mat = word_vec.fit_transform(corpus)
        word_sim = cosine_similarity(word_mat[: len(lost_texts)], word_mat[len(lost_texts) :])
    except ValueError:
        word_sim = np.zeros((len(lost_texts), len(found_texts)))

    char_vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5))
    char_mat = char_vec.fit_transform(corpus)
    char_sim = cosine_similarity(char_mat[: len(lost_texts)], char_mat[len(lost_texts) :])

    combined = np.clip(0.65 * word_sim + 0.35 * char_sim, 0.0, 1.0)
    return combined, "tfidf-fallback"


def _category_similarity(cat_a: str, cat_b: str) -> Tuple[float, str]:
    a = (cat_a or "").strip().lower()
    b = (cat_b or "").strip().lower()
    if a == b and a:
        return 1.0, f"Exact category match ({cat_a})"
    related_pairs = {
        frozenset({"wallets and purses", "bags"}),
        frozenset({"wallets and purses", "accessories"}),
        frozenset({"accessories", "jewellery"}),
        frozenset({"electronics", "accessories"}),
        frozenset({"documents", "wallets and purses"}),
    }
    if frozenset({a, b}) in related_pairs:
        return 0.5, f"Related categories ({cat_a} / {cat_b})"
    return 0.0, f"Different categories ({cat_a} vs {cat_b})"


def _colour_similarity(col_a: str, col_b: str) -> Tuple[float, str]:
    a = (col_a or "").strip().lower()
    b = (col_b or "").strip().lower()
    if not a or not b:
        return 0.0, "Colour information incomplete"
    if a == b:
        return 1.0, f"Exact colour match ({col_a})"
    if a in b or b in a:
        return 0.85, f"Closely matching colour ({col_a} / {col_b})"

    for group, members in COLOUR_GROUPS.items():
        if any(m in a for m in members) and any(m in b for m in members):
            return 0.80, f"Same {group} colour family ({col_a} / {col_b})"

    if any(d in a for d in DARK_NEUTRALS) and any(d in b for d in DARK_NEUTRALS):
        return 0.65, f"Similar dark neutral tones ({col_a} / {col_b})"

    return 0.0, f"Different colours ({col_a} vs {col_b})"


def _location_similarity(loc_a: str, loc_b: str) -> Tuple[float, str]:
    a = (loc_a or "").strip().lower()
    b = (loc_b or "").strip().lower()
    if not a or not b:
        return 0.0, "Location information incomplete"
    if a == b:
        return 1.0, f"Exact location match ({loc_a})"
    if a in b or b in a:
        return 0.85, f"Overlapping location ({loc_a} / {loc_b})"

    tokens_a = _tokenize(a)
    tokens_b = _tokenize(b)
    if not tokens_a or not tokens_b:
        return 0.0, f"Different locations ({loc_a} vs {loc_b})"

    shared = tokens_a & tokens_b
    if not shared:
        return 0.0, f"Different locations ({loc_a} vs {loc_b})"

    jaccard = len(shared) / len(tokens_a | tokens_b)
    containment = len(shared) / min(len(tokens_a), len(tokens_b))
    score = min(1.0, 0.5 * jaccard + 0.5 * containment)
    return score, f"Shared location keywords: {', '.join(sorted(shared))}"


def _date_similarity(lost_date: date, found_date: date) -> Tuple[float, str]:
    diff = (found_date - lost_date).days
    abs_diff = abs(diff)
    if diff >= 0:
        if abs_diff == 0:
            return 1.0, "Reported on the exact same date"
        if abs_diff <= 2:
            return 0.95, f"Found {abs_diff} day(s) after the lost date"
        if abs_diff <= 30:
            score = max(0.1, 1.0 - (abs_diff / 35.0))
            return score, f"Found {abs_diff} days after the lost date"
        return 0.0, f"Reported {abs_diff} days apart"
    else:
        # Found date before lost date (possible minor date estimate error if within 3 days)
        if abs_diff <= 3:
            return 0.6, f"Dates are within {abs_diff} day(s)"
        return 0.0, f"Found date is {abs_diff} days before reported lost date"


def classify_score(score: float) -> str:
    if score >= 80.0:
        return "Strong potential match"
    if score >= 60.0:
        return "Possible match"
    return "Low similarity"


def evaluate_pair(
    lost: LostItem,
    found: FoundItem,
    desc_sim: float,
    engine_mode: str,
) -> Tuple[float, str, List[str]]:
    settings = get_settings()
    w_desc = settings.MATCH_WEIGHT_DESCRIPTION
    w_cat = settings.MATCH_WEIGHT_CATEGORY
    w_col = settings.MATCH_WEIGHT_COLOUR
    w_loc = settings.MATCH_WEIGHT_LOCATION
    w_date = settings.MATCH_WEIGHT_DATE
    total_w = w_desc + w_cat + w_col + w_loc + w_date
    if total_w <= 0:
        total_w = 1.0

    cat_sim, cat_reason = _category_similarity(lost.category, found.category)
    col_sim, col_reason = _colour_similarity(lost.colour, found.colour)
    loc_sim, loc_reason = _location_similarity(lost.location, found.location)
    date_sim, date_reason = _date_similarity(lost.lost_date, found.found_date)

    # Boost semantic description score slightly when TF-IDF fallback is active on short texts
    # while keeping strictly bounded in [0, 1]
    effective_desc_sim = float(np.clip(desc_sim, 0.0, 1.0))
    if engine_mode == "tfidf-fallback":
        tokens_l = _tokenize(f"{lost.item_name} {lost.description}")
        tokens_f = _tokenize(f"{found.item_name} {found.description}")
        if tokens_l and tokens_f:
            overlap = len(tokens_l & tokens_f) / min(len(tokens_l), len(tokens_f))
            effective_desc_sim = float(np.clip(max(effective_desc_sim, 0.55 * effective_desc_sim + 0.45 * overlap), 0.0, 1.0))

    weighted = (
        w_desc * effective_desc_sim
        + w_cat * cat_sim
        + w_col * col_sim
        + w_loc * loc_sim
        + w_date * date_sim
    ) / total_w

    final_score = round(float(weighted * 100.0), 2)
    category_label = classify_score(final_score)

    mode_label = "SentenceTransformer cosine similarity" if engine_mode == "sentence-transformers" else "TF-IDF cosine fallback"
    reasons = [
        f"Description similarity: {effective_desc_sim * 100:.1f}% ({mode_label})",
        cat_reason,
        col_reason,
        loc_reason,
        date_reason,
    ]
    return final_score, category_label, reasons


def _upsert_matches(
    db: Session,
    lost_items: List[LostItem],
    found_items: List[FoundItem],
    min_score: float,
) -> Tuple[int, int, int, str, List[Match]]:
    if not lost_items or not found_items:
        return 0, 0, 0, "idle", []

    lost_texts = [f"{l.item_name}. {l.description} Location: {l.location}" for l in lost_items]
    found_texts = [f"{f.item_name}. {f.description} Location: {f.location}" for f in found_items]
    sim_matrix, engine_mode = _compute_description_similarities(lost_texts, found_texts)

    lost_ids = [l.id for l in lost_items]
    found_ids = [f.id for f in found_items]
    existing_rows = (
        db.query(Match)
        .filter(Match.lost_item_id.in_(lost_ids), Match.found_item_id.in_(found_ids))
        .all()
    )
    existing_map: Dict[Tuple[int, int], Match] = {
        (m.lost_item_id, m.found_item_id): m for m in existing_rows
    }

    created = 0
    updated = 0
    evaluated = 0
    touched_matches: List[Match] = []

    for i, lost in enumerate(lost_items):
        for j, found in enumerate(found_items):
            evaluated += 1
            score, match_cat, reasons = evaluate_pair(lost, found, float(sim_matrix[i, j]), engine_mode)
            key = (lost.id, found.id)
            existing = existing_map.get(key)

            if score < min_score and existing is None:
                continue

            reasons_json = json.dumps(reasons)
            if existing is not None:
                if existing.status != "Resolved":
                    was_low = existing.similarity_score < 60.0
                    existing.similarity_score = score
                    existing.match_category = match_cat
                    existing.matching_reasons = reasons_json
                    updated += 1
                    if was_low and score >= 60.0:
                        notify_match_found(
                            db,
                            lost_user_id=lost.user_id,
                            found_user_id=found.user_id,
                            lost_item_name=lost.item_name,
                            found_item_name=found.item_name,
                            similarity_score=score,
                            match_category=match_cat,
                        )
                touched_matches.append(existing)
            else:
                match = Match(
                    lost_item_id=lost.id,
                    found_item_id=found.id,
                    similarity_score=score,
                    match_category=match_cat,
                    matching_reasons=reasons_json,
                    status="Suggested",
                )
                db.add(match)
                db.flush()
                created += 1
                touched_matches.append(match)

                if score >= 60.0:
                    if lost.status == "Active":
                        lost.status = "Matched"
                    if found.status == "Active":
                        found.status = "Matched"
                    notify_match_found(
                        db,
                        lost_user_id=lost.user_id,
                        found_user_id=found.user_id,
                        lost_item_name=lost.item_name,
                        found_item_name=found.item_name,
                        similarity_score=score,
                        match_category=match_cat,
                    )

    db.commit()
    return created, updated, evaluated, engine_mode, touched_matches


def run_matching_all(
    db: Session,
    *,
    lost_item_id: Optional[int] = None,
    found_item_id: Optional[int] = None,
    min_score: Optional[float] = None,
) -> Tuple[int, int, int, str, List[Match]]:
    settings = get_settings()
    threshold = settings.MATCH_MIN_THRESHOLD if min_score is None else min_score

    lost_q = db.query(LostItem).options(joinedload(LostItem.user)).filter(LostItem.status.in_(["Active", "Matched"]))
    found_q = db.query(FoundItem).options(joinedload(FoundItem.user)).filter(FoundItem.status.in_(["Active", "Matched"]))

    if lost_item_id is not None:
        lost_q = lost_q.filter(LostItem.id == lost_item_id)
    if found_item_id is not None:
        found_q = found_q.filter(FoundItem.id == found_item_id)

    return _upsert_matches(db, lost_q.all(), found_q.all(), threshold)


def run_matching_for_lost_item(db: Session, lost_item_id: int) -> None:
    run_matching_all(db, lost_item_id=lost_item_id)


def run_matching_for_found_item(db: Session, found_item_id: int) -> None:
    run_matching_all(db, found_item_id=found_item_id)


def create_manual_match(db: Session, lost: LostItem, found: FoundItem) -> Match:
    existing = (
        db.query(Match)
        .filter(Match.lost_item_id == lost.id, Match.found_item_id == found.id)
        .first()
    )
    if existing:
        return existing

    sim_matrix, engine_mode = _compute_description_similarities(
        [f"{lost.item_name}. {lost.description} Location: {lost.location}"],
        [f"{found.item_name}. {found.description} Location: {found.location}"],
    )
    score, match_cat, reasons = evaluate_pair(lost, found, float(sim_matrix[0, 0]), engine_mode)
    reasons.append("Manually linked for review")
    match = Match(
        lost_item_id=lost.id,
        found_item_id=found.id,
        similarity_score=score,
        match_category=match_cat,
        matching_reasons=json.dumps(reasons),
        status="Suggested",
    )
    db.add(match)
    if lost.status == "Active":
        lost.status = "Matched"
    if found.status == "Active":
        found.status = "Matched"
    db.flush()

    notify_match_found(
        db,
        lost_user_id=lost.user_id,
        found_user_id=found.user_id,
        lost_item_name=lost.item_name,
        found_item_name=found.item_name,
        similarity_score=score,
        match_category=match_cat,
    )
    db.commit()
    db.refresh(match)
    return match
