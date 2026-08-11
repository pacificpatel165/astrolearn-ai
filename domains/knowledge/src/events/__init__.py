"""
Knowledge Domain Events.
"""

from .domain_event import DomainEvent
from .fact_added import FactAdded

__all__ = [
    "DomainEvent",
    "FactAdded",
]
