# Run this script to verify that the configuration is valid and can be loaded correctly.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_config
# -----------------------------------------------------------------------

from infrastructure.config import get_settings


def verify() -> None:
    settings = get_settings()

    print("Configuration loaded successfully.")
    print(settings.model_dump())


if __name__ == "__main__":
    verify()
