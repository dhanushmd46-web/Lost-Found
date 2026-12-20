from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    message: str
    is_read: bool
    created_at: datetime


class ClaimCreate(BaseModel):
    match_id: int
    private_verification_details: str = Field(..., min_length=10, max_length=2000)


class ClaimReview(BaseModel):
    status: Literal["Approved", "Rejected"]
    review_notes: Optional[str] = Field(default=None, max_length=1000)


class ClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    match_id: int
    claimant_id: int
    claimant_username: Optional[str] = None
    claimant_full_name: Optional[str] = None
    private_verification_details: Optional[str] = None
    status: str
    reviewed_by: Optional[int] = None
    reviewer_username: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    created_at: datetime
    lost_item_name: Optional[str] = None
    found_item_name: Optional[str] = None
    similarity_score: Optional[float] = None
