"""Classify normalized Alexa Review Voice History (RVH) records.

SPDX-License-Identifier: Apache-2.0
"""

from collections.abc import Mapping

_VOICE_TYPES = frozenset({"GENERAL", "CIF", "NO_TEXT_OR_AUDIO_STORED"})
_MEANINGFUL_TYPES = _VOICE_TYPES | {"ROUTINES_3P"}


def activity_rejection_reason(record: object) -> str | None:
    """Explain why a normalized record is not eligible as meaningful activity.

    Return None for eligible voice or routine activity. Classification is
    provisional and conservative; unknown utterance types remain available to
    history consumers but are not classified as meaningful activity.
    """
    if not isinstance(record, Mapping):
        return "malformed_record"
    serial = record.get("deviceSerialNumber")
    if not isinstance(serial, str) or not serial.strip():
        return "missing_serial"
    kind = record.get("utteranceType")
    if not isinstance(kind, str) or kind not in _MEANINGFUL_TYPES:
        return "unsupported_utterance_type"
    if kind in _VOICE_TYPES:
        description = record.get("description")
        summary = (
            description.get("summary") if isinstance(description, Mapping) else None
        )
        if not isinstance(summary, str) or not any(char.isalnum() for char in summary):
            return "invalid_summary"
    timestamp = record.get("creationTimestamp")
    return None if _valid_timestamp(timestamp) else "invalid_timestamp"


def _valid_timestamp(value: object) -> bool:
    """Check a positive integer timestamp, including numeric strings."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return False
    try:
        return int(value) > 0
    except (TypeError, ValueError, OverflowError):
        return False


def is_meaningful_activity(record: object) -> bool:
    """Return whether a normalized record represents meaningful Alexa activity.

    Human voice records need a meaningful transcript, but routine-generated
    activity does not. All records need a device serial and positive timestamp.
    """
    return activity_rejection_reason(record) is None


def is_voice_activity(record: object) -> bool:
    """Return whether a normalized record is eligible for Last Called.

    Only confirmed voice utterance types qualify. Routine-generated activity
    and unrecognized types do not, even if they have a transcript.
    """
    return (
        isinstance(record, Mapping)
        and is_meaningful_activity(record)
        and record.get("utteranceType") in _VOICE_TYPES
    )
