import logging
import os
from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings
from dotenv import dotenv_values
from sqlalchemy.engine.url import make_url


class Settings(BaseSettings):
    eia_api_key: str | None = None
    eia_base_url: str = "https://api.eia.gov/series/"
    eia_use_sample: bool = True
    database_url: str | None = None
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5433
    postgres_db: str = "energy_ops"
    postgres_user: str = "energy"
    postgres_password: str = "energy"
    postgres_sslmode: str = "disable"
    postgres_dsn: str | None = None  # deprecated, kept for backward compatibility
    output_dir: str = "output"
    log_level: str = "INFO"

    class Config:
        env_prefix = ""
        env_file = ".env"


settings = Settings()
logger = logging.getLogger(__name__)


def build_postgres_dsn(cfg: Settings) -> str:
    user = quote_plus(cfg.postgres_user)
    password = quote_plus(cfg.postgres_password)
    return (
        f"postgresql+psycopg2://{user}:{password}@{cfg.postgres_host}:"
        f"{cfg.postgres_port}/{cfg.postgres_db}"
    )


def resolve_database_url(cfg: Settings) -> str:
    component_url = make_url(build_postgres_dsn(cfg))
    component_str = str(component_url)

    if cfg.database_url:
        db_url = make_url(cfg.database_url)
        if (
            db_url.host != component_url.host
            or db_url.port != component_url.port
            or db_url.database != component_url.database
            or db_url.username != component_url.username
        ):
            raise ValueError(
                "DATABASE_URL conflicts with POSTGRES_* settings. "
                f"DATABASE_URL={cfg.database_url} POSTGRES_HOST={cfg.postgres_host} "
                f"POSTGRES_PORT={cfg.postgres_port} POSTGRES_DB={cfg.postgres_db} "
                f"POSTGRES_USER={cfg.postgres_user}"
            )
        if cfg.postgres_dsn:
            legacy = make_url(cfg.postgres_dsn)
            if (
                legacy.host != db_url.host
                or legacy.port != db_url.port
                or legacy.database != db_url.database
                or legacy.username != db_url.username
            ):
                raise ValueError(
                    "Legacy POSTGRES_DSN conflicts with DATABASE_URL. "
                    f"POSTGRES_DSN={cfg.postgres_dsn} DATABASE_URL={cfg.database_url}"
                )
            logger.warning("POSTGRES_DSN is deprecated and ignored (DATABASE_URL is used).")
        return str(db_url)

    if cfg.postgres_dsn:
        legacy = make_url(cfg.postgres_dsn)
        if (
            legacy.host != component_url.host
            or legacy.port != component_url.port
            or legacy.database != component_url.database
            or legacy.username != component_url.username
        ):
            raise ValueError(
                "Legacy POSTGRES_DSN conflicts with POSTGRES_* settings. "
                f"POSTGRES_DSN={cfg.postgres_dsn} POSTGRES_HOST={cfg.postgres_host} "
                f"POSTGRES_PORT={cfg.postgres_port} POSTGRES_DB={cfg.postgres_db} "
                f"POSTGRES_USER={cfg.postgres_user}"
            )
        logger.warning("POSTGRES_DSN is deprecated. Use DATABASE_URL or POSTGRES_* instead.")
        return str(legacy)

    return component_str


def mask_database_url(url: str) -> str:
    parsed = make_url(url)
    if parsed.password:
        parsed = parsed.set(password="***")
    return str(parsed)


def describe_database_source(cfg: Settings) -> str:
    env_file = _load_env_file()

    if cfg.database_url:
        return f"DATABASE_URL ({_value_source('DATABASE_URL', env_file)})"
    if cfg.postgres_dsn:
        return f"POSTGRES_DSN ({_value_source('POSTGRES_DSN', env_file)})"

    host_src = _value_source("POSTGRES_HOST", env_file)
    port_src = _value_source("POSTGRES_PORT", env_file)
    db_src = _value_source("POSTGRES_DB", env_file)
    user_src = _value_source("POSTGRES_USER", env_file)
    return (
        "POSTGRES_* (derived) "
        f"[host:{host_src} port:{port_src} db:{db_src} user:{user_src}]"
    )


def warn_if_env_overrides_file(cfg: Settings) -> None:
    env_file = _load_env_file()
    pg_env_keys = [
        "PGHOST",
        "PGPORT",
        "PGDATABASE",
        "PGUSER",
        "PGPASSWORD",
        "PGSERVICE",
        "PGPASSFILE",
        "PGSSLMODE",
    ]
    if any(key in os.environ for key in pg_env_keys):
        logger.warning(
            "PG* environment variables detected. These can override libpq behavior. "
            "Unset them if you see unexpected auth/host behavior."
        )
    if "DATABASE_URL" in os.environ and "DATABASE_URL" in env_file:
        env_val = os.environ.get("DATABASE_URL")
        file_val = env_file.get("DATABASE_URL")
        if env_val and file_val and env_val != file_val:
            logger.warning(
                "DATABASE_URL from environment differs from .env. "
                "Open a new terminal or unset: "
                "DATABASE_URL POSTGRES_HOST POSTGRES_PORT POSTGRES_DB "
                "POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DSN"
            )
    if cfg.postgres_host == "localhost":
        logger.warning(
            "POSTGRES_HOST is set to 'localhost'. On macOS, prefer 127.0.0.1 "
            "to avoid IPv6 resolution issues."
        )


def _load_env_file(path: str = ".env") -> dict[str, str]:
    env_path = Path(path)
    if not env_path.exists():
        return {}
    return {k: v for k, v in dotenv_values(env_path).items() if v is not None}


def _value_source(key: str, env_file: dict[str, str]) -> str:
    if key in os.environ:
        return "env"
    if key in env_file:
        return ".env"
    return "default"
