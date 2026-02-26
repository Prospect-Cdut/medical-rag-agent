from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "medical-rag-agent"
    app_env: str = "dev"

    auth_mode: str = "dev"  # dev | jwt
    require_auth_on_chat: bool = False
    jwt_secret: str = "change-me"
    jwt_expire_minutes: int = 120
    jwt_algorithm: str = "HS256"

    audit_enabled: bool = True
    audit_log_path: str = "./logs/audit.jsonl"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
