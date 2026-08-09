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


class CorsSettings(BaseModel):
    """Batch-27: which origins a browser is allowed to call this API from.

    Needed the moment a browser-based client exists at all — `apps/web/`
    (the SvelteKit GUI) runs on its own dev-server origin
    (`localhost:5173`), a *different* origin than the API's own
    (`localhost:8000`), so without this, the browser's own same-origin
    policy blocks every request before it even reaches FastAPI, no
    matter how correct the request is.

    `allowed_origins` is a single comma-separated string, not a `list[str]`
    field — pydantic-settings needs a JSON-encoded value from the
    environment to populate a native list field automatically, which
    would make `.env` write `CORS__ALLOWED_ORIGINS=["http://localhost:5173"]`
    instead of the plain comma-separated value every other multi-value
    `.env` entry in this project uses. `allowed_origins_list` is the
    parsed, actually-usable form — same `str`-field-plus-derived-property`
    pattern `PersistenceSettings.database_url` already established.

    Defaulted (unlike `AuthSettings.secret_key`), since an empty/missing
    CORS config isn't a security hole waiting to happen the way a missing
    signing secret would be — it just means "no browser client configured
    yet," which was already true before this setting existed at all.
    """

    allowed_origins: str = "http://localhost:5173"

    @property
    def allowed_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        ]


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
    cors: CorsSettings = CorsSettings()
