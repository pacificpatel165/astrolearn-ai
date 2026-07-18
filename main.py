# Application entry point for AstroLearn AI.
# -----------------------------------------------------------------------
# uv run python main.py
# -----------------------------------------------------------------------

from infrastructure.bootstrap import (
    initialize_application,
    shutdown_application
)


def main() -> None:
    initialize_application()

    print("AstroLearn AI started.")

    shutdown_application()


if __name__ == "__main__":
    main()
