import os
import tempfile
from pathlib import Path

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
_tmp_out = tempfile.mkdtemp()

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["SSG_OUTPUT_DIR"] = _tmp_out
os.environ["ALLOWED_ORIGINS"] = "https://console.example.com"
os.environ["METRICS_API_URL"] = "https://metrics.example.com"

from fastapi.testclient import TestClient

from app import main as ssg_main


def test_ssg_build_and_idempotency(monkeypatch):
    def fake_fetch():
        return (
            [
                {
                    "id": 1,
                    "title": "Post SSG Test",
                    "slug": "post-ssg-test",
                    "summary": "Resumen de prueba",
                    "content": "Contenido completo del post",
                    "author": "Aaron Santos",
                    "category": "DevOps",
                    "status": "PUBLICADO",
                    "is_published": True,
                    "created_at": "2026-12-06T12:00:00Z",
                }
            ],
            [
                {"id": 1, "key_name": "hero", "title": "Hero Test", "content": "Sub", "is_active": True}
            ],
        )

    monkeypatch.setattr(ssg_main, "_fetch_cms_content", fake_fetch)

    with TestClient(ssg_main.app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/docs").status_code == 200

        r1 = client.post(
            "/api/v1/build",
            json={"trigger_source": "pytest"},
            headers={"Idempotency-Key": "build-idem-001"},
        )
        assert r1.status_code == 201, r1.text
        build_id = r1.json()["id"]
        assert r1.json()["posts_rendered"] == 1
        assert (Path(_tmp_out) / "dev-blog" / "index.html").exists()
        assert "Post SSG Test" in (Path(_tmp_out) / "dev-blog" / "index.html").read_text(encoding="utf-8")

        r2 = client.post(
            "/api/v1/build",
            json={"trigger_source": "pytest"},
            headers={"Idempotency-Key": "build-idem-001"},
        )
        assert r2.status_code == 200
        assert r2.headers.get("X-Idempotent-Replay") == "true"
        assert r2.json()["id"] == build_id

        builds = client.get("/api/v1/builds")
        assert builds.status_code == 200
        assert len(builds.json()) >= 1
