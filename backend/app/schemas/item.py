from datetime import date, datetime
from typing import Generic, List, Literal, Optional, TypeVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

T = TypeVar("T")

ALLOWED_CATEGORIES = (
    "Electronics",
    "Wallets and purses",
    "Documents",
    "Bags",
    "Clothing",
    "Jewellery",
    "Keys",
    "Accessories",
    "Other",
)

ItemCategory = Literal[
    "Electronics",
    "Wallets and purses",
    "Documents",
    "Bags",
    "Clothing",
    "Jewellery",
    "Keys",
    "Accessories",
    "Other",
]

ItemStatus = Literal["Active", "Matched", "Resolved", "Closed"]


class LostItemCreate(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=150)
    category: ItemCategory
    description: str = Field(..., min_length=5, max_length=2000)
    colour: str = Field(..., min_length=2, max_length=60)
    location: str = Field(..., min_length=2, max_length=200)
    lost_date: date
    additional_identifying_info: Optional[str] = Field(default=None, max_length=1000)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)

    @field_validator("item_name", "description", "colour", "location")
    @classmethod
    def strip_required(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("lost_date")
    @classmethod
    def date_not_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Lost date cannot be in the future.")
        return v

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        return self


class LostItemUpdate(BaseModel):
    item_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    category: Optional[ItemCategory] = None
    description: Optional[str] = Field(default=None, min_length=5, max_length=2000)
    colour: Optional[str] = Field(default=None, min_length=2, max_length=60)
    location: Optional[str] = Field(default=None, min_length=2, max_length=200)
    lost_date: Optional[date] = None
    additional_identifying_info: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[ItemStatus] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)

    @field_validator("lost_date")
    @classmethod
    def date_not_future(cls, v: Optional[date]) -> Optional[date]:
        if v is not None and v > date.today():
            raise ValueError("Lost date cannot be in the future.")
        return v

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        return self


class LostItemOut(BaseModel):
    """Public-safe representation of a lost item (hides private identifying info)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    reporter_username: Optional[str] = None
    item_name: str
    category: str
    description: str
    colour: str
    location: str
    lost_date: date
    image_path: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    status: str
    created_at: datetime
    updated_at: datetime


class LostItemDetailOut(LostItemOut):
    """Owner/admin-visible details including additional_identifying_info."""

    additional_identifying_info: Optional[str] = None


class FoundItemCreate(BaseModel):
    item_name: str = Field(..., min_length=2, max_length=150)
    category: ItemCategory
    description: str = Field(..., min_length=5, max_length=2000)
    colour: str = Field(..., min_length=2, max_length=60)
    location: str = Field(..., min_length=2, max_length=200)
    found_date: date
    additional_identifying_details: Optional[str] = Field(default=None, max_length=1000)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    live_location_enabled: bool = False
    live_location_label: Optional[str] = Field(default=None, max_length=200)

    @field_validator("item_name", "description", "colour", "location")
    @classmethod
    def strip_required(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned

    @field_validator("found_date")
    @classmethod
    def date_not_future(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Found date cannot be in the future.")
        return v

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        if self.live_location_enabled and (self.latitude is None or self.longitude is None):
            raise ValueError("Latitude and longitude are required when live location sharing is enabled.")
        return self


class FoundItemUpdate(BaseModel):
    item_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    category: Optional[ItemCategory] = None
    description: Optional[str] = Field(default=None, min_length=5, max_length=2000)
    colour: Optional[str] = Field(default=None, min_length=2, max_length=60)
    location: Optional[str] = Field(default=None, min_length=2, max_length=200)
    found_date: Optional[date] = None
    additional_identifying_details: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[ItemStatus] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    live_location_enabled: Optional[bool] = None
    live_location_label: Optional[str] = Field(default=None, max_length=200)

    @field_validator("found_date")
    @classmethod
    def date_not_future(cls, v: Optional[date]) -> Optional[date]:
        if v is not None and v > date.today():
            raise ValueError("Found date cannot be in the future.")
        return v

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        return self


class FoundLiveLocationUpdate(BaseModel):
    live_location_enabled: bool
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    live_location_label: Optional[str] = Field(default=None, max_length=200)

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Both latitude and longitude must be provided together.")
        if self.live_location_enabled and (self.latitude is None or self.longitude is None):
            raise ValueError("Latitude and longitude are required when live location sharing is enabled.")
        return self


class FoundItemOut(BaseModel):
    """Public-safe representation of a found item (never exposes private identifying details)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    reporter_username: Optional[str] = None
    item_name: str
    category: str
    description: str
    colour: str
    location: str
    found_date: date
    image_path: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    live_location_enabled: bool = False
    live_location_label: Optional[str] = None
    live_location_updated_at: Optional[datetime] = None
    status: str
    created_at: datetime
    updated_at: datetime


class FoundItemDetailOut(FoundItemOut):
    """Owner/admin-visible details including additional_identifying_details."""

    additional_identifying_details: Optional[str] = None


class PaginatedResponse(BaseModel, Generic[T]):
    items: List[T]
    total: int
    page: int
    page_size: int
    total_pages: int
