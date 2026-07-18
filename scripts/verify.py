# Run this script to verify that the entire system is working correctly.
# -----------------------------------------------------------------------
# uv run python -m scripts.verify
# -----------------------------------------------------------------------

import subprocess
import sys

from scripts.verify_config import verify as verify_config
from scripts.verify_logging import verify as verify_logging
from scripts.verify_persistence import verify as verify_persistence
from scripts.verify_application import verify as verify_application
from scripts.verify_exceptions import verify as verify_exceptions


def run_command(title: str, command: list[str]) -> bool:
    print(f"\n{title}")

    result = subprocess.run(command)

    return result.returncode == 0


def run_python_verification(title: str, verifier) -> bool:
    print(f"\n{title}")

    try:
        verifier()
        return True
    except Exception as ex:
        print(ex)
        return False


def print_result(name: str, success: bool) -> None:
    status = "PASS" if success else "FAIL"
    icon = "✅" if success else "❌"

    print(f"{name:.<45} {icon} {status}")


def main() -> None:
    print("=" * 70)
    print("AstroLearn Verification Suite")
    print("=" * 70)

    results: list[tuple[str, bool]] = []

    results.append(
        (
            "Ruff Check",
            run_command("Running Ruff Check...", ["uv", "run", "ruff", "check", "."]),
        )
    )

    results.append(
        (
            "Ruff Format",
            run_command("Running Ruff Format...", ["uv", "run", "ruff", "format", "."]),
        )
    )

    results.append(("Mypy", run_command("Running Mypy...", ["uv", "run", "mypy", "."])))

    results.append(
        (
            "Configuration Verification",
            run_python_verification("Verifying Configuration...", verify_config),
        )
    )

    results.append(
        (
            "Logging Verification",
            run_python_verification("Verifying Logging...", verify_logging),
        )
    )

    results.append(
        (
            "Persistence Verification",
            run_python_verification("Verifying Persistence...", verify_persistence),
        )
    )

    results.append(
        (
            "Application Bootstrap",
            run_python_verification(
                "Verifying Application Bootstrap...", verify_application
            ),
        )
    )

    results.append(
        (
            "Infrastructure Exceptions",
            run_python_verification(
                "Verifying Infrastructure Exceptions...", verify_exceptions
            ),
        )
    )

    print("\n")
    print("=" * 70)
    print("Summary")
    print("=" * 70)

    for name, success in results:
        print_result(name, success)

    failed = [name for name, success in results if not success]

    print("=" * 70)

    if failed:
        print(f"Verification failed ({len(failed)}).")
        sys.exit(1)

    print("All verifications passed.")
    sys.exit(0)


if __name__ == "__main__":
    main()
