from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_optional_user, get_current_user
from app.database import get_db
from app.models.item import FoundItem
from app.models.match import Match
from app.models.user import User
from app.schemas.item import (
    FoundItemCreate,
    FoundItemDetailOut,
    FoundItemOut,
    FoundItemUpdate,
    FoundLiveLocationUpdate,
    PaginatedResponse,
)
from app.services.notification_service import create_notification
from app.utils.file_upload import delete_upload_image, save_upload_image
from app.utils.item_query import (
    can_view_private_details,
    parse_item_request,
    query_items,
    serialize_public_item,
    validate_schema,
)

router = APIRouter(prefix="/api/found-items", tags=["Found Items"])


def _run_matching_hook(db: Session, found_item_id: int) -> None:
    """Safely trigger incremental AI matching if matching_service is available."""
    try:
        from app.services.matching_service import run_matching_for_found_item

        run_matching_for_found_item(db, found_item_id)
    except ImportError:
        pass


@router.post("", response_model=FoundItemDetailOut, status_code=status.HTTP_201_CREATED)
async def create_found_item(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_data, image_file = await parse_item_request(request)
    payload = validate_schema(FoundItemCreate, raw_data)
    image_path = await save_upload_image(image_file)

    has_coords = payload.latitude is not None and payload.longitude is not None
    item = FoundItem(
        user_id=current_user.id,
        item_name=payload.item_name,
        category=payload.category,
        description=payload.description,
        colour=payload.colour,
        location=payload.location,
        found_date=payload.found_date,
        additional_identifying_details=payload.additional_identifying_details,
        image_path=image_path,
        latitude=payload.latitude,
        longitude=payload.longitude,
        live_location_enabled=payload.live_location_enabled,
        live_location_label=payload.live_location_label.strip() if payload.live_location_label else None,
        live_location_updated_at=datetime.now(timezone.utc) if (has_coords or payload.live_location_enabled) else None,
        status="Active",
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    _run_matching_hook(db, item.id)
    db.refresh(item)
    return serialize_public_item(item, FoundItemDetailOut)


@router.get("", response_model=PaginatedResponse[FoundItemOut])
def list_found_items(
    search: Optional[str] = Query(default=None, max_length=120),
    category: Optional[str] = Query(default=None, max_length=60),
    location: Optional[str] = Query(default=None, max_length=120),
    status_filter: Optional[str] = Query(default=None, alias="status", max_length=30),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    mine: bool = Query(default=False),
    sort_by: str = Query(default="created_at", pattern="^(created_at|date|item_name|status)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=100),
    current_user: Optional[User] = Depends(get_current_optional_user),
    db: Session = Depends(get_db),
):
    user_id = None
    if mine:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required to filter your own reports.",
            )
        user_id = current_user.id

    rows, total, total_pages = query_items(
        db,
        FoundItem,
        FoundItem.found_date,
        search=search,
        category=category,
        location=location,
        status_filter=status_filter,
        date_from=date_from,
        date_to=date_to,
        user_id=user_id,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    items = [serialize_public_item(row, FoundItemOut) for row in rows]
    return PaginatedResponse[FoundItemOut](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{item_id}", response_model=FoundItemDetailOut | FoundItemOut)
def get_found_item(
    item_id: int,
    current_user: Optional[User] = Depends(get_current_optional_user),
    db: Session = Depends(get_db),
):
    item = db.query(FoundItem).options(joinedload(FoundItem.user)).filter(FoundItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Found item report not found.")

    if can_view_private_details(item, current_user):
        return serialize_public_item(item, FoundItemDetailOut)
    return serialize_public_item(item, FoundItemOut)


@router.put("/{item_id}", response_model=FoundItemDetailOut)
async def update_found_item(
    item_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(FoundItem).options(joinedload(FoundItem.user)).filter(FoundItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Found item report not found.")

    if item.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to edit this report.",
        )

    raw_data, image_file = await parse_item_request(request)
    payload = validate_schema(FoundItemUpdate, raw_data)

    update_fields = payload.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        if field == "live_location_label" and isinstance(value, str):
            value = value.strip() or None
        setattr(item, field, value)

    if item.live_location_enabled and (item.latitude is None or item.longitude is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Latitude and longitude are required when live location sharing is enabled.",
        )

    if any(k in update_fields for k in ("latitude", "longitude", "live_location_enabled", "live_location_label")):
        item.live_location_updated_at = datetime.now(timezone.utc)

    if image_file is not None:
        new_image = await save_upload_image(image_file)
        delete_upload_image(item.image_path)
        item.image_path = new_image

    db.commit()
    db.refresh(item)

    if any(k in update_fields for k in ("item_name", "category", "description", "colour", "location", "found_date")):
        _run_matching_hook(db, item.id)
        db.refresh(item)

    return serialize_public_item(item, FoundItemDetailOut)


@router.patch("/{item_id}/live-location", response_model=FoundItemDetailOut)
def update_found_live_location(
    item_id: int,
    payload: FoundLiveLocationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update or toggle real-time GPS location sharing for a found item report."""
    item = db.query(FoundItem).options(joinedload(FoundItem.user)).filter(FoundItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Found item report not found.")

    if item.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to update this report's live location.",
        )

    was_enabled = item.live_location_enabled
    item.live_location_enabled = payload.live_location_enabled
    if payload.latitude is not None and payload.longitude is not None:
        item.latitude = payload.latitude
        item.longitude = payload.longitude
    if payload.live_location_label is not None:
        item.live_location_label = payload.live_location_label.strip() or None
    item.live_location_updated_at = datetime.now(timezone.utc)

    if not was_enabled and item.live_location_enabled:
        matches = (
            db.query(Match)
            .options(joinedload(Match.lost_item))
            .filter(Match.found_item_id == item.id)
            .all()
        )
        notified_users: set[int] = set()
        for m in matches:
            lost_uid = m.lost_item.user_id
            if lost_uid != item.user_id and lost_uid not in notified_users:
                notified_users.add(lost_uid)
                create_notification(
                    db,
                    user_id=lost_uid,
                    title="Live Location Shared for Matched Found Item",
                    message=(
                        f"The finder of '{item.item_name}' enabled live location sharing"
                        + (f" ({item.live_location_label})" if item.live_location_label else "")
                        + ". Check Potential Matches or Browse Items for map directions."
                    ),
                )

    db.commit()
    db.refresh(item)
    return serialize_public_item(item, FoundItemDetailOut)


@router.delete("/{item_id}", status_code=status.HTTP_200_OK)
def delete_found_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(FoundItem).filter(FoundItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Found item report not found.")

    if item.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to delete this report.",
        )

    if item.status == "Resolved" and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resolved reports cannot be deleted by regular users.",
        )

    image_path = item.image_path
    db.delete(item)
    db.commit()
    delete_upload_image(image_path)
    return {"detail": "Found item report deleted successfully."}
