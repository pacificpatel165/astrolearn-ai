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
    """`collection_name`/`vector_size` added in Batch 05 (ADR-011 point
    4, ADR-013 Decision point 6) — bare `host`/`port` was enough for
    Batch 00's own scope (prove the connection works, nothing indexed
    yet). `vector_size` must match the real embedding model's own
    output dimension (`all-MiniLM-L6-v2` → 384) — a mismatch here would
    fail loudly at collection-creation time, not silently corrupt data,
    since Qdrant validates vector size against the collection's config
    on every upsert.
    """

    host: str
    port: int
    collection_name: str
    vector_size: int


class CelerySettings(BaseModel):
    """Batch 00 (ADR-013): Celery's broker and result backend both run
    on the same Redis instance `CacheSettings` already points at —
    `broker_db`/`result_backend_db` select different logical Redis
    databases (0-15, Redis's own built-in namespacing) so Celery's
    queue/result keys never collide with a future general-purpose
    cache use of `db=0`, without standing up a second Redis instance.

    Defaulted, not required — the specific db index isn't a secret the
    way `AuthSettings.secret_key` is, just an arbitrary namespace
    choice, same category of default `CorsSettings.allowed_origins`
    already established. `infrastructure/background/celery_app.py` is
    the one place that combines these with `CacheSettings.host`/`port`
    to build the actual broker/result URLs — deliberately not a
    property on this model, since it needs a sibling settings section
    to do it.
    """

    broker_db: int = 1
    result_backend_db: int = 2


class AIProviderSettings(BaseModel):
    """AI Intelligence Batch-01: provider-agnostic LLM config, mirroring
    LightYear-AI's `.env` shape (`GENERATION_PROVIDER`, `GROQ_*`,
    `GEMINI_*`, `REQUEST_TIMEOUT_SECONDS`, `SKIP_LLM_CALLS`) one-to-one,
    just nested under `AI_PROVIDER__` like every other section here.

    No hardcoded fallback for `provider`/model names — same "config that
    can change belongs only in .env" reasoning `AuthSettings.secret_key`
    already follows; a stale code-level default silently drifting from
    `.env.example` is exactly how LightYear-AI's model-deprecation bugs
    happened (see that project's docs/decisions.md).

    Groq is the intended default (`.env.example`, not this file) —
    currently `openai/gpt-oss-20b` (migrated 2026-08-14 off
    llama-3.1-8b-instant, which Groq decommissioned 2026-08-16). Its
    1,000 req/day free tier is still ahead of Gemini's real-world
    limits, confirmed there via a live 429, not the higher number
    originally researched — but it's a real drop from the old model's
    14,400 req/day, so quota is worth watching more closely than
    before. Gemini stays wired up as the fallback for occasional
    spot-checks. Both keys/models are always read (not just the active
    provider's) so flipping `provider` in `.env` needs no other code or
    config change.
    """

    provider: str
    groq_api_key: str
    groq_model: str
    gemini_api_key: str
    gemini_model: str
    request_timeout_seconds: float
    # Defaulted (unlike the fields above) since its absence has one
    # obvious, safe meaning — "don't skip," i.e. make real calls — same
    # reasoning `CorsSettings.allowed_origins` already gives for why an
    # optional field here doesn't need a required, spelled-out `.env`
    # entry.
    skip_llm_calls: bool = False


class IntegrationSettings(BaseModel):
    """Integration Domain Batch 17: NASA APOD config.

    `nasa_api_key` is defaulted to NASA's own public `"DEMO_KEY"` —
    unlike `AuthSettings.secret_key` (a missing value there is a
    security hole), a missing NASA key here has one obvious, safe
    fallback that NASA itself publishes for exactly this purpose: keep
    working out of the box, just at DEMO_KEY's much lower rate limit
    (~30-50 req/hour vs. a registered key's 1,000/hour). Swap in a real
    key from https://api.nasa.gov by setting `INTEGRATION__NASA_API_KEY`
    in `.env` — no code change needed either way.

    `skip_apod_calls` — Batch 19, same `SKIP_LLM_CALLS=true` pattern
    `AIProviderSettings` already has: `.env.test` forces this to `true`
    so `pytest` never makes a real call to NASA's shared `DEMO_KEY`
    (rate-limited to ~30-50 req/hour) on every test run. Defaults to
    `false` — a developer's own `.env` gets the real client unless they
    opt out.
    """

    nasa_api_key: str = "DEMO_KEY"
    request_timeout_seconds: float = 10.0
    skip_apod_calls: bool = False


class ConversationSettings(BaseModel):
    """Conversation Batch 07 (ADR-013 point 7): the confidence guard's
    threshold — Qdrant's top-hit cosine similarity score must meet or
    exceed this for AskQuestion to ground its answer in the matched
    Fact/Chunk; below it, the assistant falls back to general knowledge
    (`AnswerSource.GENERAL_KNOWLEDGE`).

    A business rule of the AskQuestion flow, not a Qdrant connection
    detail — deliberately its own settings section rather than added to
    `VectorStoreSettings`, so "how to reach Qdrant" and "how confident is
    confident enough" stay separate concerns, same as every other
    settings section here. No hardcoded fallback, same "config that can
    change belongs only in .env" reasoning `AuthSettings.secret_key`
    already follows — this value is exactly the kind of thing worth
    tuning without a code change once real questions are tried against
    it.
    """

    confidence_threshold: float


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
    celery: CelerySettings = CelerySettings()
    ai_provider: AIProviderSettings
    integration: IntegrationSettings = IntegrationSettings()
    conversation: ConversationSettings
    logging: LoggingSettings
    auth: AuthSettings
    cors: CorsSettings = CorsSettings()
