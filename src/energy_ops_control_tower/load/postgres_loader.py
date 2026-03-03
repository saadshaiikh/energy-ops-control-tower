import logging
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from ..config import settings

logger = logging.getLogger(__name__)


def get_engine():
    return create_engine(settings.postgres_dsn)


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
