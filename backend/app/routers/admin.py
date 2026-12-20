from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_user, require_admin
from app.database import get_db
from app.models.claim import Claim, Notification
from app.models.item import FoundItem, LostItem
from app.models.match import Match
from app.models.user import User
from app.schemas.item import FoundItemDetailOut, ItemStatus, LostItemDetailOut
from app.schemas.user import UserOut, UserStatusUpdate
from app.utils.file_upload import delete_upload_image

router = APIRouter(tags=["Admin & Dashboard"])


class ReportStatusUpdate(BaseModel):
    status: ItemStatus


@router.get("/api/dashboard/summary")
def user_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return personalized statistics and recent activity for the logged-in user."""
    total_lost = db.query(LostItem).filter(LostItem.user_id == current_user.id).count()
    total_found = db.query(FoundItem).filter(FoundItem.user_id == current_user.id).count()
    resolved_lost = (
        db.query(LostItem).filter(LostItem.user_id == current_user.id, LostItem.status == "Resolved").count()
    )
    resolved_found = (
        db.query(FoundItem).filter(FoundItem.user_id == current_user.id, FoundItem.status == "Resolved").count()
    )
    potential_matches = (
        db.query(Match)
        .join(Match.lost_item)
        .join(Match.found_item)
        .filter(or_(LostItem.user_id == current_user.id, FoundItem.user_id == current_user.id))
        .count()
    )
    unread_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id, Notification.is_read.is_(False))
        .count()
    )
    pending_claims = (
        db.query(Claim)
        .filter(Claim.claimant_id == current_user.id, Claim.status == "Pending")
        .count()
    )

    recent_lost = (
        db.query(LostItem)
        .filter(LostItem.user_id == current_user.id)
        .order_by(desc(LostItem.created_at))
        .limit(5)
        .all()
    )
    recent_found = (
        db.query(FoundItem)
        .filter(FoundItem.user_id == current_user.id)
        .order_by(desc(FoundItem.created_at))
        .limit(5)
        .all()
    )
    recent_notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(desc(Notification.created_at))
        .limit(5)
        .all()
    )

    activities: list[dict[str, Any]] = []
    for item in recent_lost:
        activities.append(
            {
                "type": "lost_report",
                "title": f"Lost: {item.item_name}",
                "subtitle": f"{item.location} • {item.status}",
                "timestamp": item.created_at,
            }
        )
    for item in recent_found:
        activities.append(
            {
                "type": "found_report",
                "title": f"Found: {item.item_name}",
                "subtitle": f"{item.location} • {item.status}",
                "timestamp": item.created_at,
            }
        )
    for notif in recent_notifications:
        activities.append(
            {
                "type": "notification",
                "title": notif.title,
                "subtitle": notif.message,
                "timestamp": notif.created_at,
            }
        )
    activities.sort(key=lambda a: a["timestamp"], reverse=True)

    return {
        "total_lost_reports": total_lost,
        "total_found_reports": total_found,
        "potential_matches": potential_matches,
        "resolved_reports": resolved_lost + resolved_found,
        "unread_notifications": unread_notifications,
        "pending_claims": pending_claims,
        "recent_activities": activities[:8],
    }


@router.get("/api/admin/users", response_model=list[UserOut])
def admin_list_users(
    search: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(User)
    if search:
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(User.username).like(term),
                func.lower(User.full_name).like(term),
                func.lower(User.email).like(term),
            )
        )
    return query.order_by(desc(User.created_at)).all()


@router.patch("/api/admin/users/{user_id}/status", response_model=UserOut)
def admin_update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    if target.id == admin_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrators cannot deactivate their own account.",
        )

    if target.role == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator accounts cannot be suspended via this endpoint.",
        )

    target.is_active = payload.is_active
    db.commit()
    db.refresh(target)
    return target


@router.get("/api/admin/reports")
def admin_list_reports(
    report_type: Optional[Literal["lost", "found"]] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    search: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    lost_items = []
    found_items = []

    if report_type in (None, "lost"):
        lq = db.query(LostItem).options(joinedload(LostItem.user))
        if status_filter:
            lq = lq.filter(LostItem.status == status_filter)
        if search:
            term = f"%{search.strip().lower()}%"
            lq = lq.filter(
                or_(
                    func.lower(LostItem.item_name).like(term),
                    func.lower(LostItem.location).like(term),
                    func.lower(LostItem.description).like(term),
                )
            )
        for row in lq.order_by(desc(LostItem.created_at)).all():
            item = LostItemDetailOut.model_validate(row)
            item.reporter_username = row.user.username if row.user else None
            lost_items.append(item)

    if report_type in (None, "found"):
        fq = db.query(FoundItem).options(joinedload(FoundItem.user))
        if status_filter:
            fq = fq.filter(FoundItem.status == status_filter)
        if search:
            term = f"%{search.strip().lower()}%"
            fq = fq.filter(
                or_(
                    func.lower(FoundItem.item_name).like(term),
                    func.lower(FoundItem.location).like(term),
                    func.lower(FoundItem.description).like(term),
                )
            )
        for row in fq.order_by(desc(FoundItem.created_at)).all():
            item = FoundItemDetailOut.model_validate(row)
            item.reporter_username = row.user.username if row.user else None
            found_items.append(item)

    return {"lost_items": lost_items, "found_items": found_items}


@router.patch("/api/admin/reports/{item_type}/{item_id}/status")
def admin_update_report_status(
    item_type: Literal["lost", "found"],
    item_id: int,
    payload: ReportStatusUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    model = LostItem if item_type == "lost" else FoundItem
    item = db.query(model).filter(model.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    item.status = payload.status
    db.commit()
    return {"detail": "Report status updated.", "id": item.id, "status": item.status}


@router.delete("/api/admin/reports/{item_type}/{item_id}")
def admin_delete_report(
    item_type: Literal["lost", "found"],
    item_id: int,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    model = LostItem if item_type == "lost" else FoundItem
    item = db.query(model).filter(model.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    image_path = item.image_path
    db.delete(item)
    db.commit()
    delete_upload_image(image_path)
    return {"detail": "Report deleted by administrator."}


@router.get("/api/admin/statistics")
def admin_statistics(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return {
        "total_users": db.query(User).filter(User.role == "user").count(),
        "total_administrators": db.query(User).filter(User.role == "admin").count(),
        "active_accounts": db.query(User).filter(User.is_active.is_(True)).count(),
        "total_lost_reports": db.query(LostItem).count(),
        "total_found_reports": db.query(FoundItem).count(),
        "resolved_lost_reports": db.query(LostItem).filter(LostItem.status == "Resolved").count(),
        "resolved_found_reports": db.query(FoundItem).filter(FoundItem.status == "Resolved").count(),
        "total_matches": db.query(Match).count(),
        "strong_matches": db.query(Match).filter(Match.similarity_score >= 80.0).count(),
        "pending_claims": db.query(Claim).filter(Claim.status == "Pending").count(),
        "approved_claims": db.query(Claim).filter(Claim.status == "Approved").count(),
        "rejected_claims": db.query(Claim).filter(Claim.status == "Rejected").count(),
    }
