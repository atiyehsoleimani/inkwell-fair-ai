from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class Usage(Base):
    """One row = one post was used to answer one paid reader's search, with its share (0..1)."""
    __tablename__ = "usages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    reader_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"))
    weight: Mapped[float] = mapped_column(Float) #how much one post helped one reader's search, as a number between 0 and 1
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))