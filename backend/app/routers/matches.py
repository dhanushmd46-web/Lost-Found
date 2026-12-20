import json
from typing import List, Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user
from app.database import get_db
from app.models.item import FoundItem, LostItem
from app.models.match import Match
from app.models.user import User
from app.schemas.item import FoundItemOut, LostItemOut
from app.schemas.match import MatchManualCreate, MatchOut, MatchRunRequest, MatchRunResponse
from app.services.matching_service import create_manual_match, run_matching_all
from app.services.notification_service import create_notification
from app.utils.item_query import serialize_public_item

router = APIRouter(prefix="/api/matches", tags=["AI Matching"])


def serialize_match(match: Match) -> MatchOut:
    try:
        reasons = json.loads(match.matching_reasons)
        if not isinstance(reasons, list):
            reasons = [str(reasons)]
    except (json.JSONDecodeError, TypeError):
        reasons = [match.matching_reasons] if match.matching_reasons else []

    lost_out = serialize_public_item(match.lost_item, LostItemOut)
    found_out = serialize_public_item(match.found_item, FoundItemOut)

    return MatchOut(
        id=match.id,
        lost_item_id=match.lost_item_id,
        found_item_id=match.found_item_id,
        similarity_score=match.similarity_score,
        match_category=match.match_category,
        matching_reasons=reasons,
        status=match.status,
        lost_owner_interested=match.lost_owner_interested,
        found_owner_interested=match.found_owner_interested,
        created_at=match.created_at,
        lost_item=lost_out,
        found_item=found_out,
    )


def _load_match_or_404(db: Session, match_id: int) -> Match:
    match = (
        db.query(Match)
        .options(
            joinedload(Match.lost_item).joinedload(LostItem.user),
            joinedload(Match.found_item).joinedload(FoundItem.user),
        )
        .filter(Match.id == match_id)
        .first()
    )
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")
    return match


def _assert_match_access(match: Match, user: User) -> None:
    if user.role == "admin":
        return
    if match.lost_item.user_id != user.id and match.found_item.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this match.",
        )


@router.post("/run", response_model=MatchRunResponse)
def run_ai_matching(
    payload: Optional[MatchRunRequest] = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = payload or MatchRunRequest()
    if current_user.role != "admin" and req.lost_item_id is None and req.found_item_id is None:
        # Regular users run matching scoped to their own active reports unless admin runs globally
        user_lost_ids = [r[0] for r in db.query(LostItem.id).filter(LostItem.user_id == current_user.id).all()]
        user_found_ids = [r[0] for r in db.query(FoundItem.id).filter(FoundItem.user_id == current_user.id).all()]
        created_total = 0
        updated_total = 0
        evaluated_total = 0
        engine_mode = "idle"
        all_touched: dict[int, Match] = {}

        for lid in user_lost_ids:
            c, u, e, mode, touched = run_matching_all(db, lost_item_id=lid, min_score=req.min_score)
            created_total += c
            updated_total += u
            evaluated_total += e
            if mode != "idle":
                engine_mode = mode
            for m in touched:
                all_touched[m.id] = m

        for fid in user_found_ids:
            c, u, e, mode, touched = run_matching_all(db, found_item_id=fid, min_score=req.min_score)
            created_total += c
            updated_total += u
            evaluated_total += e
            if mode != "idle":
                engine_mode = mode
            for m in touched:
                all_touched[m.id] = m

        loaded = [_load_match_or_404(db, mid) for mid in all_touched.keys()]
        return MatchRunResponse(
            matches_created=created_total,
            matches_updated=updated_total,
            total_evaluated=evaluated_total,
            engine_mode=engine_mode,
            matches=[serialize_match(m) for m in loaded],
        )

    c, u, e, mode, touched = run_matching_all(
        db,
        lost_item_id=req.lost_item_id,
        found_item_id=req.found_item_id,
        min_score=req.min_score,
    )
    loaded = [_load_match_or_404(db, m.id) for m in touched]
    return MatchRunResponse(
        matches_created=c,
        matches_updated=u,
        total_evaluated=e,
        engine_mode=mode,
        matches=[serialize_match(m) for m in loaded],
    )


@router.post("/manual", response_model=MatchOut, status_code=status.HTTP_201_CREATED)
def manual_match(
    payload: MatchManualCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lost = db.query(LostItem).options(joinedload(LostItem.user)).filter(LostItem.id == payload.lost_item_id).first()
    found = db.query(FoundItem).options(joinedload(FoundItem.user)).filter(FoundItem.id == payload.found_item_id).first()
    if not lost or not found:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lost or found report not found.")

    if current_user.role != "admin" and lost.user_id != current_user.id and found.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only manually link matches involving your own report.",
        )

    match = create_manual_match(db, lost, found)
    return serialize_match(_load_match_or_404(db, match.id))


@router.get("", response_model=List[MatchOut])
def list_matches(
    min_score: Optional[float] = Query(default=None, ge=0.0, le=100.0),
    match_category: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Match)
        .join(Match.lost_item)
        .join(Match.found_item)
        .options(
            joinedload(Match.lost_item).joinedload(LostItem.user),
            joinedload(Match.found_item).joinedload(FoundItem.user),
        )
    )

    if current_user.role != "admin":
        query = query.filter(
            or_(LostItem.user_id == current_user.id, FoundItem.user_id == current_user.id)
        )

    if min_score is not None:
        query = query.filter(Match.similarity_score >= min_score)
    if match_category:
        query = query.filter(Match.match_category == match_category)
    if status_filter:
        query = query.filter(Match.status == status_filter)

    rows = query.order_by(desc(Match.similarity_score), desc(Match.created_at)).all()
    return [serialize_match(r) for r in rows]


