from datetime import datetime, timezone
from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from sqlalchemy import String, Integer, Text, ForeignKey, Boolean, false

class Post(Base):

    __tablename__ = "posts"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    author_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True),default=lambda: datetime.now(timezone.utc))
    # May the AI assistant use this post? Off until the author grants it (opt-in).
    ai_allowed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # If this post repeats an earlier post (exact or near copy): the id of that original. None = original.
    duplicate_of_id: Mapped[int | None] = mapped_column(ForeignKey("posts.id", ondelete="SET NULL"), nullable=True)
