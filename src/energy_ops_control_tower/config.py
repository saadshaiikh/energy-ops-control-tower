from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    eia_api_key: str | None = None
    eia_base_url: str = "https://api.eia.gov/series/"
    eia_use_sample: bool = True
    postgres_dsn: str = (
        "postgresql+psycopg2://energy:energy@localhost:5432/energy_ops"
    )
    output_dir: str = "output"
    log_level: str = "INFO"

    class Config:
        env_prefix = ""
        env_file = ".env"


settings = Settings()
