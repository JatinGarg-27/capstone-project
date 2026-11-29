from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    # gTTS (Google Translate TTS) is free and needs no API key — it's used
    # for every request. See DECISION-007 in DECISION_LOG.md for why.

    # Base of the audio URLs handed back to clients. An explicit PUBLIC_BASE_URL wins;
    # otherwise fall back to RENDER_EXTERNAL_URL, which Render sets automatically to
    # this service's public https URL.
    public_base_url: str = Field(
        default="http://localhost:8002",
        validation_alias=AliasChoices("PUBLIC_BASE_URL", "RENDER_EXTERNAL_URL", "public_base_url"),
    )
    audio_storage_dir: str = "audio_output"

    # gTTS genuinely supports all six of these — unlike ElevenLabs, which
    # doesn't officially support Telugu or Kannada (see DECISION-004).
    supported_languages: tuple[str, ...] = ("de", "fr", "es", "ta", "te", "kn")


settings = Settings()
