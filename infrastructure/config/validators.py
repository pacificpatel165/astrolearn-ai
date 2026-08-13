from .settings import ApplicationSettings


def validate_settings(settings: ApplicationSettings) -> None:
    """Validate cross-field configuration."""

    if settings.app.environment == "production" and settings.app.debug:
        raise ValueError("Debug mode must be disabled in production.")

    if not (1 <= settings.persistence.port <= 65535):
        raise ValueError("Persistence port must be between 1 and 65535.")

    # AI Intelligence Batch-01: fail at startup, not on the first LLM
    # call — a typo'd AI_PROVIDER__PROVIDER should surface immediately,
    # not three steps into some later use case's execution.
    if settings.ai_provider.provider not in {"groq", "gemini"}:
        raise ValueError(
            f"AI_PROVIDER__PROVIDER must be 'groq' or 'gemini', "
            f"got {settings.ai_provider.provider!r}."
        )
