"""Measurement series: values taken at a fixed interval, saved as sampled data."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.resources.measurement_builder import (
    device_reference,
    reading_group,
    reading_status_and_category,
    type_key_of,
)
from ovok_sdk.resources.measurement_services import (
    camel,
    iso,
    number,
    parse_date,
    read,
    sampled_data,
    service_for,
    ucum_quantity,
)

Resource = dict[str, Any]

SERIES_IDENTIFIER_SYSTEM = "https://api.ovok.com/fhir/StructureDefinition/series-id"


def series_observations(params: Resource) -> list[Resource]:
    """Return a series as Observations, one per measured value, main one first.

    Each holds its values as `valueSampledData` across the series' `effectivePeriod`,
    with the codes of a single reading of that kind; a series of several values ends with
    their group. Save them with `ovok.measurements.save_observations`, which writes a
    series that grew over the one saved before, by its identifiers.

    Args:
        params: `series` (`measurement_type_key`, `start`, `period_ms` and `values`: one
            list per value key, `None` for a slot with no value), `patient_id`, and
            optional `device`, `status` (default `final`), `source_id` (defaults to the
            device's `sn` or `id`; with neither, the series has no identifier) and
            `former_source_ids`. camelCase keys are accepted too.

    Returns:
        The Observations; empty when the series has no value.

    Raises:
        OvokValidationError: The series lacks its start or period, or the SDK does not
            know its type.
    """
    series = params["series"]
    type_key = type_key_of(series)
    start = parse_date(read(series, "start"))
    period_ms = number(read(series, "period_ms"))
    if start is None or period_ms is None:
        message = "A series needs its start time and period_ms."
        raise OvokValidationError(OvokErrorDetails(message))
    values = read(series, "values") or {}
    slots = max([0, *(len(items or []) for items in values.values())])
    end = start + timedelta(milliseconds=slots * period_ms)
    sources = _sources(params)
    template = {
        "resourceType": "Observation",
        **reading_status_and_category(type_key),
        "status": read(params, "status") or "final",
        "subject": {"reference": f"Patient/{read(params, 'patient_id')}"},
        "device": device_reference(read(params, "device")),
        "effectivePeriod": {"start": iso(start), "end": iso(end)},
    }
    parts = []
    for field in service_for(type_key).fields:
        field_values = read(values, field.key)
        if not field_values or all(value is None for value in field_values):
            continue
        sampled = {
            "origin": ucum_quantity(0, field.unit),
            "period": period_ms,
            "dimensions": 1,
            "data": sampled_data(list(field_values), field.decimals),
        }
        parts.append(
            {
                **template,
                "code": field.concept(),
                "valueSampledData": sampled,
                **_identifier(sources, camel(field.key), start),
            }
        )
    group = reading_group(type_key, parts)
    if group is None:
        return parts
    return [*parts, {**group, **_identifier(sources, "group", start)}]


def read_series(observation: Resource) -> Resource | None:
    """Return the values of a series Observation, one per slot.

    Args:
        observation: An Observation with one-dimensional `valueSampledData`.

    Returns:
        `start` (datetime), `period_ms` and `values` (`None` for a slot with no value),
        or `None` for any other Observation.
    """
    sampled = observation.get("valueSampledData") or {}
    period = observation.get("effectivePeriod") or {}
    start = parse_date(period.get("start") or observation.get("effectiveDateTime"))
    one_dimension = (sampled.get("dimensions") or 1) == 1
    if not sampled.get("data") or not sampled.get("period") or not start:
        return None
    if not one_dimension:
        return None
    origin = (sampled.get("origin") or {}).get("value") or 0
    factor = sampled.get("factor") or 1
    values = [_slot_value(token, origin, factor) for token in sampled["data"].split()]
    return {"start": start, "period_ms": sampled["period"], "values": values}


def summarize_series(values: list[float | None]) -> Resource | None:
    """Return the lowest, highest and mean of a series' values.

    Args:
        values: The values; `None` slots are skipped.

    Returns:
        `min`, `max`, `mean` and `count`, or `None` when no slot has a value.
    """
    present = [value for value in values if value is not None]
    if not present:
        return None
    return {
        "min": min(present),
        "max": max(present),
        "mean": sum(present) / len(present),
        "count": len(present),
    }


def _sources(params: Resource) -> list[str]:
    device = read(params, "device")
    source = read(params, "source_id") or read(device, "sn") or read(device, "id")
    if not source:
        return []
    return [source, *(read(params, "former_source_ids") or [])]


def _identifier(sources: list[str], name: str, start: datetime) -> Resource:
    if not sources:
        return {}
    return {
        "identifier": [
            {
                "system": SERIES_IDENTIFIER_SYSTEM,
                "value": f"{source}|{name}|{iso(start)}",
            }
            for source in sources
        ]
    }


def _slot_value(token: str, origin: float, factor: float) -> float | None:
    value = number(token)
    return None if value is None else origin + factor * value
