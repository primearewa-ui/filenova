import os
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    bot_token: str = os.getenv("BOT_TOKEN", "")
    admin_ids: tuple[int, ...] = tuple(
        int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()
    )
    database_path: str = os.getenv("DATABASE_PATH", "filenova.db")
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "45"))
    free_daily_jobs: int = int(os.getenv("FREE_DAILY_JOBS", "5"))
    premium_monthly_stars: int = int(os.getenv("PREMIUM_MONTHLY_STARS", "250"))
    premium_monthly_days: int = int(os.getenv("PREMIUM_MONTHLY_DAYS", "30"))

config = Config()
if not config.bot_token:
    raise RuntimeError("BOT_TOKEN is missing. Copy .env.example to .env and set it.")
