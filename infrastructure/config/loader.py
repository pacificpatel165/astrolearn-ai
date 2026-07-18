from functools import lru_cache

from .validators import validate_settings
from .settings import ApplicationSettings


@lru_cache(maxsize=1)
def get_settings() -> ApplicationSettings:
    """Return the singleton application settings."""
    settings = ApplicationSettings()
    validate_settings(settings)
    return settings
