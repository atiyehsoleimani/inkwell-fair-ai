from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    secret_key: str
    access_token_expire_minutes: int = 30
    # "demo" = small offline embedder (no download); "sentence-transformers" = the real multilingual model
    embedder: str = "demo"

settings=Settings()
