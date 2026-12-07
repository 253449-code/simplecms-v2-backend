import os


def _parse_origins(raw: str) -> list[str]:
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


class Settings:
    def __init__(self) -> None:
        self.environment: str = os.getenv("ENVIRONMENT", "development").lower()
        self.database_url: str = os.getenv("DATABASE_URL", "")
        self.allowed_origins: list[str] = _parse_origins(
            os.getenv("ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        )
        self.cms_api_url: str = os.getenv("CMS_API_URL", "http://localhost:8000").rstrip("/")
        self.metrics_api_url: str = os.getenv("METRICS_API_URL", "").rstrip("/")
        self.admin_console_url: str = os.getenv("ADMIN_CONSOLE_URL", "#").rstrip("/")
        self.cms_landing_url: str = os.getenv("CMS_LANDING_URL", "#").rstrip("/")
        self.dev_blog_url: str = os.getenv("DEV_BLOG_URL", "#").rstrip("/")
        self.product_landing_url: str = os.getenv("PRODUCT_LANDING_URL", "#").rstrip("/")
        self.github_token: str = os.getenv("GITHUB_TOKEN", "")
        self.github_frontend_repo: str = os.getenv("GITHUB_FRONTEND_REPO", "")
        self.github_branch: str = os.getenv("GITHUB_BRANCH", "main")
        self.vercel_deploy_hook_cms_landing: str = os.getenv("VERCEL_DEPLOY_HOOK_CMS_LANDING", "")
        self.vercel_deploy_hook_dev_blog: str = os.getenv("VERCEL_DEPLOY_HOOK_DEV_BLOG", "")
        self.vercel_deploy_hook_product_landing: str = os.getenv("VERCEL_DEPLOY_HOOK_PRODUCT_LANDING", "")
        self.ssg_service_token: str = os.getenv("SSG_SERVICE_TOKEN", "")
        self.output_dir: str = os.getenv("SSG_OUTPUT_DIR", "./dist_static")


settings = Settings()
