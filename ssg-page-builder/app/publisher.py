import logging
import os
from pathlib import Path

import httpx

from app.config import settings

logger = logging.getLogger(__name__)


def write_local_artifacts(files: dict[str, str]) -> None:
    base = Path(settings.output_dir)
    for rel_path, content in files.items():
        target = base / rel_path.replace("static-sites/", "", 1)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


def publish_to_github_and_hooks(files: dict[str, str], commit_message: str) -> tuple[str | None, str]:
    """Commit regenerated static-sites files to the frontend repository and trigger deploy hooks."""
    token = os.getenv("GITHUB_TOKEN", settings.github_token)
    repo = os.getenv("GITHUB_FRONTEND_REPO", settings.github_frontend_repo)
    branch = os.getenv("GITHUB_BRANCH", settings.github_branch)

    commit_sha: str | None = None
    notes: list[str] = []

    if token and repo:
        headers = {
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "simplecms-ssg-page-builder",
        }
        api_base = f"https://api.github.com/repos/{repo}"
        with httpx.Client(timeout=20.0, headers=headers) as client:
            ref_resp = client.get(f"{api_base}/git/ref/heads/{branch}")
            ref_resp.raise_for_status()
            head_sha = ref_resp.json()["object"]["sha"]

            commit_resp = client.get(f"{api_base}/git/commits/{head_sha}")
            commit_resp.raise_for_status()
            base_tree_sha = commit_resp.json()["tree"]["sha"]

            tree_items = []
            for repo_path, content in files.items():
                blob_resp = client.post(
                    f"{api_base}/git/blobs",
                    json={"content": content, "encoding": "utf-8"},
                )
                blob_resp.raise_for_status()
                tree_items.append(
                    {
                        "path": repo_path,
                        "mode": "100644",
                        "type": "blob",
                        "sha": blob_resp.json()["sha"],
                    }
                )

            tree_resp = client.post(
                f"{api_base}/git/trees",
                json={"base_tree": base_tree_sha, "tree": tree_items},
            )
            tree_resp.raise_for_status()
            new_tree_sha = tree_resp.json()["sha"]

            new_commit_resp = client.post(
                f"{api_base}/git/commits",
                json={
                    "message": commit_message,
                    "tree": new_tree_sha,
                    "parents": [head_sha],
                },
            )
            new_commit_resp.raise_for_status()
            commit_sha = new_commit_resp.json()["sha"]

            upd_resp = client.patch(
                f"{api_base}/git/refs/heads/{branch}",
                json={"sha": commit_sha},
            )
            upd_resp.raise_for_status()
            notes.append(f"GitHub commit {commit_sha[:7]} pushed to {repo}@{branch}")

            # Trigger repository_dispatch for ssg-deploy.yml workflow if configured
            try:
                client.post(
                    f"{api_base}/dispatches",
                    json={"event_type": "ssg-rebuild", "client_payload": {"commit": commit_sha}},
                )
            except Exception as exc:
                logger.debug("repository_dispatch optional trigger failed: %s", exc)
    else:
        notes.append("GitHub push skipped (GITHUB_TOKEN / GITHUB_FRONTEND_REPO not set); local artifacts updated.")

    hooks = [
        ("cms-landing", os.getenv("VERCEL_DEPLOY_HOOK_CMS_LANDING", settings.vercel_deploy_hook_cms_landing)),
        ("dev-blog", os.getenv("VERCEL_DEPLOY_HOOK_DEV_BLOG", settings.vercel_deploy_hook_dev_blog)),
        ("product-landing", os.getenv("VERCEL_DEPLOY_HOOK_PRODUCT_LANDING", settings.vercel_deploy_hook_product_landing)),
    ]
    with httpx.Client(timeout=10.0) as hook_client:
        for site_name, hook_url in hooks:
            if hook_url:
                try:
                    hr = hook_client.post(hook_url)
                    notes.append(f"Hook {site_name}: HTTP {hr.status_code}")
                except Exception as exc:
                    notes.append(f"Hook {site_name} failed: {exc}")

    return commit_sha, " | ".join(notes)
