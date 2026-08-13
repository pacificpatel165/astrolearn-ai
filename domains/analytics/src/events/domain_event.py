"""Domain Event Protocol."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable


@runtime_checkable
class DomainEvent(Protocol):
    """Structural type shared by every Analytics domain event. Same
    shape and reasoning as every other domain's own `DomainEvent`.
    """

    @property
    def occurred_at(self) -> datetime: ...
