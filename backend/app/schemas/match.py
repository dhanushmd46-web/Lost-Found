from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.item import FoundItemOut, LostItemOut


class MatchRunRequest(BaseModel):
    lost_item_id: Optional[int] = None
    found_item_id: Optional[int] = None
    min_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)


class MatchManualCreate(BaseModel):
    lost_item_id: int
    found_item_id: int


class MatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    lost_item_id: int
    found_item_id: int
    similarity_score: float
    match_category: str
    matching_reasons: List[str]
    status: str
    lost_owner_interested: bool
    found_owner_interested: bool
    created_at: datetime
    lost_item: LostItemOut
    found_item: FoundItemOut


class MatchRunResponse(BaseModel):
    matches_created: int
    matches_updated: int
    total_evaluated: int
    engine_mode: str
    matches: List[MatchOut]
