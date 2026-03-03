import logging
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool
from sqlalchemy.exc import OperationalError

from ..config import (
    describe_database_source,
    mask_database_url,
    resolve_database_url,
    settings,
    warn_if_env_overrides_file,
)

logger = logging.getLogger(__name__)


def get_engine():
    try:
        url = resolve_database_url(settings)
    except ValueError as exc:
        raise RuntimeError(f"Database configuration error: {exc}") from exc
    warn_if_env_overrides_file(settings)
    logger.info("Database URL source: %s", describe_database_source(settings))
    logger.info("Using database URL: %s", mask_database_url(url))
    connect_args = {}
    if settings.postgres_sslmode:
        connect_args["sslmode"] = settings.postgres_sslmode
    logger.info("Database connect_args: %s", connect_args)
    url_obj = URL.create(
        "postgresql+psycopg2",
        username=settings.postgres_user,
        password=settings.postgres_password,
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
    )
    logger.info("Using engine URL (explicit): %s", mask_database_url(str(url_obj)))
    return create_engine(
        url_obj,
        poolclass=NullPool,
        pool_pre_ping=False,
        connect_args=connect_args,
    )


def check_db_connection(engine, max_attempts: int = 5, backoff_seconds: float = 0.75) -> None:
    url = str(engine.url)
    last_exc: OperationalError | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except OperationalError as exc:
            last_exc = exc
            if _is_auth_error(exc):
                break
            if attempt < max_attempts:
                time.sleep(backoff_seconds * attempt)
            else:
                break
    raise RuntimeError(_format_operational_error(last_exc, url)) from last_exc


def init_schema(engine) -> None:
    schema_path = Path("sql/schema.sql")
    if not schema_path.exists():
        raise FileNotFoundError("Missing sql/schema.sql")
    sql = schema_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(sql))
    logger.info("Schema initialized")


def log_etl_step(engine, step: str, status: str, row_count: int | None, message: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO etl_run_log (step, status, row_count, message)
                VALUES (:step, :status, :row_count, :message)
                """
            ),
            {
                "step": step,
                "status": status,
                "row_count": row_count,
                "message": message,
            },
        )


def _upsert_dimensions(engine, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    regions = (
        df[["region"]]
        .drop_duplicates()
        .rename(columns={"region": "region_code"})
        .assign(region_name=lambda x: x["region_code"].str.upper(), grouping="global")
    )
    products = (
        df[["product", "category"]]
        .drop_duplicates()
        .rename(columns={"product": "product_code"})
        .assign(product_name=lambda x: x["product_code"].str.replace("_", " ").str.title())
    )

    with engine.begin() as conn:
        for _, row in regions.iterrows():
            conn.execute(
                text(
                    """
                    INSERT INTO dim_region (region_code, region_name, grouping)
                    VALUES (:region_code, :region_name, :grouping)
                    ON CONFLICT (region_code) DO NOTHING
                    """
                ),
                row.to_dict(),
            )
        for _, row in products.iterrows():
            conn.execute(
                text(
                    """
                    INSERT INTO dim_product (product_code, product_name, category)
                    VALUES (:product_code, :product_name, :category)
                    ON CONFLICT (product_code) DO NOTHING
                    """
                ),
                row.to_dict(),
            )

    region_dim = pd.read_sql("SELECT region_id, region_code FROM dim_region", engine)
    product_dim = pd.read_sql("SELECT product_id, product_code FROM dim_product", engine)
    return region_dim, product_dim


def load_facts(df: pd.DataFrame) -> int:
    engine = get_engine()
    check_db_connection(engine)
    init_schema(engine)
    region_dim, product_dim = _upsert_dimensions(engine, df)

    merged = df.merge(region_dim, left_on="region", right_on="region_code").merge(
        product_dim, left_on="product", right_on="product_code"
    )

    fact_cols = [
        "series_id",
        "product_id",
        "region_id",
        "observation_date",
        "value",
        "unit",
        "frequency",
    ]
    facts = merged[fact_cols].copy()

    facts.to_sql("fact_energy_observations", engine, if_exists="append", index=False)
    log_etl_step(engine, "load_facts", "success", len(facts), "Loaded fact observations")
    logger.info("Loaded %s fact rows", len(facts))
    return len(facts)


def _format_operational_error(exc: OperationalError | None, url: str) -> str:
    message = str(exc).lower() if exc else ""
    masked_url = mask_database_url(url)
    base = f"Database connection failed. Target: {masked_url}. "
    if "password authentication failed" in message:
        return (
            base
            + "Authentication failed. This usually means the Postgres volume was "
            + "initialized with different credentials. Check POSTGRES_USER/POSTGRES_PASSWORD in .env. "
            + "If you changed credentials, reset the volume: "
            + "`docker compose down -v && docker compose up -d db`."
        )
    if "could not connect to server" in message or "connection refused" in message:
        return (
            base
            + "Connection refused. Ensure the DB container is running and the host port is free. "
            + "This project defaults to host port 5433 to avoid collisions."
        )
    if "does not exist" in message and "database" in message:
        return (
            base
            + "Database does not exist. Confirm POSTGRES_DB in .env and restart the container."
        )
    return base + "Verify the DB container status and your .env settings."


def _is_auth_error(exc: OperationalError) -> bool:
    return "password authentication failed" in str(exc).lower()
