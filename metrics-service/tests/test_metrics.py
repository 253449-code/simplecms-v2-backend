import os
import tempfile

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["ALLOWED_ORIGINS"] = "https://dev-blog.example.com,https://console.example.com"

from fastapi.testclient import TestClient

from app.main import app


def test_metrics_ingest_and_summary():
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 200

        # JSON pageview
        r1 = client.post(
            "/api/v1/events",
            json={"site": "dev-blog", "event_type": "pageview", "path": "/"},
        )
        assert r1.status_code == 202

        # sendBeacon text/plain JSON post_read
        r2 = client.post(
            "/api/v1/events",
            content='{"site":"dev-blog","event_type":"post_read","path":"/posts/proyecto-sofi","post_slug":"proyecto-sofi"}',
            headers={"Content-Type": "text/plain;charset=UTF-8"},
        )
        assert r2.status_code == 202

        # cta_click on product-landing
        r3 = client.post(
            "/api/v1/events",
            json={"site": "product-landing", "event_type": "cta_click", "path": "/", "cta_name": "start-demo"},
        )
        assert r3.status_code == 202

        summary = client.get("/api/v1/metrics/summary")
        assert summary.status_code == 200
        data = summary.json()
        assert data["total_visits"] >= 1
        assert data["total_events"] >= 3
        assert data["visits_by_site"]["dev-blog"] >= 1
        assert data["top_posts"][0]["slug"] == "proyecto-sofi"


def test_metrics_strict_cors():
    with TestClient(app) as client:
        ok = client.options(
            "/api/v1/events",
            headers={
                "Origin": "https://dev-blog.example.com",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert ok.headers.get("access-control-allow-origin") == "https://dev-blog.example.com"

        bad = client.options(
            "/api/v1/events",
            headers={
                "Origin": "https://evil.example.org",
                "Access-Control-Request-Method": "POST",
            },
        )
        assert "access-control-allow-origin" not in bad.headers
