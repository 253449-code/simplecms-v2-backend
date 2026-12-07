from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SiteType = Literal["cms-landing", "dev-blog", "product-landing"]
EventType = Literal["pageview", "cta_click", "post_read"]


class MetricEventCreate(BaseModel):
    site: SiteType
    event_type: EventType = "pageview"
    path: str = Field(default="/", max_length=512)
    post_slug: str | None = Field(default=None, max_length=255)
    cta_name: str | None = Field(default=None, max_length=128)
    referrer: str | None = Field(default=None, max_length=512)


class MetricEventAck(BaseModel):
    accepted: bool
    id: int
    site: str
    event_type: str


class MetricEventItem(BaseModel):
    id: int
    site: str
    event_type: str
    path: str
    post_slug: str | None
    cta_name: str | None
    referrer: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TopPostMetric(BaseModel):
    slug: str
    views: int


class CtaMetric(BaseModel):
    site: str
    cta_name: str
    clicks: int


class MetricsSummaryResponse(BaseModel):
    total_visits: int
    total_events: int
    visits_by_site: dict[str, int]
    top_posts: list[TopPostMetric]
    cta_clicks: list[CtaMetric]
    recent_activity: list[MetricEventItem]
