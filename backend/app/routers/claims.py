from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user, require_admin
from app.database import get_db
from app.models.claim import Claim
from app.models.item import FoundItem, LostItem
from app.models.match import Match
from app.models.user import User
from app.schemas.claim import ClaimCreate, ClaimOut, ClaimReview
from app.services.notification_service import create_notification

router = APIRouter(prefix="/api/claims", tags=["Ownership Claims"])


def _serialize_claim(claim: Claim, *, include_private: bool) -> ClaimOut:
    return ClaimOut(
        id=claim.id,
        match_id=claim.match_id,
        claimant_id=claim.claimant_id,
        claimant_username=claim.claimant.username if claim.claimant else None,
        claimant_full_name=claim.claimant.full_name if claim.claimant else None,
        private_verification_details=claim.private_verification_details if include_private else None,
        status=claim.status,
        reviewed_by=claim.reviewed_by,
        reviewer_username=claim.reviewer.username if claim.reviewer else None,
        reviewed_at=claim.reviewed_at,
        review_notes=claim.review_notes,
        created_at=claim.created_at,
        lost_item_name=claim.match.lost_item.item_name if claim.match and claim.match.lost_item else None,
        found_item_name=claim.match.found_item.item_name if claim.match and claim.match.found_item else None,
        similarity_score=claim.match.similarity_score if claim.match else None,
    )


def _claim_query(db: Session):
    return db.query(Claim).options(
        joinedload(Claim.claimant),
        joinedload(Claim.reviewer),
        joinedload(Claim.match).joinedload(Match.lost_item),
        joinedload(Claim.match).joinedload(Match.found_item),
    )


@router.post("", response_model=ClaimOut, status_code=status.HTTP_201_CREATED)
def submit_claim(
    payload: ClaimCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = (
        db.query(Match)
        .options(joinedload(Match.lost_item), joinedload(Match.found_item))
        .filter(Match.id == payload.match_id)
        .first()
    )
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")

    if match.status == "Resolved":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This match has already been resolved.",
        )

    existing_pending = (
        db.query(Claim)
        .filter(
            Claim.match_id == match.id,
            Claim.claimant_id == current_user.id,
            Claim.status == "Pending",
        )
        .first()
    )
    if existing_pending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have a pending ownership claim for this match.",
        )

    claim = Claim(
        match_id=match.id,
        claimant_id=current_user.id,
        private_verification_details=payload.private_verification_details.strip(),
        status="Pending",
    )
    db.add(claim)
    if match.status in ("Suggested", "Interested"):
        match.status = "Claimed"

    # Notify administrators about the new ownership claim (never include private details in notifications)
    admins = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).all()
    for admin in admins:
        create_notification(
            db,
            user_id=admin.id,
            title="New Ownership Claim Submitted",
            message=(
                f"User '{current_user.username}' submitted an ownership claim for "
                f"'{match.found_item.item_name}' (Match #{match.id}). Admin review required."
            ),
        )

    # Notify the finder without leaking private verification answers
    if match.found_item.user_id != current_user.id:
        create_notification(
            db,
            user_id=match.found_item.user_id,
            title="Ownership Claim Submitted",
            message=(
                f"An ownership claim has been submitted for your found report '{match.found_item.item_name}'. "
                "An administrator will review and verify ownership."
            ),
        )

    db.commit()
    loaded = _claim_query(db).filter(Claim.id == claim.id).first()
    return _serialize_claim(loaded, include_private=True)


@router.get("", response_model=List[ClaimOut])
def list_claims(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = _claim_query(db)
    if current_user.role != "admin":
        query = query.filter(Claim.claimant_id == current_user.id)

    rows = query.order_by(desc(Claim.created_at), desc(Claim.id)).all()
    return [_serialize_claim(row, include_private=True) for row in rows]


@router.get("/{claim_id}", response_model=ClaimOut)
def get_claim(
    claim_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    claim = _claim_query(db).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ownership claim not found.")

    if current_user.role != "admin" and claim.claimant_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to view this ownership claim.",
        )

    return _serialize_claim(claim, include_private=True)


@router.patch("/{claim_id}/review", response_model=ClaimOut)
def review_claim(
    claim_id: int,
    payload: ClaimReview,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    claim = _claim_query(db).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ownership claim not found.")

    if claim.claimant_id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrators cannot review their own ownership claims.",
        )

    if claim.status != "Pending":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This claim has already been {claim.status.lower()}.",
        )

    claim.status = payload.status
    claim.reviewed_by = admin_user.id
    claim.reviewed_at = datetime.now(timezone.utc)
    claim.review_notes = payload.review_notes.strip() if payload.review_notes else None

    if payload.status == "Approved":
        claim.match.status = "Resolved"
        claim.match.lost_item.status = "Resolved"
        claim.match.found_item.status = "Resolved"

        create_notification(
            db,
            user_id=claim.claimant_id,
            title="Ownership Claim Approved",
            message=(
                f"Your ownership claim for '{claim.match.found_item.item_name}' was approved by an administrator. "
                "You can now coordinate recovery via the match details."
            ),
        )
        if claim.match.found_item.user_id != claim.claimant_id:
            create_notification(
                db,
                user_id=claim.match.found_item.user_id,
                title="Found Item Ownership Verified",
                message=(
                    f"An administrator verified and approved the ownership claim for your found report "
                    f"'{claim.match.found_item.item_name}'."
                ),
            )
    else:
        # Reopen match status if no other pending claims remain
        other_pending = (
            db.query(Claim)
            .filter(Claim.match_id == claim.match_id, Claim.id != claim.id, Claim.status == "Pending")
            .count()
        )
        if other_pending == 0 and claim.match.status == "Claimed":
            claim.match.status = "Interested" if (claim.match.lost_owner_interested or claim.match.found_owner_interested) else "Suggested"

        create_notification(
            db,
            user_id=claim.claimant_id,
            title="Ownership Claim Rejected",
            message=(
                f"Your ownership claim for '{claim.match.found_item.item_name}' was not approved."
                + (f" Notes: {claim.review_notes}" if claim.review_notes else "")
            ),
        )

    db.commit()
    loaded = _claim_query(db).filter(Claim.id == claim.id).first()
    return _serialize_claim(loaded, include_private=True)
