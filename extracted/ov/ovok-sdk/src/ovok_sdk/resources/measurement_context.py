"""What a person noted about a reading: body site, position, feeling and note."""

from __future__ import annotations

from collections.abc import Collection
from typing import Any

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.resources.measurement_services import EXTENSION_BASE, SNOMED, read

Resource = dict[str, Any]

BODY_POSITION_URL = "http://hl7.org/fhir/StructureDefinition/observation-bodyPosition"
FEELING_URL = f"{EXTENSION_BASE}/measurement-feeling"
FEELINGS = ("great", "good", "okay", "bad", "awful")
BODY_POSITIONS = {
    "sitting": ("33586001", "Sitting position"),
    "standing": ("10904000", "Orthostatic body position"),
    "lying": ("102538003", "Recumbent body position"),
}


def with_measurement_context(observation: Resource, context: Resource) -> Resource:
    """Return the Observation with the context's fields added.

    Args:
        observation: The reading's main Observation.
        context: Optional `body_site` (CodeableConcept), `body_position` (`sitting`,
            `standing` or `lying`), `feeling` (`great`, `good`, `okay`, `bad` or `awful`)
            and `note`. camelCase keys are accepted too.

    Returns:
        A new Observation; a field the context leaves out stays as it was.

    Raises:
        OvokValidationError: The position or feeling is not one of the listed values.
    """
    body_site = read(context, "body_site")
    position = read(context, "body_position")
    feeling = read(context, "feeling")
    note = read(context, "note")
    _require_one_of("body_position", position, BODY_POSITIONS)
    _require_one_of("feeling", feeling, FEELINGS)
    extension = []
    if position:
        extension.append(_body_position_extension(position))
    if feeling:
        extension.append({"url": FEELING_URL, "valueCode": feeling})
    result = dict(observation)
    if body_site:
        result["bodySite"] = body_site
    if extension:
        result["extension"] = [*observation.get("extension", []), *extension]
    if note:
        result["note"] = [*observation.get("note", []), {"text": note}]
    return result


def read_measurement_context(observation: Resource) -> Resource:
    """Return the context saved on a reading's main Observation.

    Args:
        observation: The Observation.

    Returns:
        The `body_site`, `body_position`, `feeling` and `note` it carries; missing ones
        are left out.
    """
    notes = [item.get("text") for item in observation.get("note", [])]
    note = "\n".join(text for text in notes if text)
    found = {
        "body_site": observation.get("bodySite"),
        "body_position": _position_of(observation),
        "feeling": _feeling_of(observation),
        "note": note,
    }
    return {key: value for key, value in found.items() if value}


def _require_one_of(name: str, value: Any, allowed: Collection[str]) -> None:
    if value and value not in allowed:
        message = f"{name} must be one of: {', '.join(allowed)}."
        raise OvokValidationError(OvokErrorDetails(message))


def _body_position_extension(position: str) -> Resource:
    code, display = BODY_POSITIONS[position]
    coding = {"system": SNOMED, "code": code, "display": display}
    return {"url": BODY_POSITION_URL, "valueCodeableConcept": {"coding": [coding]}}


def _extension(observation: Resource, url: str) -> Resource:
    extensions = observation.get("extension", [])
    return next((item for item in extensions if item.get("url") == url), {})


def _position_of(observation: Resource) -> str | None:
    concept = _extension(observation, BODY_POSITION_URL).get("valueCodeableConcept")
    codings = (concept or {}).get("coding", [])
    code = next((c.get("code") for c in codings if c.get("system") == SNOMED), None)
    return next(
        (name for name, (value, _) in BODY_POSITIONS.items() if value == code), None
    )


def _feeling_of(observation: Resource) -> str | None:
    code = _extension(observation, FEELING_URL).get("valueCode")
    return code if code in FEELINGS else None
