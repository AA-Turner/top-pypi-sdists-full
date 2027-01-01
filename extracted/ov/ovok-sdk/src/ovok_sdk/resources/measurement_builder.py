"""Builds FHIR Observations from typed measurement readings and shows readings as text."""

from __future__ import annotations

from enum import Enum
from typing import Any

from ovok_sdk.resources.measurement_context import with_measurement_context
from ovok_sdk.resources.measurement_services import (
    BLOOD_PRESSURE_PANEL,
    DIASTOLIC,
    EXTENSION_BASE,
    LOINC,
    MEASUREMENT_TYPE_SYSTEM,
    SERVICES,
    SYSTOLIC,
    URINE_DIPSTICK_PANEL,
    iso,
    read,
    service_for,
)

Resource = dict[str, Any]

DEVICE_READING_IDENTIFIER = (
    "https://api.ovok.com/fhir/StructureDefinition/device-reading-id"
)
OBSERVATION_CATEGORY_SYSTEM = (
    "http://terminology.hl7.org/CodeSystem/observation-category"
)
DEVICE_USER_URL = f"{EXTENSION_BASE}/device-user"
NO_DEVICE = {"identifier": {"value": "-1"}}
DEFAULT_CATEGORY = "vital-signs"
CATEGORY_BY_TYPE = {
    "blood-glucose": "laboratory",
    "urine-analysis": "laboratory",
    "uric-acid": "laboratory",
    "lipid-panel": "laboratory",
    "ecg": "procedure",
    "spirometry-panel": "procedure",
    "step-count": "activity",
    "baby-sleep": "activity",
    "symptom-questionnaire": "survey",
    "respiratory-therapy": "therapy",
    "photo-upload": None,
}
PANELS = {
    "blood-pressure": {
        "system": LOINC,
        "code": BLOOD_PRESSURE_PANEL,
        "display": "Blood pressure panel with all children optional",
    },
    "urine-analysis": {
        "system": LOINC,
        "code": URINE_DIPSTICK_PANEL,
        "display": "Urinalysis macro (dipstick) panel - Urine",
    },
}
PANELS["uric-acid"] = PANELS["urine-analysis"]
PANEL_CODES = {BLOOD_PRESSURE_PANEL, URINE_DIPSTICK_PANEL}
BLOOD_PRESSURE_COMPONENT_CODES = (SYSTOLIC, DIASTOLIC)
DEVICE_EXTENSIONS = (
    ("device-local-name", "local_name"),
    ("device-manufacturer-name", "manufacturer_name"),
    ("device-model", "model"),
    ("device-parser", "name"),
    ("device-serial-number", "sn"),
)


class MeasurementTypeKey(str, Enum):
    """Measurement types the builder and `codes_for` understand.

    Each value is the `measurement_type_key` string the API uses, such as `"blood-pressure"`.
    """

    symptom_questionnaire = "symptom-questionnaire"
    blood_glucose = "blood-glucose"
    blood_pressure = "blood-pressure"
    ecg = "ecg"
    blood_oxygen_pulse_rate = "blood-oxygen-pulse-rate"
    body_weight = "body-weight"
    temperature = "body-temperature"
    cosinuss_multi_param = "cosinuss-multi-param"
    urine_analysis = "urine-analysis"
    uric_acid = "uric-acid"
    heart_rate = "heart-rate"
    heart_rate_variability = "heart-rate-variability"
    respiratory_rate = "respiratory-rate"
    vo2_max = "vo2-max"
    photo_upload = "photo-upload"
    spirometry_panel = "spirometry-panel"
    step_count = "step-count"
    resting_heart_rate = "resting-heart-rate"
    walking_heart_rate_average = "walking-heart-rate-average"
    lipid_panel = "lipid-panel"
    respiratory_therapy = "respiratory-therapy"
    baby_sleep = "baby-sleep"
    hemoglobin_a1c = "hemoglobin-a1c"
    blood_ketone = "blood-ketone"
    blood_lactate = "blood-lactate"
    creatinine = "creatinine"
    serum_uric_acid = "serum-uric-acid"
    inr = "inr"
    hemoglobin = "hemoglobin"
    hematocrit = "hematocrit"
    total_protein = "total-protein"
    white_blood_cells = "white-blood-cells"
    glucose_ketone_index = "glucose-ketone-index"
    stress_level = "stress-level"
    blood_alcohol_content = "blood-alcohol-content"
    water_intake = "water-intake"
    calories_consumed = "calories-consumed"
    carbohydrate_intake = "carbohydrate-intake"


