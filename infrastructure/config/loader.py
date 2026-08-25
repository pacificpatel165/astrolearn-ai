from functools import lru_cache

from .settings import ApplicationSettings
from .validators import validate_settings


@lru_cache(maxsize=1)
def get_settings() -> ApplicationSettings:
    """Return the singleton application settings."""
    settings = ApplicationSettings()
    validate_settings(settings)
    return settings
