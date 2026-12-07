from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BuildJob(Base):
    __tablename__ = "ssg_builds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), unique=True, index=True, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="RUNNING", nullable=False)
    trigger_source: Mapped[str] = mapped_column(String(128), default="manual", nullable=False)
    posts_rendered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sections_rendered: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    sites_updated: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    github_commit_sha: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
