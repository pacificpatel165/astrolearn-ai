from .settings import ApplicationSettings


def validate_settings(settings: ApplicationSettings) -> None:
    """Validate cross-field configuration."""

    if settings.app.environment == "production" and settings.app.debug:
        raise ValueError(
            "Debug mode must be disabled in production."
        )

    if not (1 <= settings.persistence.port <= 65535):
        raise ValueError(
            "Persistence port must be between 1 and 65535."
        )