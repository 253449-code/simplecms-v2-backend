import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import settings
from app.database import Base, engine, get_db


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="SimpleCMS Metrics Service",
    description="Servicio independiente de telemetría ligera y métricas agregadas para los sitios estáticos.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": "metrics-service",
        "environment": settings.environment,
        "database": engine.dialect.name,
    }


async def _parse_event_payload(request: Request) -> schemas.MetricEventCreate:
    raw = await request.body()
    if not raw:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty body.")
    try:
        data = json.loads(raw.decode("utf-8"))
        return schemas.MetricEventCreate.model_validate(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid JSON payload."
        ) from exc
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=exc.errors()
        ) from exc


@app.post(
    "/api/v1/events",
    response_model=schemas.MetricEventAck,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Events"],
)
@app.post(
    "/events",
    response_model=schemas.MetricEventAck,
    status_code=status.HTTP_202_ACCEPTED,
    tags=["Events"],
)
async def ingest_event(request: Request, db: Session = Depends(get_db)):
    payload = await _parse_event_payload(request)
    event = models.MetricEvent(
        site=payload.site,
        event_type=payload.event_type,
        path=payload.path,
        post_slug=payload.post_slug,
        cta_name=payload.cta_name,
        referrer=payload.referrer or request.headers.get("referer"),
        user_agent=request.headers.get("user-agent", "")[:512] or None,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return schemas.MetricEventAck(
        accepted=True,
        id=event.id,
        site=event.site,
        event_type=event.event_type,
    )


@app.get(
    "/api/v1/metrics/summary",
    response_model=schemas.MetricsSummaryResponse,
    tags=["Metrics"],
)
def get_metrics_summary(db: Session = Depends(get_db)):
    total_events = db.scalar(select(func.count(models.MetricEvent.id))) or 0
    total_visits = (
        db.scalar(
            select(func.count(models.MetricEvent.id)).where(
                models.MetricEvent.event_type == "pageview"
            )
        )
        or 0
    )

    site_rows = db.execute(
        select(models.MetricEvent.site, func.count(models.MetricEvent.id))
        .where(models.MetricEvent.event_type == "pageview")
        .group_by(models.MetricEvent.site)
    ).all()
    visits_by_site = {"cms-landing": 0, "dev-blog": 0, "product-landing": 0}
    for site_name, cnt in site_rows:
        visits_by_site[site_name] = cnt

    post_rows = db.execute(
        select(models.MetricEvent.post_slug, func.count(models.MetricEvent.id).label("views"))
        .where(models.MetricEvent.post_slug.is_not(None))
        .group_by(models.MetricEvent.post_slug)
        .order_by(desc("views"))
        .limit(10)
    ).all()
    top_posts = [schemas.TopPostMetric(slug=slug, views=views) for slug, views in post_rows]

    cta_rows = db.execute(
        select(
            models.MetricEvent.site,
            models.MetricEvent.cta_name,
            func.count(models.MetricEvent.id).label("clicks"),
        )
        .where(
            models.MetricEvent.event_type == "cta_click",
            models.MetricEvent.cta_name.is_not(None),
        )
        .group_by(models.MetricEvent.site, models.MetricEvent.cta_name)
        .order_by(desc("clicks"))
        .limit(10)
    ).all()
    cta_clicks = [
        schemas.CtaMetric(site=site, cta_name=cta_name, clicks=clicks)
        for site, cta_name, clicks in cta_rows
    ]

    recent = db.scalars(
        select(models.MetricEvent).order_by(models.MetricEvent.created_at.desc()).limit(15)
    ).all()

    return schemas.MetricsSummaryResponse(
        total_visits=total_visits,
        total_events=total_events,
        visits_by_site=visits_by_site,
        top_posts=top_posts,
        cta_clicks=cta_clicks,
        recent_activity=[schemas.MetricEventItem.model_validate(r) for r in recent],
    )
