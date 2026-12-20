from typing import Optional

from sqlalchemy.orm import Session

from app.models.claim import Notification


def create_notification(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    commit: bool = False,
) -> Notification:
    """Create an in-app notification for a user."""
    notification = Notification(
        user_id=user_id,
        title=title[:160],
        message=message,
        is_read=False,
    )
    db.add(notification)
    if commit:
        db.commit()
        db.refresh(notification)
    return notification


def notify_match_found(
    db: Session,
    *,
    lost_user_id: int,
    found_user_id: int,
    lost_item_name: str,
    found_item_name: str,
    similarity_score: float,
    match_category: str,
) -> None:
    """Notify both item owners when a potential AI match is discovered."""
    create_notification(
        db,
        user_id=lost_user_id,
        title=f"{match_category}: {lost_item_name}",
        message=(
            f"A found item ('{found_item_name}') matched your lost report '{lost_item_name}' "
            f"with a {similarity_score:.1f}% AI similarity score. Review the match details to express interest or submit a claim."
        ),
    )
    if found_user_id != lost_user_id:
        create_notification(
            db,
            user_id=found_user_id,
            title=f"{match_category}: {found_item_name}",
            message=(
                f"Your found item ('{found_item_name}') matched a lost report ('{lost_item_name}') "
                f"with a {similarity_score:.1f}% AI similarity score."
            ),
        )
