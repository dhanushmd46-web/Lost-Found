from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session, joinedload

from app.core.dependencies import get_current_optional_user, get_current_user
from app.database import get_db
from app.models.item import LostItem
from app.models.user import User
from app.schemas.item import (
    LostItemCreate,
    LostItemDetailOut,
    LostItemOut,
    LostItemUpdate,
    PaginatedResponse,
)
from app.utils.file_upload import delete_upload_image, save_upload_image
from app.utils.item_query import (
    can_view_private_details,
    parse_item_request,
    query_items,
    serialize_public_item,
    validate_schema,
)

router = APIRouter(prefix="/api/lost-items", tags=["Lost Items"])


def _run_matching_hook(db: Session, lost_item_id: int) -> None:
    """Safely trigger incremental AI matching if matching_service is available."""
    try:
        from app.services.matching_service import run_matching_for_lost_item

        run_matching_for_lost_item(db, lost_item_id)
    except ImportError:
        pass


@router.post("", response_model=LostItemDetailOut, status_code=status.HTTP_201_CREATED)
async def create_lost_item(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_data, image_file = await parse_item_request(request)
    payload = validate_schema(LostItemCreate, raw_data)
    image_path = await save_upload_image(image_file)

    item = LostItem(
        user_id=current_user.id,
        item_name=payload.item_name,
        category=payload.category,
        description=payload.description,
        colour=payload.colour,
        location=payload.location,
        lost_date=payload.lost_date,
        additional_identifying_info=payload.additional_identifying_info,
        image_path=image_path,
        latitude=payload.latitude,
        longitude=payload.longitude,
        status="Active",
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    _run_matching_hook(db, item.id)
    db.refresh(item)
    return serialize_public_item(item, LostItemDetailOut)


@router.get("", response_model=PaginatedResponse[LostItemOut])
def list_lost_items(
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
        LostItem,
        LostItem.lost_date,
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
    items = [serialize_public_item(row, LostItemOut) for row in rows]
    return PaginatedResponse[LostItemOut](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{item_id}", response_model=LostItemDetailOut | LostItemOut)
def get_lost_item(
    item_id: int,
    current_user: Optional[User] = Depends(get_current_optional_user),
    db: Session = Depends(get_db),
):
    item = db.query(LostItem).options(joinedload(LostItem.user)).filter(LostItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lost item report not found.")

    if can_view_private_details(item, current_user):
        return serialize_public_item(item, LostItemDetailOut)
    return serialize_public_item(item, LostItemOut)


@router.put("/{item_id}", response_model=LostItemDetailOut)
async def update_lost_item(
    item_id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(LostItem).options(joinedload(LostItem.user)).filter(LostItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lost item report not found.")

    if item.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to edit this report.",
        )

    raw_data, image_file = await parse_item_request(request)
    payload = validate_schema(LostItemUpdate, raw_data)

    update_fields = payload.model_dump(exclude_unset=True)
    for field, value in update_fields.items():
        setattr(item, field, value)

    if image_file is not None:
        new_image = await save_upload_image(image_file)
        delete_upload_image(item.image_path)
        item.image_path = new_image

    db.commit()
    db.refresh(item)

    if any(k in update_fields for k in ("item_name", "category", "description", "colour", "location", "lost_date")):
        _run_matching_hook(db, item.id)
        db.refresh(item)

    return serialize_public_item(item, LostItemDetailOut)


@router.delete("/{item_id}", status_code=status.HTTP_200_OK)
def delete_lost_item(
    item_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(LostItem).filter(LostItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Lost item report not found.")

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
    return {"detail": "Lost item report deleted successfully."}
