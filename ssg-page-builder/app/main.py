import json
import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import settings
from app.database import Base, engine, get_db
from app.publisher import publish_to_github_and_hooks, write_local_artifacts
from app.renderer import render_all_sites


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="SimpleCMS SSG Page Builder",
    description="Servicio de generación de páginas estáticas (SSG) conectado a cms-core-api y CDN.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Idempotency-Key", "X-Service-Token", "Authorization"],
)


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "service": "ssg-page-builder",
        "environment": settings.environment,
        "database": engine.dialect.name,
    }


def _fetch_cms_content() -> tuple[list[dict], list[dict]]:
    cms_url = os.getenv("CMS_API_URL", settings.cms_api_url).rstrip("/")
    with httpx.Client(timeout=20.0) as client:
        posts_resp = client.get(f"{cms_url}/api/v1/public/posts")
        posts_resp.raise_for_status()
        sections_resp = client.get(f"{cms_url}/api/v1/public/sections")
        sections_resp.raise_for_status()
        return posts_resp.json(), sections_resp.json()


def _execute_build(
    trigger_source: str,
    idempotency_key: str | None,
    db: Session,
    response: Response,
) -> schemas.BuildJobResponse:
    if idempotency_key is not None:
        cleaned = idempotency_key.strip()
        if not cleaned or len(cleaned) > 128:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Idempotency-Key inválida.",
            )
        existing = db.scalar(
            select(models.BuildJob).where(models.BuildJob.idempotency_key == cleaned)
        )
        if existing is not None:
            response.headers["X-Idempotent-Replay"] = "true"
            response.status_code = status.HTTP_200_OK
            return schemas.BuildJobResponse.model_validate(existing)
        idempotency_key = cleaned

    job = models.BuildJob(
        idempotency_key=idempotency_key,
        status="RUNNING",
        trigger_source=trigger_source,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    try:
        posts, sections = _fetch_cms_content()
        files = render_all_sites(posts, sections)
        write_local_artifacts(files)
        commit_sha, detail = publish_to_github_and_hooks(
            files,
            f"chore(ssg): rebuild static sites ({len(posts)} posts, {len(sections)} sections)",
        )
        job.status = "SUCCESS"
        job.posts_rendered = len(posts)
        job.sections_rendered = len(sections)
        job.sites_updated = json.dumps(["cms-landing", "dev-blog", "product-landing"])
        job.github_commit_sha = commit_sha
        job.detail = detail
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(job)
        response.status_code = status.HTTP_201_CREATED
        return schemas.BuildJobResponse.model_validate(job)
    except Exception as exc:
        job.status = "FAILED"
        job.detail = str(exc)
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(job)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"SSG build failed: {exc}",
        ) from exc


@app.post(
    "/api/v1/build",
    response_model=schemas.BuildJobResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Builds"],
)
@app.post(
    "/build",
    response_model=schemas.BuildJobResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Builds"],
)
@app.post(
    "/generate",
    response_model=schemas.BuildJobResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Builds"],
)
def trigger_build(
    response: Response,
    payload: schemas.BuildTriggerRequest | None = None,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    source = payload.trigger_source if payload else "manual"
    return _execute_build(source, idempotency_key, db, response)


@app.get("/api/v1/builds", response_model=list[schemas.BuildJobResponse], tags=["Builds"])
@app.get("/builds", response_model=list[schemas.BuildJobResponse], tags=["Builds"])
def list_builds(limit: int = 20, db: Session = Depends(get_db)):
    return db.scalars(
        select(models.BuildJob).order_by(models.BuildJob.created_at.desc()).limit(min(limit, 100))
    ).all()
