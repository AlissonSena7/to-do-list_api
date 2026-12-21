from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configurações da aplicação carregadas via variáveis de ambiente."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "To-Do List API"
    app_version: str = "0.1.0"
    debug: bool = False
    DATABASE_URL: str = "sqlite:///./todo.db"
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    @property
    def database_url(self) -> str:
        """Alias retrocompatível para DATABASE_URL."""
        return self.DATABASE_URL

    @property
    def async_database_url(self) -> str:
        """Retorna a URL compatível com SQLAlchemy Async (`aiosqlite` / `psycopg`)."""
        url = self.DATABASE_URL
        if url.startswith("sqlite:///") and not url.startswith("sqlite+aiosqlite:///"):
            return url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url


settings = Settings()
