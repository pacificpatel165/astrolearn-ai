# Run this script to verify that the application bootstrap is working correctly.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify_application
# -----------------------------------------------------------------------

from infrastructure.bootstrap import initialize_application, shutdown_application


def verify() -> None:
    initialize_application()

    print("Application bootstrap verified successfully.")

    shutdown_application()


if __name__ == "__main__":
    verify()
