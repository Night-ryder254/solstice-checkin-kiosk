from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    database_url: str = "sqlite:///./checkin.db"
    webhook_secret: str = "change-me-in-real-env"
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_password: str = ""
    print_stream_name: str = "print_jobs"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()