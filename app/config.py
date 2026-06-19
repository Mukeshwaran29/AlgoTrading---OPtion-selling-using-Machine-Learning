"""Centralized configuration for the trading platform.

Uses pydantic-settings to load from .env file with strict validation.
All secrets must be stored in environment variables, never in code.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, validator
from typing import Optional
from pathlib import Path
from urllib.parse import quote_plus


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App ---
    app_env: str = Field("dev", alias="APP_ENV")
    live_mode: bool = Field(False, alias="LIVE_MODE")
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    # --- Database ---
    db_host: str = Field("localhost", alias="DB_HOST")
    db_port: int = Field(5432, alias="DB_PORT")
    db_name: str = Field("option_selling_platform", alias="DB_NAME")
    db_user: str = Field("postgres", alias="DB_USER")
    db_password: str = Field("", alias="DB_PASSWORD")
    db_url: str = Field("", alias="DB_URL")
    db_sync_url: str = Field("", alias="DB_SYNC_URL")

    @property
    def resolved_db_url(self) -> str:
        if self.db_url:
            return self.db_url
        pw = quote_plus(self.db_password)
        return f"postgresql+asyncpg://{self.db_user}:{pw}@{self.db_host}:{self.db_port}/{self.db_name}"

    @property
    def resolved_db_sync_url(self) -> str:
        if self.db_sync_url:
            return self.db_sync_url
        pw = quote_plus(self.db_password)
        return f"postgresql+psycopg2://{self.db_user}:{pw}@{self.db_host}:{self.db_port}/{self.db_name}"

    # --- Kite Connect ---
    kite_api_key: str = Field("", alias="KITE_API_KEY")
    kite_api_secret: str = Field("", alias="KITE_API_SECRET")
    kite_access_token: str = Field("", alias="KITE_ACCESS_TOKEN")
    kite_user_id: str = Field("", alias="KITE_USER_ID")

    # --- DeepSeek ---
    deepseek_api_key: str = Field("", alias="DEEPSEEK_API_KEY")
    deepseek_base_url: str = Field("https://api.deepseek.com", alias="DEEPSEEK_BASE_URL")
    deepseek_model: str = Field("deepseek-chat", alias="DEEPSEEK_MODEL")

    # --- Trading Defaults ---
    default_symbol: str = Field("NIFTY", alias="DEFAULT_SYMBOL")
    default_exchange: str = Field("NFO", alias="DEFAULT_EXCHANGE")
    default_lot_size: int = Field(75, alias="DEFAULT_LOT_SIZE")
    initial_capital: float = Field(1_000_000, alias="INITIAL_CAPITAL")
    max_concurrent_positions: int = Field(5, alias="MAX_CONCURRENT_POSITIONS")
    max_margin_utilization_pct: float = Field(40.0, alias="MAX_MARGIN_UTILIZATION_PCT")
    risk_per_trade_pct: float = Field(2.0, alias="RISK_PER_TRADE_PCT")

    # --- Strategy Defaults ---
    min_probability_threshold: float = Field(0.70, alias="MIN_PROBABILITY_THRESHOLD")
    min_iv_rank: float = Field(0.20, alias="MIN_IV_RANK")
    profit_target_pct: float = Field(0.50, alias="PROFIT_TARGET_PCT")
    stop_loss_pct: float = Field(1.50, alias="STOP_LOSS_PCT")
    default_dte_min: int = Field(1, alias="DEFAULT_DTE_MIN")
    default_dte_max: int = Field(7, alias="DEFAULT_DTE_MAX")
    spread_width: float = Field(500.0, alias="SPREAD_WIDTH")

    # --- ML ---
    retrain_frequency_days: int = Field(7, alias="RETRAIN_FREQUENCY_DAYS")
    model_type: str = Field("xgboost", alias="MODEL_TYPE")
    walk_forward_splits: int = Field(5, alias="WALK_FORWARD_SPLITS")

    # --- Paths ---
    @property
    def project_root(self) -> Path:
        return Path(__file__).parent.parent

    @property
    def data_dir(self) -> Path:
        return self.project_root / "data"

    @property
    def models_dir(self) -> Path:
        return self.project_root / "models"

    @property
    def reports_dir(self) -> Path:
        return self.project_root / "reports"

    @validator("deepseek_base_url")
    def clean_url(cls, v: str) -> str:
        return v.rstrip("/")


settings = Settings()
