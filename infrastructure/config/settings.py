from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppSettings(BaseModel):
    name: str
    version: str
    environment: str
    debug: bool


class PersistenceSettings(BaseModel):
    host: str
    port: int
    database: str
    username: str
    password: str

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://"
            f"{self.username}:{self.password}"
            f"@{self.host}:{self.port}/{self.database}"
        )


class CacheSettings(BaseModel):
    host: str
    port: int


class ObjectStorageSettings(BaseModel):
    endpoint: str
    access_key: str
    secret_key: str
    bucket: str


class VectorStoreSettings(BaseModel):
    host: str
    port: int


class AIProviderSettings(BaseModel):
    api_key: str


class LoggingSettings(BaseModel):
    level: str


class AuthSettings(BaseModel):
    """Batch-23: session-token settings.

    `secret_key` signs every issued token — anyone who has it can forge a
    valid token for any identity, so it belongs only in `.env`, never a
    hardcoded fallback (same "config that can change belongs only in
    .env" reasoning every other settings section here already follows).
    No default is given for `secret_key` on purpose: a missing value
    should fail loudly at startup, not silently fall back to something
    guessable.
    """

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60


class ApplicationSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    app: AppSettings
    persistence: PersistenceSettings
    cache: CacheSettings
    object_storage: ObjectStorageSettings
    vector_store: VectorStoreSettings
    ai_provider: AIProviderSettings
    logging: LoggingSettings
    auth: AuthSettings
