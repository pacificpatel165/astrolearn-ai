"""DisplayName Value Object."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from domains.identity.src.exceptions.invalid_display_name import (
    InvalidDisplayNameError,
)


@dataclass(frozen=True, slots=True)
class DisplayName:
    """Represents a human-readable name shown for an Identity in the GUI
    (Admin tables, the Nav bar, etc.) instead of a raw email address.

    Session 3, Batch 16: confirmed via AskUserQuestion (2026-08-26) as a
    single free-text field, not split first/last name — this app only
    ever displays a name, never addresses or sorts by surname
    specifically.

    A DisplayName is an immutable Value Object. `from_string` enforces
    "required, non-empty" — the real rule for a genuine registration or
    edit. `empty()` deliberately bypasses that rule; see its own
    docstring for why an escape hatch like this exists at all.

    Attributes:
        value: Normalized display name text.
    """

    value: str

    MAX_LENGTH: ClassVar[int] = 100

    @classmethod
    def from_string(cls, value: str) -> DisplayName:
        """Create a DisplayName from raw input.

        Args:
            value: Raw display name text.

        Returns:
            A normalized, non-empty DisplayName.

        Raises:
            InvalidDisplayNameError:
                If the value isn't a string, is empty/whitespace-only
                after stripping, or exceeds the maximum length.
        """
        if not isinstance(value, str):
            raise InvalidDisplayNameError("Display name must be a string.")

        value = value.strip()

        if not value:
            raise InvalidDisplayNameError("Display name cannot be empty.")

        if len(value) > cls.MAX_LENGTH:
            raise InvalidDisplayNameError(
                f"Display name cannot exceed {cls.MAX_LENGTH} characters."
            )

        return cls(value=value)

    @classmethod
    def empty(cls) -> DisplayName:
        """Return a DisplayName carrying no real name at all.

        Confirmed via AskUserQuestion (2026-08-26): `display_name` is
        required at registration (`RegisterIdentity`/
        `RegisterIdentityRequestSchema` both enforce a real,
        `from_string`-validated value), but making it a no-default
        required argument on `Identity.create()`/`Identity.__init__`
        itself would force edits across every test fixture in the
        codebase that constructs an `Identity` — including Analytics's
        and Assessment's own, which have nothing to do with this batch.
        This factory is that default: it exists purely so
        `Identity.create()` has something safe to fall back to for
        callers (test doubles, mainly) that don't care about a name,
        never produced by `from_string` itself (which rejects empty
        input) — the two stay clearly distinct.
        """
        return cls(value="")

    def __str__(self) -> str:
        """Return the display name text."""
        return self.value

    def __repr__(self) -> str:
        """Return developer-friendly representation."""
        return f"DisplayName(value='{self.value}')"
