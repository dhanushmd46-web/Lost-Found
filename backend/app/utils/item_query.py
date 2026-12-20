import math
from datetime import date
from typing import Any, Optional, Tuple, Type

from fastapi import HTTPException, Request, UploadFile, status
from pydantic import ValidationError
from sqlalchemy import asc, desc, func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.user import User


async def parse_item_request(request: Request) -> Tuple[dict[str, Any], Optional[UploadFile]]:
    """Parse either JSON or multipart/form-data payload for item create/update routes."""
    content_type = (request.headers.get("content-type") or "").lower()
    if "multipart/form-data" in content_type or "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        data: dict[str, Any] = {}
        image_file: Optional[UploadFile] = None
        for key, value in form.multi_items():
            if hasattr(value, "filename") and hasattr(value, "read"):
                if key == "image" and value.filename:
                    image_file = value
            else:
                if value != "":
                    data[key] = value
        return data, image_file

    try:
        body = await request.json()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid request body. Send JSON or multipart/form-data.",
        )
    if not isinstance(body, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request body must be a JSON object.",
        )
    return body, None


def validate_schema(schema_cls: Type[Any], data: dict[str, Any]):
    try:
        return schema_cls(**data)
    except ValidationError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors())


def query_items(
    db: Session,
    model: Any,
    date_column: Any,
    *,
    search: Optional[str] = None,
    category: Optional[str] = None,
    location: Optional[str] = None,
    status_filter: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    user_id: Optional[int] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    page: int = 1,
    page_size: int = 12,
):
    query = db.query(model).options(joinedload(model.user))

    if user_id is not None:
        query = query.filter(model.user_id == user_id)

    if search:
        term = f"%{search.strip().lower()}%"
        query = query.filter(
            or_(
                func.lower(model.item_name).like(term),
                func.lower(model.category).like(term),
                func.lower(model.colour).like(term),
                func.lower(model.location).like(term),
                func.lower(model.description).like(term),
            )
        )

    if category:
        query = query.filter(func.lower(model.category) == category.strip().lower())

    if location:
        query = query.filter(func.lower(model.location).like(f"%{location.strip().lower()}%"))

    if status_filter:
        query = query.filter(func.lower(model.status) == status_filter.strip().lower())

    if date_from:
        query = query.filter(date_column >= date_from)

    if date_to:
        query = query.filter(date_column <= date_to)

    total = query.count()

    sort_map = {
        "created_at": model.created_at,
        "date": date_column,
        "item_name": model.item_name,
        "status": model.status,
    }
    sort_col = sort_map.get(sort_by, model.created_at)
    order_fn = asc if sort_order.lower() == "asc" else desc

    offset = (page - 1) * page_size
    rows = query.order_by(order_fn(sort_col), desc(model.id)).offset(offset).limit(page_size).all()
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1

    return rows, total, total_pages


def serialize_public_item(item: Any, out_schema: Type[Any]):
    data = out_schema.model_validate(item)
    data.reporter_username = item.user.username if getattr(item, "user", None) else None
    if out_schema.__name__ == "FoundItemOut" and not getattr(data, "live_location_enabled", False):
        data.latitude = None
        data.longitude = None
        data.live_location_label = None
        data.live_location_updated_at = None
    return data


def can_view_private_details(item: Any, current_user: Optional[User]) -> bool:
    if current_user is None:
        return False
    return current_user.role == "admin" or item.user_id == current_user.id
