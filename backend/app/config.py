import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str = os.getenv('DATABASE_URL', '')
    environment: str = os.getenv('ENVIRONMENT', 'development')
    app_version: str = os.getenv('APP_VERSION', '1.0.0')
    cookie_secure: bool = os.getenv('COOKIE_SECURE', 'false').lower() == 'true'
    session_hours: int = int(os.getenv('SESSION_HOURS', '8'))
    allowed_origins: tuple[str, ...] = tuple(x.strip() for x in os.getenv(
        'ALLOWED_ORIGINS', 'http://localhost:8088,http://127.0.0.1:8088,http://localhost:5173,http://127.0.0.1:5173'
    ).split(',') if x.strip())


settings = Settings()
