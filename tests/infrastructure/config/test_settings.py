"""Unit tests for the individual settings models in
infrastructure/config/settings.py.

Deliberately tests `CorsSettings` in isolation, not through the full
`ApplicationSettings`/`get_settings()` — building the whole
`ApplicationSettings` requires a complete, real `.env` (Postgres
credentials, the auth secret, all of it), which is exactly what every
other test file that touches `get_settings()` already has to work
around (skip-if-unreachable, fixture-provided settings, etc.). Testing
`CorsSettings` as a plain `BaseModel` sidesteps that entirely — it has
no dependency on `.env` being present at all.
"""

from __future__ import annotations

from infrastructure.config.settings import CorsSettings


class TestCorsSettingsDefault:
    def test_defaults_to_the_sveltekit_dev_server_origin(self) -> None:
        settings = CorsSettings()

        assert settings.allowed_origins_list == ["http://localhost:5173"]


class TestCorsSettingsParsing:
    def test_parses_a_single_origin(self) -> None:
        settings = CorsSettings(allowed_origins="http://localhost:5173")

        assert settings.allowed_origins_list == ["http://localhost:5173"]

    def test_parses_multiple_comma_separated_origins(self) -> None:
        settings = CorsSettings(
            allowed_origins="http://localhost:5173,http://localhost:4173"
        )

        assert settings.allowed_origins_list == [
            "http://localhost:5173",
            "http://localhost:4173",
        ]

    def test_trims_whitespace_around_each_origin(self) -> None:
        settings = CorsSettings(
            allowed_origins=" http://localhost:5173 , http://localhost:4173 "
        )

        assert settings.allowed_origins_list == [
            "http://localhost:5173",
            "http://localhost:4173",
        ]

    def test_ignores_empty_entries_from_trailing_commas(self) -> None:
        settings = CorsSettings(allowed_origins="http://localhost:5173,")

        assert settings.allowed_origins_list == ["http://localhost:5173"]
