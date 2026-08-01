"""Event status state machine.

Statuses: DRAFT, UNCONFIRMED, DEVELOPING, PROBABLE, CONFIRMED, DISPUTED,
RETRACTED, ARCHIVED.

Every event must carry a status distinguishing claim vs corroborated fact.
Transitions are restricted to a documented, testable set of valid edges so
review actions cannot silently skip verification steps.
"""
from __future__ import annotations

from app.models.core import EventStatus

VALID_TRANSITIONS: dict[EventStatus, set[EventStatus]] = {
    EventStatus.DRAFT: {EventStatus.UNCONFIRMED, EventStatus.ARCHIVED},
    EventStatus.UNCONFIRMED: {
        EventStatus.DEVELOPING,
        EventStatus.PROBABLE,
        EventStatus.CONFIRMED,
        EventStatus.DISPUTED,
        EventStatus.RETRACTED,
        EventStatus.ARCHIVED,
    },
    EventStatus.DEVELOPING: {
        EventStatus.PROBABLE,
        EventStatus.CONFIRMED,
        EventStatus.DISPUTED,
        EventStatus.RETRACTED,
        EventStatus.ARCHIVED,
    },
    EventStatus.PROBABLE: {
        EventStatus.CONFIRMED,
        EventStatus.DISPUTED,
        EventStatus.RETRACTED,
        EventStatus.ARCHIVED,
    },
    EventStatus.CONFIRMED: {EventStatus.DISPUTED, EventStatus.RETRACTED, EventStatus.ARCHIVED},
    EventStatus.DISPUTED: {
        EventStatus.DEVELOPING,
        EventStatus.PROBABLE,
        EventStatus.CONFIRMED,
        EventStatus.RETRACTED,
        EventStatus.ARCHIVED,
    },
    EventStatus.RETRACTED: {EventStatus.ARCHIVED},
    EventStatus.ARCHIVED: set(),
}


class InvalidTransitionError(ValueError):
    pass


def is_valid_transition(current: EventStatus, target: EventStatus) -> bool:
    if current == target:
        return True
    return target in VALID_TRANSITIONS.get(current, set())


def transition(current: EventStatus, target: EventStatus) -> EventStatus:
    if not is_valid_transition(current, target):
        raise InvalidTransitionError(f"Cannot transition event from {current} to {target}")
    return target