def build_observations(params: Resource, subject: str) -> list[Resource]:
    """Build the Observations for one measurement reading.

    Every Observation is `final` with its FHIR category. A reading of several values ends
    with a group Observation that the save points at its parts.

    Args:
        params: `measurement` (with `measurement_type_key` and its values, and an optional
            `memory_slot` of the device user who took it), and optional `device`,
            `effective_date_time`, `source_id`, `former_source_ids` (earlier source IDs a
            save also matches) and `context` (see `with_measurement_context`). camelCase keys
            are accepted too.
        subject: Reference of the measured patient, such as `"Patient/123"`.

    Returns:
        The Observations, main one first; empty when the reading has no value.

    Raises:
        OvokValidationError: The type is unknown or a value is invalid.
    """
    effective = read(params, "effective_date_time")
    measurement = _timed(params["measurement"], effective)
    type_key = type_key_of(measurement)
    fields = {
        "resourceType": "Observation",
        **reading_status_and_category(type_key),
        "subject": {"reference": subject},
        "device": device_reference(read(params, "device")),
    }
    observations = [
        _dated({**fields, **details}, effective)
        for details in service_for(type_key).details(measurement)
    ]
    parts = _with_context(
        with_device_user(observations, read(measurement, "memory_slot")),
        read(params, "context"),
    )
    group = reading_group(type_key, parts)
    reading = [*parts, group] if group else parts
    source_id = read(params, "source_id")
    if not source_id:
        return reading
    sources = [source_id, *(read(params, "former_source_ids") or [])]
    return _named_after_sources(reading, subject, sources)


def measurement_display(measurement: Resource) -> str:
    """Return a measurement's value as one short text, such as `120/80`; no units.

    Args:
        measurement: The measurement, with its `measurement_type_key`.

    Returns:
        The text.

    Raises:
        OvokValidationError: The SDK does not know the type.
    """
    return service_for(type_key_of(measurement)).measurement_display(measurement)


def observation_display(
    type_key: MeasurementTypeKey | str, observations: list[Resource]
) -> str | None:
    """Return a saved reading's value as one short text.

    Args:
        type_key: Measurement type of the reading.
        observations: The reading's Observations.

    Returns:
        The text, or `None` when the Observations lack the value.

    Raises:
        OvokValidationError: The SDK does not know the type.
    """
    return service_for(_key(type_key)).observation_display(observations)


def codes_for_types(types: list[MeasurementTypeKey | str] | tuple[Any, ...]) -> str:
    """Return the codes readings of the types are saved under, for a `code` search.

    Args:
        types: Measurement types; types the SDK cannot save are skipped.

    Returns:
        Comma-separated, de-duplicated codes, group codes included.
    """
    codes: dict[str, None] = {}
    for item in types:
        service = SERVICES.get(_key(item))
        codes.update(dict.fromkeys(service.codes() if service else ()))
    return ",".join(codes)


def reading_status_and_category(type_key: str) -> Resource:
    """Return the status and FHIR category every Observation of a type carries.

    Args:
        type_key: The measurement type.

    Returns:
        `status` (`final`) and, unless the type has none, `category`.
    """
    category = CATEGORY_BY_TYPE.get(type_key, DEFAULT_CATEGORY)
    if category is None:
        return {"status": "final"}
    coding = {"system": OBSERVATION_CATEGORY_SYSTEM, "code": category}
    return {"status": "final", "category": [{"coding": [coding]}]}


def with_device_user(observations: list[Resource], memory_slot: Any) -> list[Resource]:
    """Mark a reading's first Observation with the device user who took it.

    Args:
        observations: The reading's Observations.
        memory_slot: The monitor's memory slot; anything but a whole number is ignored.

    Returns:
        The Observations, the first one marked.
    """
    slot = _whole_number(memory_slot)
    if slot is None or not observations:
        return observations
    first = observations[0]
    extension = [
        *first.get("extension", []),
        {"url": DEVICE_USER_URL, "valueInteger": slot},
    ]
    return [{**first, "extension": extension}, *observations[1:]]


def reading_group(type_key: str, parts: list[Resource]) -> Resource | None:
    """Return the group Observation of a reading made of several Observations.

    It carries the reading's code, time, device and interpretation. A blood pressure's
    also holds the pressures as components, as the FHIR vital-signs profile expects.

    Args:
        type_key: The measurement type.
        parts: The reading's Observations.

    Returns:
        The group, or `None` for a reading of one Observation.
    """
    if len(parts) < 2:
        return None
    first = parts[0]
    coding = PANELS.get(type_key) or {
        "system": MEASUREMENT_TYPE_SYSTEM,
        "code": type_key,
    }
    group: Resource = {
        "resourceType": "Observation",
        "status": first.get("status"),
        "code": {"coding": [coding]},
        "subject": first.get("subject"),
    }
    for key in ("category", "device"):
        if first.get(key):
            group[key] = first[key]
    group.update(_group_time(parts))
    components = (
        _blood_pressure_components(parts) if type_key == "blood-pressure" else []
    )
    if components:
        group["component"] = components
    interpretation = next(
        (part["interpretation"] for part in parts if part.get("interpretation")), None
    )
    if interpretation:
        group["interpretation"] = interpretation
    return group


