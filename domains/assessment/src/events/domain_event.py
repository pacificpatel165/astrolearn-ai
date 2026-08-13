"""Domain Event Protocol."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class DomainEvent(Protocol):
    """Structural type shared by every Assessment domain event.

    Same shape and reasoning as Identity's/Knowledge's own `DomainEvent`:
    each concrete event is an independent, immutable dataclass, not a
    subclass of a shared base, and this Protocol only guarantees an
    `occurred_at` timestamp.
    """

    @property
    def occurred_at(self) -> datetime: ...
