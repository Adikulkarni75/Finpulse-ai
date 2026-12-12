from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    llm_provider: str = "none"
    llm_api_key: str = ""
    app_env: str = "development"
    review_confidence_threshold: float = 0.20
    model_path: str = "models/category_model.joblib"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()