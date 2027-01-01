"""Bundle entries that save Observations idempotently, and the stable IDs that name them."""

from __future__ import annotations

import json
import struct
from typing import Any
from urllib.parse import quote

from ovok_sdk.resources.measurement_builder import (
    DEVICE_READING_IDENTIFIER,
    is_reading_group,
)

Resource = dict[str, Any]
BundleEntry = dict[str, Any]

UTF16_UNIT_BYTES = 2

OFFLINE_MEASUREMENT_IDENTIFIER_SYSTEM = (
    "https://api.ovok.com/fhir/StructureDefinition/offline-measurement-id"
)


def entries_for(observations: list[Resource], options: Resource) -> list[BundleEntry]:
    """Return the entries that save one reading, later Observations linked to the first.

    Args:
        observations: The reading's Observations, main one first.
        options: As for `entry_for_observation`.

    Returns:
        One entry per Observation, reading groups last.
    """
    return [
        entry_for_observation(observation, options)
        for observation in link_observation_members(observations)
    ]


def entry_for_observation(observation: Resource, options: Resource) -> BundleEntry:
    """Return the entry that creates an Observation once, or writes over it by its identifiers.

    Args:
        observation: The Observation.
        options: `replace` writes over the Observation saved under the same reading
            identifiers; `identifier_systems` adds identifier systems that mark a reading.

    Returns:
        The Bundle entry, named by the Observation's stable ID.
    """
    identifier_systems = [
        DEVICE_READING_IDENTIFIER,
        *options.get("identifier_systems", []),
    ]
    readings = [
        f"{item['system']}|{item['value']}"
        for item in observation.get("identifier", [])
        if item.get("system") in identifier_systems
        and item.get("system")
        and item.get("value")
    ]
    stable_id = stable_measurement_id(observation)
    resource = dict(observation)
    resource["identifier"] = [
        *observation.get("identifier", []),
        {"system": OFFLINE_MEASUREMENT_IDENTIFIER_SYSTEM, "value": stable_id},
    ]
    subject = observation.get("subject", {}).get("reference")
    offline_token = f"{OFFLINE_MEASUREMENT_IDENTIFIER_SYSTEM}|{stable_id}"
    request: Resource
    if options.get("replace") and readings:
        resource.pop("id", None)
        request = {"method": "PUT", "url": f"Observation?{_search(readings, subject)}"}
    else:
        request = {
            "method": "POST",
            "url": "Observation",
            "ifNoneExist": _search([offline_token, *readings], subject),
        }
    return {"fullUrl": f"urn:uuid:{stable_id}", "request": request, "resource": resource}


def link_observation_members(observations: list[Resource]) -> list[Resource]:
    """Link later Observations to the first, and each reading group to every other.

    Args:
        observations: The reading's Observations, main one first.

    Returns:
        The linked Observations, reading groups last.
    """
    parts = _linked_to_first(
        [item for item in observations if not is_reading_group(item)]
    )
    references = [
        {"reference": f"urn:uuid:{stable_measurement_id(part)}"} for part in parts
    ]
    groups = [
        {**group, "hasMember": references}
        for group in observations
        if is_reading_group(group)
    ]
    return [*parts, *groups]


def is_observation(resource: Any) -> bool:
    """Return whether a value is an Observation resource.

    Args:
        resource: The value.

    Returns:
        True for a dict whose `resourceType` is `Observation`.
    """
    return isinstance(resource, dict) and resource.get("resourceType") == "Observation"


def stable_measurement_id(observation: Resource) -> str:
    """Return the ID that names an Observation by its content, ignoring device-reading identifiers.

    Args:
        observation: The Observation.

    Returns:
        A UUID-shaped ID.
    """
    value = dict(observation)
    identifiers = observation.get("identifier") or []
    if any(item.get("system") == DEVICE_READING_IDENTIFIER for item in identifiers):
        remaining = [
            item
            for item in identifiers
            if item.get("system") != DEVICE_READING_IDENTIFIER
        ]
        if remaining:
            value["identifier"] = remaining
        else:
            value.pop("identifier", None)
    return stable_value_id(value)


def stable_value_id(value: Any) -> str:
    """Return a UUID-shaped ID that is the same for equal JSON values.

    Args:
        value: Any JSON value.

    Returns:
        The ID.
    """
    canonical = json.dumps(
        _canonicalize(value), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    hex_value = list(
        f"{_hash(canonical)}{_hash(canonical + chr(0))}".ljust(32, "0")[:32]
    )
    hex_value[12] = "5"
    hex_value[16] = f"{(int(hex_value[16], 16) & 0x3) | 0x8:x}"
    digits = "".join(hex_value)
    return f"{digits[:8]}-{digits[8:12]}-{digits[12:16]}-{digits[16:20]}-{digits[20:]}"


def encode_search_value(value: str) -> str:
    """Encode a value for a FHIR search string, as the server's conditional searches expect.

    Args:
        value: The value, such as `system|value` or a reference.

    Returns:
        The encoded value.
    """
    return quote(value, safe="~!*'()-._")


def _search(identifiers: list[str], subject: str | None) -> str:
    search = [f"identifier={','.join(encode_search_value(item) for item in identifiers)}"]
    if subject:
        search.append(f"subject={encode_search_value(subject)}")
    return "&".join(search)


def _linked_to_first(observations: list[Resource]) -> list[Resource]:
    if not observations:
        return []
    main = observations[0]
    main_reference = f"urn:uuid:{stable_measurement_id(main)}"
    own_reference = f"Observation/{main['id']}" if main.get("id") else None
    linked = [main]
    for observation in observations[1:]:
        members = [{"reference": main_reference}]
        members.extend(
            item
            for item in observation.get("hasMember", [])
            if item.get("reference") not in {main_reference, own_reference}
        )
        linked.append({**observation, "hasMember": members})
    return linked


def _hash(value: str) -> str:
    first = 0x811C9DC5
    second = 0x01000193
    for index, code in enumerate(_utf16_code_units(value)):
        first = ((first ^ code) * 0x01000193) & 0xFFFFFFFF
        second = ((second ^ (code + index)) * 0x811C9DC5) & 0xFFFFFFFF
    return f"{first:08x}{second:08x}"


def _utf16_code_units(value: str) -> tuple[int, ...]:
    encoded = value.encode("utf-16-le", errors="surrogatepass")
    return struct.unpack(f"<{len(encoded) // UTF16_UNIT_BYTES}H", encoded)


def _canonicalize(value: Any) -> Any:
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, list):
        return [_canonicalize(item) for item in value]
    if isinstance(value, dict):
        return {key: _canonicalize(item) for key, item in sorted(value.items())}
    return value
