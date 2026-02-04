from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Класс конфигурации приложения через Pydantic Settings.

    Поля:
    - database_url: URL базы данных Postgres
    - allowed_origins: список разрешённых доменов для CORS
    - upload_dir: директория для загрузки медиафайлов
    """

    database_url: str
    allowed_origins: str  # для CORS
    upload_dir: str  # для загрузки медиа

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()  # type: ignore[call-arg]
