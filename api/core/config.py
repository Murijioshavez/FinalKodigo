from functools import lru_cache
from typing import Literal
from uuid import UUID

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    storage_mode: Literal["local", "supabase"] = "local"
    local_db: str = ".bracketmaker.sqlite3"
    supabase_url: str = ""
    supabase_key: SecretStr = SecretStr("")
    supabase_secret_key: SecretStr = SecretStr("")
    legacy_tournament_owner_id: UUID | None = None
    jira_url: str = ""
    jira_email: str = ""
    jira_project_key: str = ""
    jira_api_token: SecretStr = SecretStr("")
    jira_write_key: SecretStr = SecretStr("")
    jira_issue_type: str = "Task"
    jira_auto_sync: bool = False
    jira_auto_sync_owner_ids: list[UUID] = []
    vercel: bool = False
    mcp_allowed_hosts: list[str] = []
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


@lru_cache
def settings() -> Settings:
    return Settings()
