from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://postgres:postgres@localhost:5432/tts_copilot"

    @field_validator("database_url")
    @classmethod
    def use_psycopg2_driver(cls, value: str) -> str:
        # Hosted Postgres providers (e.g. Render) hand out "postgres://" or "postgresql://"
        # URLs. SQLAlchemy rejects the "postgres://" scheme, so pin both to the
        # installed psycopg2 driver explicitly.
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg2://" + value[len(prefix):]
        return value

    secret_key: str = "change-me"
    access_token_expire_minutes: int = 60

    generation_service_url: str = "http://localhost:8001"
    tts_service_url: str = "http://localhost:8002"

    supported_languages: tuple[str, ...] = ("de", "fr", "es", "ta", "te", "kn")


settings = Settings()
