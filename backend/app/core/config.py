"""应用配置：全部来自环境变量 / .env，绝不硬编码密钥。"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(PROJECT_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ---------- 阿里云百炼 ----------
    dashscope_api_key: str = ""
    dashscope_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    model_main: str = "qwen3.7-plus"
    model_fast: str = "qwen3.8-flash"
    mock_llm: bool = True
    llm_timeout_seconds: int = 60
    llm_max_retries: int = 3
    llm_max_output_tokens: int = 4096
    # 千问混合思考模型默认会输出 reasoning tokens：延迟高、token 多。
    # 本项目的任务是结构化抽取与对标，关掉思考性价比最高（实测 10s → 2s，token 少 9 倍）。
    llm_enable_thinking: bool = False

    # ---------- 应用 ----------
    app_name: str = "CreerLens"
    app_env: str = "dev"
    secret_key: str = "dev-only-change-me-in-production"
    access_token_expire_minutes: int = 60 * 24 * 7
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ---------- 存储 ----------
    database_url: str = "sqlite:///./data/creerlens.db"
    storage_dir: str = "./data/uploads"
    max_upload_mb: int = 10
    resume_retention_days: int = 30
    # db = 简历原件存进数据库（默认，LONGBLOB）；local = 同时落一份到磁盘（STORAGE_DIR）
    storage: str = "db"

    # ---------- 计费保护 ----------
    # 单日真实调用次数上限（mock 不计入），防止误跑烧钱
    llm_daily_call_limit: int = Field(default=300)

    @field_validator("mock_llm", "llm_enable_thinking", mode="before")
    @classmethod
    def _parse_bool(cls, v: object) -> object:
        if isinstance(v, str):
            return v.strip().lower() in {"1", "true", "yes", "on"}
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_dir)
        if not p.is_absolute():
            p = PROJECT_DIR / p
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def api_key_configured(self) -> bool:
        """判断 Key 是否真的填了：.env.example 里的占位符不算。"""
        key = (self.dashscope_api_key or "").strip()
        if not key or key.lower().startswith("sk-xxxx"):
            return False
        return len(key) > 20

    @property
    def live_llm_ready(self) -> bool:
        return self.api_key_configured and not self.mock_llm


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()