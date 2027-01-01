"""Event metadata that only the live event broker publish carries.

The metadata is kept off ``Event.metadata``, so the tracker, tracker stores,
``rasa export`` and the anonymization topics never see it. It lives on the
in-memory event only and is gone once the event is serialized or reloaded.
"""

from __future__ import annotations

import copy
from typing import Any, Mapping

from rasa.shared.core.events import Event

_BROKER_ONLY_METADATA_ATTRIBUTE = "_broker_only_metadata"


def attach_broker_only_metadata(event: Event, metadata: Mapping[str, Any]) -> None:
    """Attach *metadata* to the live event broker publish of *event*.

    Replaces metadata attached earlier. ``event.metadata`` is not changed.
    """
    setattr(event, _BROKER_ONLY_METADATA_ATTRIBUTE, dict(metadata))


def with_broker_only_metadata(event: Event) -> Event:
    """Return *event* with its broker-only metadata merged into ``metadata``.

    Returns *event* itself when nothing is attached, and otherwise a shallow
    copy, so the tracker's event is not changed. Attached keys win over keys
    of the same name in ``event.metadata``.
    """
    attached = getattr(event, _BROKER_ONLY_METADATA_ATTRIBUTE, None)
    if not attached:
        return event
    merged = copy.copy(event)
    merged.metadata = {**event.metadata, **attached}
    return merged


def deepcopy_without_broker_only_metadata(event: Event) -> Event:
    """Return a deep copy of *event* that carries no broker-only metadata.

    For copies that will never be published raw. The attached metadata, such
    as rephraser prompts, can be large, so it is left out before copying
    rather than copied and thrown away. *event* itself is not changed.
    """
    event_copy = copy.copy(event)
    vars(event_copy).pop(_BROKER_ONLY_METADATA_ATTRIBUTE, None)
    return copy.deepcopy(event_copy)