@router.get("/{match_id}", response_model=MatchOut)
def get_match(
    match_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = _load_match_or_404(db, match_id)
    _assert_match_access(match, current_user)
    return serialize_match(match)


@router.post("/{match_id}/interest", response_model=MatchOut)
def express_interest(
    match_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = _load_match_or_404(db, match_id)
    is_lost_owner = match.lost_item.user_id == current_user.id
    is_found_owner = match.found_item.user_id == current_user.id

    if not is_lost_owner and not is_found_owner and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the involved item reporters can express interest in this match.",
        )

    if is_lost_owner:
        match.lost_owner_interested = True
        if match.found_item.user_id != current_user.id:
            create_notification(
                db,
                user_id=match.found_item.user_id,
                title="Interest Expressed in Potential Match",
                message=(
                    f"The owner of '{match.lost_item.item_name}' expressed interest in your "
                    f"found item report '{match.found_item.item_name}' ({match.similarity_score:.1f}% match)."
                ),
            )
    if is_found_owner:
        match.found_owner_interested = True
        if match.lost_item.user_id != current_user.id:
            create_notification(
                db,
                user_id=match.lost_item.user_id,
                title="Finder Expressed Interest in Match",
                message=(
                    f"The finder of '{match.found_item.item_name}' confirmed potential interest "
                    f"regarding your lost item '{match.lost_item.item_name}'. You may submit an ownership claim."
                ),
            )

    if match.status == "Suggested":
        match.status = "Interested"

    db.commit()
    return serialize_match(_load_match_or_404(db, match_id))


@router.post("/{match_id}/recover", response_model=MatchOut)
def mark_item_recovered(
    match_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Allow an involved user (after an approved claim) or admin to mark the match recovered."""
    match = _load_match_or_404(db, match_id)
    _assert_match_access(match, current_user)

    has_approved_claim = any(c.status == "Approved" for c in match.claims)
    if current_user.role != "admin" and not has_approved_claim:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Items can only be marked recovered after an ownership claim is approved by an administrator.",
        )

    match.status = "Resolved"
    match.lost_item.status = "Resolved"
    match.found_item.status = "Resolved"
    db.commit()
    return serialize_match(_load_match_or_404(db, match_id))
