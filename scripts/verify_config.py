# Run this script to verify that the configuration is valid and can be loaded correctly.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_config
# -----------------------------------------------------------------------

from infrastructure.config import get_settings

settings1 = get_settings()
settings2 = get_settings()

print(settings1.model_dump())
print(settings1 is settings2)
