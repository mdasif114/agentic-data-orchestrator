from pydantic import AnyHttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.8-flash"

    # OpenAI
    # openai_api_key: SecretStr | None = None
    # openai_model: str = "gpt-4.1-mini"

    backend_base_url: AnyHttpUrl = "http://localhost:8080"

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
