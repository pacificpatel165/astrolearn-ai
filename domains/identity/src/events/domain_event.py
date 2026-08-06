"""Domain Event Protocol."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class DomainEvent(Protocol):
    """Structural type shared by every Identity domain event.

    Each concrete event is an independent, immutable dataclass rather than
    a subclass of a shared base — this matches the flat, no-inheritance
    style already used for value objects and entities in this domain. The
    Protocol only guarantees every event carries an `occurred_at`
    timestamp, which is enough for the application layer to log, order,
    or route events without needing to know their concrete type.

    `occurred_at` is declared as a read-only property, not a plain
    attribute: every concrete event is a frozen dataclass, so its fields
    are readable but not settable. A plain `occurred_at: datetime`
    attribute here would require mypy to treat it as writable, which no
    frozen dataclass can satisfy.
    """

    @property
    def occurred_at(self) -> datetime: ...
