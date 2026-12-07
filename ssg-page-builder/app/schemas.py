from datetime import datetime

from pydantic import BaseModel, ConfigDict


class BuildTriggerRequest(BaseModel):
    trigger_source: str = "manual"


class BuildJobResponse(BaseModel):
    id: int
    idempotency_key: str | None
    status: str
    trigger_source: str
    posts_rendered: int
    sections_rendered: int
    sites_updated: str
    github_commit_sha: str | None
    detail: str | None
    created_at: datetime
    finished_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
