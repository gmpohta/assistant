from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    article_path: str = "data/article.tex"
    db_path: str = "data/app.db"
    host: str = "127.0.0.1"
    port: int = 8000
