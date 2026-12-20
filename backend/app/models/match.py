from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Match(Base):
    __tablename__ = "matches"
    __table_args__ = (
        UniqueConstraint("lost_item_id", "found_item_id", name="uq_lost_found_match"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    lost_item_id: Mapped[int] = mapped_column(
        ForeignKey("lost_items.id", ondelete="CASCADE"), index=True, nullable=False
    )
    found_item_id: Mapped[int] = mapped_column(
        ForeignKey("found_items.id", ondelete="CASCADE"), index=True, nullable=False
    )
    similarity_score: Mapped[float] = mapped_column(Float, nullable=False)
    match_category: Mapped[str] = mapped_column(String(60), nullable=False)
    matching_reasons: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="Suggested", index=True, nullable=False)
    lost_owner_interested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    found_owner_interested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    lost_item = relationship("LostItem", back_populates="matches")
    found_item = relationship("FoundItem", back_populates="matches")
    claims = relationship("Claim", back_populates="match", cascade="all, delete-orphan")