def is_reading_group(observation: Resource) -> bool:
    """Return whether an Observation groups a reading: a group code and no value.

    Args:
        observation: The Observation.

    Returns:
        `True` for a group.
    """
    if any(key.startswith("value") for key in observation):
        return False
    codings = observation.get("code", {}).get("coding", [])
    has_panel = any(
        item.get("system") == LOINC and item.get("code") in PANEL_CODES
        for item in codings
    )
    has_type_code = not observation.get("component") and any(
        item.get("system") == MEASUREMENT_TYPE_SYSTEM for item in codings
    )
    return has_panel or has_type_code


def device_reference(device: Resource | None) -> Resource:
    """Return `Observation.device` for a measurement device.

    Args:
        device: `name`, `local_name`, `manufacturer_name`, `model`, `sn`, `variant` (the
            identified `manufacturer` and `model`) and `battery_percentage`; camelCase keys
            are accepted too. Values the device did not report are left out.

    Returns:
        The reference; with no device, one whose identifier is `-1`.
    """
    if device is None:
        return dict(NO_DEVICE)
    variant = read(device, "variant") or {}
    values = {
        "local_name": read(device, "local_name"),
        "manufacturer_name": variant.get("manufacturer")
        or read(device, "manufacturer_name"),
        "model": variant.get("model") or read(device, "model"),
        "name": read(device, "name") if variant else None,
        "sn": read(device, "sn"),
    }
    extension = [
        {"url": f"{EXTENSION_BASE}/{name}", "valueString": values[key]}
        for name, key in DEVICE_EXTENSIONS
        if values[key]
    ]
    battery = read(device, "battery_percentage")
    if battery is not None:
        extension.append(
            {
                "url": f"{EXTENSION_BASE}/device-battery-percentage",
                "valueInteger": battery,
            }
        )
    display = _variant_display(variant) if variant else read(device, "name")
    result: Resource = {}
    if values["sn"]:
        result["identifier"] = {"value": values["sn"]}
    if display:
        result["display"] = display
    if extension:
        result["extension"] = extension
    return result


def type_key_of(measurement: Resource) -> str:
    """Return a measurement's type as its string value.

    Args:
        measurement: The measurement.

    Returns:
        The `measurement_type_key` value.
    """
    return _key(read(measurement, "measurement_type_key"))


def _key(type_key: Any) -> str:
    return type_key.value if isinstance(type_key, MeasurementTypeKey) else str(type_key)


def _timed(measurement: Resource, effective: Any) -> Resource:
    if read(measurement, "recorded_at") or effective is None:
        return measurement
    return {**measurement, "recorded_at": effective}


def _dated(observation: Resource, effective: Any) -> Resource:
    if effective is None or "effectivePeriod" in observation:
        return observation
    return {**observation, "effectiveDateTime": iso(effective)}


def _with_context(
    observations: list[Resource], context: Resource | None
) -> list[Resource]:
    if not context or not observations:
        return observations
    return [with_measurement_context(observations[0], context), *observations[1:]]


def _named_after_sources(
    observations: list[Resource], subject: str, sources: list[str]
) -> list[Resource]:
    named = []
    for index, observation in enumerate(observations):
        identifiers = [
            {
                "system": DEVICE_READING_IDENTIFIER,
                "value": f"{subject}/{source}/{index}",
            }
            for source in sources
        ]
        named.append(
            {
                **observation,
                "identifier": [*observation.get("identifier", []), *identifiers],
            }
        )
    return named


def _group_time(parts: list[Resource]) -> Resource:
    periods = [part["effectivePeriod"] for part in parts if part.get("effectivePeriod")]
    if periods:
        starts = sorted(period["start"] for period in periods if period.get("start"))
        ends = sorted(period["end"] for period in periods if period.get("end"))
        span = {
            "start": starts[0] if starts else None,
            "end": ends[-1] if ends else None,
        }
        return {"effectivePeriod": {k: v for k, v in span.items() if v}}
    first_time = parts[0].get("effectiveDateTime")
    return {"effectiveDateTime": first_time} if first_time else {}


def _blood_pressure_components(parts: list[Resource]) -> list[Resource]:
    components = []
    for code in BLOOD_PRESSURE_COMPONENT_CODES:
        part = next((item for item in parts if _first_code(item) == code), None)
        if part and part.get("valueQuantity"):
            components.append(
                {"code": part["code"], "valueQuantity": part["valueQuantity"]}
            )
    return components


def _first_code(observation: Resource) -> str | None:
    coding = observation.get("code", {}).get("coding") or [{}]
    return coding[0].get("code")


def _variant_display(variant: Resource) -> str:
    manufacturer = str(variant.get("manufacturer") or "")
    model = str(variant.get("model") or "")
    brand = manufacturer.split(" ")[0].lower()
    if brand and model.lower().startswith(brand):
        return model
    return f"{manufacturer} {model}"


def _whole_number(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return int(value) if float(value).is_integer() else None
