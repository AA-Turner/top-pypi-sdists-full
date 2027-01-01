"""Per-type rules that turn a measurement into Observation details and show it as text."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from math import isfinite, trunc
from typing import Any

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError

Resource = dict[str, Any]

LOINC = "http://loinc.org"
UCUM = "http://unitsofmeasure.org"
SNOMED = "http://snomed.info/sct"
MDC = "urn:oid:2.16.840.1.113883.6.24"
MEASUREMENT_TYPE_SYSTEM = "https://sdk.ovok.com/fhir/CodeSystem/measurement-type"
EXTENSION_BASE = "http://ovok.com/fhir/StructureDefinition"
SEGMENT_IDENTIFIER_SYSTEM = (
    "https://api.ovok.com/fhir/StructureDefinition/recording-segment-id"
)
BLOOD_PRESSURE_STATUS_URL = f"{EXTENSION_BASE}/blood-pressure-measurement-status"
DURATION_COMPONENT_SYSTEM = f"{EXTENSION_BASE}/observation-component"
EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)

SYSTOLIC = "8480-6"
DIASTOLIC = "8462-4"
PULSE_RHYTHM = "364095004"
REGULAR_RHYTHM = "271636001"
IRREGULAR_RHYTHM = "61086009"
URINE_PROBLEMS = "25548-9"
BLOOD_PRESSURE_PANEL = "85354-9"
URINE_DIPSTICK_PANEL = "24357-6"
LIPID_PANEL = "100898-6"
SPIROMETRY_PANEL = "81459-0"
ECG_WAVEFORM = "131328"
PULSE_WAVE = "150452"
GLUCOSE_KETONE_INDEX = "glucose-ketone-index"
UNSAVEABLE_ECG = "An ECG needs its recording duration to be saved."

MAX_ECG_SEGMENT_SECONDS = 5 * 60
MAX_ECG_DATA_CHARACTERS = 750_000
ECG_CHARACTERS_PER_SAMPLE = 7
ECG_SAMPLE_DECIMALS = 3
MILLISECONDS_PER_SECOND = 1_000
NO_VALUE = "E"

UCUM_CODES = {
    "%": "%",
    "°C": "Cel",
    "10³/µL": "10*3/uL",
    "bpm": "/min",
    "breaths/min": "/min",
    "g": "g",
    "g/dL": "g/dL",
    "INR": "{INR}",
    "kcal": "kcal",
    "kg": "kg",
    "mg/dL": "mg/dL",
    "mL": "mL",
    "mL/kg/min": "mL/kg/min",
    "mmHg": "mm[Hg]",
    "mmol/L": "mmol/L",
    "ms": "ms",
    "mV": "mV",
    "s": "s",
    "score": "{score}",
    "steps": "{steps}",
}
MDC_CODES = {ECG_WAVEFORM, PULSE_WAVE}
OVOK_CODES = {GLUCOSE_KETONE_INDEX}

URINE_ANALYTES = (
    ("uro", "50563-6", "Urobilinogen", "mg/dL", "mg/dL"),
    ("bld", "50559-4", "Hemoglobin", "RBC/µL", "/uL"),
    ("bil", "53327-3", "Bilirubin", "mg/dL", "mg/dL"),
    ("ket", "50557-8", "Ketones", "mg/dL", "mg/dL"),
    ("glu", "53328-1", "Glucose", "mg/dL", "mg/dL"),
    ("pro", "50561-0", "Protein", "mg/dL", "mg/dL"),
    ("ph", "50560-2", "Urine pH", "[pH]", "[pH]"),
    ("nit", "50558-6", "Nitrite", None, None),
    ("leu", "60026-2", "Leukocyte esterase", "WBC/µL", "/uL"),
    ("sg", "53326-5", "Specific gravity", None, "1"),
    ("vc", "5768-7", "Ascorbate (vitamin C)", "mg/dL", "mg/dL"),
    ("mal", "14957-5", "Microalbumin", "mg/dL", "mg/dL"),
    ("cr", "2161-8", "Creatinine", "mg/dL", "mg/dL"),
    ("uca", "3086-6", "Urate", "mg/dL", "mg/dL"),
    ("ca", "17862-4", "Calcium", "mg/dL", "mg/dL"),
)
URINE_PRESENCE_ANALYTES = {"nit"}
URINE_POSITIVE = ("10828004", "Positive")
URINE_NEGATIVE = ("260385009", "Negative")
URINE_THRESHOLDS = {
    "uro": (0.1, 1.0),
    "bil": (None, 0),
    "ket": (0, 15),
    "glu": (None, 0),
    "pro": (0, 14),
    "ph": (4.5, 8.0),
    "bld": (None, 0),
    "nit": (None, 0),
    "leu": (0, 25),
    "sg": (1.003, 1.03),
}

LIPID_COMPONENTS = (
    ("total_cholesterol", "Total cholesterol", "2093-3", "14647-2"),
    ("hdl_cholesterol", "HDL cholesterol", "2085-9", "14646-4"),
    ("ldl_cholesterol", "LDL cholesterol", "13457-7", "39469-2"),
    ("triglycerides", "Triglycerides", "2571-8", "14927-8"),
    ("total_cholesterol_hdl_ratio", "Total cholesterol/HDL ratio", "9830-1", None),
)

SPIROMETRY_COMPONENTS = (
    ("fvc", "FVC", "19870-5", "L"),
    ("fev1", "FEV1", "20150-9", "L"),
    ("fev0.5", "FEV0.5", "20148-3", "L"),
    ("fev1/fvc", "FEV1/FVC", "19926-5", "%"),
    ("pef", "PEF", "33452-4", "L/s"),
    ("fef25", "FEF25", "65821-1", "L/s"),
    ("fef50", "FEF50", "65822-9", "L/s"),
    ("fef75", "FEF75", "65823-7", "L/s"),
    ("fef2575", "FEF25-75", "19927-3", "L/s"),
)


@dataclass(frozen=True)
class MeasurementField:
    """One value of a measurement and how its Observation stores it.

    Attributes:
        key: The value's key on the measurement, in snake_case.
        code: Code of the Observation that carries it.
        display: Display name of that code.
        unit: Unit the value is stored in.
        decimals: Decimal places the value is rounded to.
        additional_codes: Further codes of the same Observation.
    """

    key: str
    code: str
    display: str
    unit: str
    decimals: int
    additional_codes: tuple[str, ...] = ()

    def concept(self) -> Resource:
        """Return the Observation code as a CodeableConcept.

        Returns:
            The concept, primary code first.
        """
        codes = (self.code, *self.additional_codes)
        coding = [
            {"code": code, "display": self.display, "system": _system_of(code)}
            for code in codes
        ]
        return {"coding": coding, "text": self.display}


SINGLE_VALUE_FIELDS = {
    "blood-glucose": MeasurementField(
        "blood_glucose", "2340-8", "Blood Glucose", "mg/dL", 1
    ),
    "body-temperature": MeasurementField(
        "body_temp", "8310-5", "Body Temperature", "°C", 2
    ),
    "body-weight": MeasurementField("body_weight", "29463-7", "Body Weight", "kg", 2),
    "heart-rate-variability": MeasurementField(
        "heart_rate_variability", "80404-7", "Heart Rate Variability", "ms", 1
    ),
    "heart-rate": MeasurementField("heart_rate", "8867-4", "Heart Rate", "bpm", 0),
    "respiratory-rate": MeasurementField(
        "respiratory_rate", "9279-1", "Respiratory Rate", "breaths/min", 1
    ),
    "resting-heart-rate": MeasurementField(
        "resting_heart_rate", "40443-4", "Resting Heart Rate", "bpm", 0
    ),
    "vo2-max": MeasurementField("vo2_max", "60842-2", "VO2 Max", "mL/kg/min", 1),
    "walking-heart-rate-average": MeasurementField(
        "walking_heart_rate_average", "40442-6", "Walking Heart Rate Average", "bpm", 0
    ),
    "hemoglobin-a1c": MeasurementField("hemoglobin_a1c", "4548-4", "HbA1c", "%", 1),
    "blood-ketone": MeasurementField(
        "blood_ketone", "104816-4", "Blood Ketone", "mmol/L", 1
    ),
    "blood-lactate": MeasurementField(
        "blood_lactate", "32693-4", "Blood Lactate", "mmol/L", 1
    ),
    "creatinine": MeasurementField("creatinine", "2160-0", "Creatinine", "mg/dL", 2),
    "serum-uric-acid": MeasurementField(
        "serum_uric_acid", "3084-1", "Uric Acid", "mg/dL", 1
    ),
    "inr": MeasurementField("inr", "34714-6", "INR", "INR", 1),
    "hemoglobin": MeasurementField("hemoglobin", "718-7", "Hemoglobin", "g/dL", 1),
    "hematocrit": MeasurementField("hematocrit", "4544-3", "Hematocrit", "%", 1),
    "total-protein": MeasurementField(
        "total_protein", "2885-2", "Total Protein", "g/dL", 1
    ),
    "white-blood-cells": MeasurementField(
        "white_blood_cells", "6690-2", "White Blood Cells", "10³/µL", 1
    ),
    "glucose-ketone-index": MeasurementField(
        "glucose_ketone_index", GLUCOSE_KETONE_INDEX, "Glucose Ketone Index", "", 1
    ),
    "stress-level": MeasurementField(
        "stress_level", "94086-2", "Stress Level", "score", 0
    ),
    "blood-alcohol-content": MeasurementField(
        "blood_alcohol_content", "5640-8", "Blood Alcohol", "%", 3
    ),
    "water-intake": MeasurementField("water_intake", "9000-1", "Water Intake", "mL", 0),
    "calories-consumed": MeasurementField(
        "calories_consumed", "9052-2", "Calories Consumed", "kcal", 0
    ),
    "carbohydrate-intake": MeasurementField(
        "carbohydrate_intake", "9059-7", "Carbohydrates", "g", 0
    ),
}

BLOOD_PRESSURE_FIELDS = (
    MeasurementField("systolic", SYSTOLIC, "Systolic Blood Pressure", "mmHg", 0),
    MeasurementField("diastolic", DIASTOLIC, "Diastolic Blood Pressure", "mmHg", 0),
    MeasurementField(
        "mean_arterial_pressure", "8478-0", "Mean Arterial Pressure", "mmHg", 0
    ),
    MeasurementField(
        "heart_rate", "8885-6", "Blood Pressure Heart Rate", "bpm", 0, ("8867-4",)
    ),
)
BLOOD_OXYGEN_FIELDS = (
    MeasurementField("blood_oxygen", "2708-6", "Oxygen Saturation", "%", 0),
    MeasurementField("pulse_rate", "8889-8", "Heart Rate", "bpm", 0, ("8867-4",)),
    MeasurementField("pulse_wave", PULSE_WAVE, "Pulse wave", "", 0),
)
STEP_COUNT_FIELD = MeasurementField("step_count", "41950-7", "Step Count", "steps", 0)
ECG_FIELDS = (
    MeasurementField("diagram_points", ECG_WAVEFORM, "ECG", "mV", 0),
    MeasurementField("heart_rate", "8886-4", "ECG Heart Rate", "bpm", 0, ("8867-4",)),
)
URINE_FIELD = MeasurementField("uro", URINE_PROBLEMS, "URINE", "problems", 0)


class _FieldService:
    """A measurement whose values each become one Observation with a quantity."""

    def __init__(self, *fields: MeasurementField) -> None:
        self.fields = fields

    def details(self, measurement: Resource) -> list[Resource]:
        return self._field_details(measurement, iso(_recorded_at(measurement)))

    def codes(self) -> tuple[str, ...]:
        return tuple(field.code for field in self.fields)

    def measurement_display(self, measurement: Resource) -> str:
        value = read(measurement, self.fields[0].key)
        return _display_text(0 if value is None else value)

    def observation_display(self, observations: list[Resource]) -> str | None:
        value = _quantity_value(observations[0] if observations else {})
        return None if value is None else _display_text(value)

    def _field_details(self, measurement: Resource, timestamp: str) -> list[Resource]:
        details = []
        for field in self.fields:
            value = _measurement_number(read(measurement, field.key))
            if value is not None:
                quantity = ucum_quantity(
                    _round_number(value, field.decimals), field.unit
                )
                details.append(
                    {
                        "code": field.concept(),
                        "effectiveDateTime": timestamp,
                        "valueQuantity": quantity,
                    }
                )
        return details


class _BloodPressureService(_FieldService):
    def details(self, measurement: Resource) -> list[Resource]:
        timestamp = iso(_recorded_at(measurement))
        details = self._field_details(measurement, timestamp)
        status = read(measurement, "status")
        if status and details and _code_of(details[0]) == SYSTOLIC:
            details[0]["extension"] = [
                {"url": BLOOD_PRESSURE_STATUS_URL, "valueString": status}
            ]
        irregular = read(measurement, "irregular_heartbeat")
        if irregular is not None:
            details.append(_pulse_rhythm(bool(irregular), timestamp))
        return details

    def codes(self) -> tuple[str, ...]:
        return (*super().codes(), PULSE_RHYTHM, BLOOD_PRESSURE_PANEL)

    def measurement_display(self, measurement: Resource) -> str:
        systolic = read(measurement, "systolic")
        diastolic = read(measurement, "diastolic")
        return f"{_display_text(systolic)}/{_display_text(diastolic)}"

    def observation_display(self, observations: list[Resource]) -> str | None:
        systolic = _value_with_code(observations, SYSTOLIC)
        diastolic = _value_with_code(observations, DIASTOLIC)
        if not systolic or not diastolic:
            return None
        return f"{_display_text(systolic)}/{_display_text(diastolic)}"


class _BloodOxygenService(_FieldService):
    def codes(self) -> tuple[str, ...]:
        return (*super().codes()[:2], "blood-oxygen-pulse-rate")

    def measurement_display(self, measurement: Resource) -> str:
        pulse = read(measurement, "pulse_rate")
        oxygen = read(measurement, "blood_oxygen")
        pulse_text = _display_text(0 if pulse is None else pulse)
        oxygen_text = _display_text(0 if oxygen is None else oxygen)
        return f"{pulse_text}/{oxygen_text}"


class _StepCountService(_FieldService):
    def details(self, measurement: Resource) -> list[Resource]:
        start = parse_date(read(measurement, "start"))
        end = parse_date(read(measurement, "end"))
        details = self._field_details(measurement, iso(start or end or _now()))
        if start and end:
            for detail in details:
                del detail["effectiveDateTime"]
                detail["effectivePeriod"] = {"start": iso(start), "end": iso(end)}
        return details


class _UrineService(_FieldService):
    def details(self, measurement: Resource) -> list[Resource]:
        timestamp = iso(_recorded_at(measurement))
        details = []
        for key, code, display, unit, unit_code in URINE_ANALYTES:
            value = number(read(measurement, key))
            if value is not None:
                details.append(
                    {
                        "code": _loinc_concept(code, display),
                        "effectiveDateTime": timestamp,
                        **_analyte_value(key, value, unit, unit_code),
                    }
                )
        return details

    def codes(self) -> tuple[str, ...]:
        analytes = tuple(code for _, code, _, _, _ in URINE_ANALYTES)
        return (URINE_PROBLEMS, *analytes, URINE_DIPSTICK_PANEL)

    def measurement_display(self, measurement: Resource) -> str:
        return str(sum(_out_of_range(measurement, key) for key in URINE_THRESHOLDS))


class _EcgService(_FieldService):
    def details(self, measurement: Resource) -> list[Resource]:
        recorded = _recorded_at(measurement)
        details = _ecg_segments(measurement, recorded, self.fields[0].concept())
        heart_rate = number(read(measurement, "heart_rate"))
        if heart_rate is not None:
            details.append(
                {
                    "code": self.fields[1].concept(),
                    "effectiveDateTime": iso(recorded),
                    "valueQuantity": ucum_quantity(_round_number(heart_rate, 0), "bpm"),
                }
            )
        return details

    def codes(self) -> tuple[str, ...]:
        return (*super().codes(), "8867-4", "ecg")

    def measurement_display(self, measurement: Resource) -> str:
        return read(measurement, "diagnostic_result") or "Unknown"

    def observation_display(self, observations: list[Resource]) -> str | None:
        interpretation = (observations[0] if observations else {}).get("interpretation")
        return interpretation[0].get("text") if interpretation else None


class _PanelService(_FieldService):
    """One Observation whose values are components, under a panel code."""

    def __init__(self, panel: Resource, codes: tuple[str, ...]) -> None:
        super().__init__()
        self._panel = panel
        self._codes = codes

    def details(self, measurement: Resource) -> list[Resource]:
        components = self._components(measurement)
        if not components:
            return []
        return [
            {
                "code": self._panel,
                "effectiveDateTime": iso(_recorded_at(measurement)),
                "component": components,
            }
        ]

    def codes(self) -> tuple[str, ...]:
        return self._codes

    def observation_display(self, observations: list[Resource]) -> str | None:
        components = [
            component
            for observation in observations
            for component in observation.get("component", [])
        ]
        values = [
            self._component_text(component)
            for component in components
            if _component_display(component) and _is_number(_quantity_value(component))
        ]
        return ", ".join(values) if values else None

    def _components(self, measurement: Resource) -> list[Resource]:
        raise NotImplementedError

    def _component_text(self, component: Resource) -> str:
        value = _display_text(_quantity_value(component))
        return f"{_component_display(component)}: {value}"


class _LipidPanelService(_PanelService):
    def __init__(self) -> None:
        codes = tuple(
            code
            for _, _, mass, molar in LIPID_COMPONENTS
            for code in (mass, molar)
            if code
        )
        panel = {
            "coding": [
                {
                    "code": LIPID_PANEL,
                    "display": "Lipid panel - Serum or Plasma",
                    "system": LOINC,
                }
            ]
        }
        super().__init__(panel, (LIPID_PANEL, *codes))

    def measurement_display(self, measurement: Resource) -> str:
        return ", ".join(
            f"{display}: {_display_text(read(measurement, key))}"
            for key, display, _, _ in LIPID_COMPONENTS
            if read(measurement, key) is not None
        )

    def _components(self, measurement: Resource) -> list[Resource]:
        unit = read(measurement, "unit") or "mg/dL"
        components = []
        for key, display, mass_code, molar_code in LIPID_COMPONENTS:
            value = number(read(measurement, key))
            code = molar_code if unit == "mmol/L" else mass_code
            if value is None or code is None:
                continue
            quantity_unit = "{ratio}" if key == "total_cholesterol_hdl_ratio" else unit
            components.append(
                {
                    "code": _loinc_concept(code, display),
                    "valueQuantity": {
                        "value": value,
                        "unit": quantity_unit,
                        "code": quantity_unit,
                        "system": UCUM,
                    },
                }
            )
        return components


class _SpirometryService(_PanelService):
    def __init__(self) -> None:
        panel = {
            "coding": [
                {
                    "code": SPIROMETRY_PANEL,
                    "display": "Spirometry panel",
                    "system": LOINC,
                }
            ]
        }
        super().__init__(panel, ())

    def measurement_display(self, measurement: Resource) -> str:
        return ", ".join(
            f"{display}: {_display_text(measurement[key])} {unit}"
            for key, display, _, unit in SPIROMETRY_COMPONENTS
            if measurement.get(key) is not None
        )

    def _components(self, measurement: Resource) -> list[Resource]:
        components = []
        for key, display, code, unit in SPIROMETRY_COMPONENTS:
            value = number(measurement.get(key))
            if value is not None:
                components.append(
                    {
                        "code": _loinc_concept(code, display),
                        "valueQuantity": {
                            "value": value,
                            "unit": unit,
                            "code": unit,
                            "system": UCUM,
                        },
                    }
                )
        return components

    def _component_text(self, component: Resource) -> str:
        unit = component["valueQuantity"].get("unit")
        return f"{super()._component_text(component)} {unit}"


class _ComponentService(_PanelService):
    """Carries a device adapter's coded components as they are."""

    def __init__(self, type_key: str, name: str) -> None:
        self._name = name
        title = name[0].upper() + name[1:]
        panel = {
            "coding": [
                {
                    "code": type_key,
                    "display": f"{title} observation",
                    "system": MEASUREMENT_TYPE_SYSTEM,
                }
            ]
        }
        super().__init__(panel, (type_key,))

    def measurement_display(self, measurement: Resource) -> str:
        return f"{len(self._components(measurement))} {self._name} metrics"

    def observation_display(self, observations: list[Resource]) -> str | None:
        count = sum(len(item.get("component", [])) for item in observations)
        return f"{count} {self._name} metrics" if count else None

    def _components(self, measurement: Resource) -> list[Resource]:
        return read(measurement, "components") or []


_URINE_SERVICE = _UrineService(URINE_FIELD)
SERVICES: dict[str, _FieldService] = {
    **{key: _FieldService(field) for key, field in SINGLE_VALUE_FIELDS.items()},
    "blood-pressure": _BloodPressureService(*BLOOD_PRESSURE_FIELDS),
    "blood-oxygen-pulse-rate": _BloodOxygenService(*BLOOD_OXYGEN_FIELDS),
    "ecg": _EcgService(*ECG_FIELDS),
    "step-count": _StepCountService(STEP_COUNT_FIELD),
    "urine-analysis": _URINE_SERVICE,
    "uric-acid": _URINE_SERVICE,
    "lipid-panel": _LipidPanelService(),
    "spirometry-panel": _SpirometryService(),
    "respiratory-therapy": _ComponentService(
        "respiratory-therapy", "respiratory therapy"
    ),
    "baby-sleep": _ComponentService("baby-sleep", "baby sleep"),
}


def service_for(type_key: str) -> _FieldService:
    """Return the rules for a measurement type.

    Args:
        type_key: The measurement type, such as `"blood-pressure"`.

    Returns:
        The type's service.

    Raises:
        OvokValidationError: The SDK cannot save this type.
    """
    service = SERVICES.get(type_key)
    if service is None:
        raise OvokValidationError(
            OvokErrorDetails(f"Service not found for type: {type_key}")
        )
    return service


def ucum_quantity(value: int | float, unit: str) -> Resource:
    """Return a quantity in `unit`, coded in UCUM when the unit has a UCUM code.

    Args:
        value: The value.
        unit: The display unit, such as `"mmHg"`; empty for none.

    Returns:
        The FHIR Quantity.
    """
    code = UCUM_CODES.get(unit)
    if code:
        return {"value": value, "unit": unit, "system": UCUM, "code": code}
    return {"value": value, "unit": unit} if unit else {"value": value}


def sampled_data(samples: list[Any], decimals: int) -> str:
    """Return SampledData's space-separated values; a sample with no value is `E`.

    Args:
        samples: The values.
        decimals: Decimal places each value is rounded to.

    Returns:
        The `data` string.
    """
    return " ".join(
        NO_VALUE
        if (value := number(sample)) is None
        else _number_string(_round_number(value, decimals))
        for sample in samples
    )


def read(mapping: Resource | None, snake: str) -> Any:
    """Return a value by its snake_case key, or by the camelCase one.

    Args:
        mapping: Where to look; `None` reads as empty.
        snake: The snake_case key.

    Returns:
        The value, or `None`.
    """
    if mapping is None:
        return None
    if snake in mapping:
        return mapping[snake]
    return mapping.get(camel(snake))


def camel(value: str) -> str:
    """Return a snake_case key in camelCase.

    Args:
        value: The snake_case key.

    Returns:
        The camelCase key.
    """
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


def _recorded_at(measurement: Resource) -> datetime:
    return parse_date(read(measurement, "recorded_at")) or _now()


def parse_date(value: Any) -> datetime | None:
    """Return a datetime for a datetime, date or ISO string; naive values are UTC.

    Args:
        value: The value.

    Returns:
        The datetime, or `None` when the value is no date.
    """
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    if isinstance(value, str):
        try:
            return parse_date(datetime.fromisoformat(value.replace("Z", "+00:00")))
        except ValueError:
            return None
    return None


def iso(value: datetime | date | str) -> str:
    """Return a time as UTC ISO 8601 with milliseconds; an unparseable string is kept.

    Args:
        value: The time.

    Returns:
        The ISO string.
    """
    parsed = parse_date(value)
    if parsed is None:
        return str(value)
    utc = parsed.astimezone(timezone.utc)
    return utc.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _epoch_milliseconds(value: datetime) -> int:
    return (value - EPOCH) // timedelta(milliseconds=1)


def _from_epoch_milliseconds(milliseconds: float) -> datetime:
    return EPOCH + timedelta(milliseconds=trunc(milliseconds))


def _now() -> datetime:
    return datetime.now(timezone.utc)


def number(value: Any) -> float | None:
    """Return a finite number, or `None` for anything else.

    Args:
        value: The value.

    Returns:
        The number.
    """
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if isfinite(result) else None


def _measurement_number(value: Any) -> float | None:
    if value is None:
        return None
    result = number(value)
    if result is None:
        raise OvokValidationError(
            OvokErrorDetails("A measurement value must be a finite number.")
        )
    return result


def _round_number(value: float, decimals: int) -> int | float:
    # Rounds the exact binary value half up, as JavaScript's toFixed does.
    quantum = Decimal(1).scaleb(-decimals)
    rounded = float(Decimal.from_float(value).quantize(quantum, rounding=ROUND_HALF_UP))
    return int(rounded) if rounded.is_integer() else rounded


def _number_string(value: int | float) -> str:
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _display_text(value: Any) -> str:
    return _number_string(value) if _is_number(value) else str(value)


def _system_of(code: str) -> str:
    if code in MDC_CODES:
        return MDC
    if code in OVOK_CODES:
        return MEASUREMENT_TYPE_SYSTEM
    return LOINC


def _loinc_concept(code: str, display: str) -> Resource:
    return {
        "coding": [{"code": code, "display": display, "system": LOINC}],
        "text": display,
    }


def _pulse_rhythm(irregular: bool, timestamp: str) -> Resource:
    rhythm = IRREGULAR_RHYTHM if irregular else REGULAR_RHYTHM
    return {
        "code": {
            "coding": [
                {"code": PULSE_RHYTHM, "display": "Pulse rhythm", "system": SNOMED}
            ],
            "text": "Pulse rhythm",
        },
        "effectiveDateTime": timestamp,
        "valueCodeableConcept": {"coding": [{"code": rhythm, "system": SNOMED}]},
    }


def _analyte_value(
    key: str, value: float, unit: str | None, unit_code: str | None
) -> Resource:
    if key in URINE_PRESENCE_ANALYTES:
        code, display = URINE_POSITIVE if value > 0 else URINE_NEGATIVE
        coding = {"system": SNOMED, "code": code, "display": display}
        return {"valueCodeableConcept": {"coding": [coding]}}
    quantity: Resource = {"value": value}
    if unit:
        quantity["unit"] = unit
    if unit_code:
        quantity.update({"code": unit_code, "system": UCUM})
    return {"valueQuantity": quantity}


def _out_of_range(measurement: Resource, key: str) -> bool:
    value = number(read(measurement, key))
    minimum, maximum = URINE_THRESHOLDS[key]
    if value is None:
        return False
    too_low = minimum is not None and value < minimum
    too_high = maximum is not None and value > maximum
    return too_low or too_high


def _ecg_segments(
    measurement: Resource, recorded: datetime, code: Resource
) -> list[Resource]:
    points = read(measurement, "diagram_points") or []
    if not points:
        return []
    duration = number(read(measurement, "duration"))
    if duration is None or duration <= 0:
        raise OvokValidationError(OvokErrorDetails(UNSAVEABLE_ECG))
    period = duration * MILLISECONDS_PER_SECOND / len(points)
    by_duration = max(1, int(MAX_ECG_SEGMENT_SECONDS * len(points) // duration))
    by_size = max(1, MAX_ECG_DATA_CHARACTERS // ECG_CHARACTERS_PER_SAMPLE)
    max_samples = min(by_duration, by_size)
    start_ms = _epoch_milliseconds(recorded)
    recording_id = f"ecg-{start_ms}-{len(points)}"
    segments = []
    for segment_index, start in enumerate(range(0, len(points), max_samples)):
        samples = points[start : start + max_samples]
        segment_start = _from_epoch_milliseconds(start_ms + start * period)
        segment_end = _from_epoch_milliseconds(
            _epoch_milliseconds(segment_start) + len(samples) * period
        )
        segment: Resource = {
            "code": code,
            "valueSampledData": {
                "origin": ucum_quantity(0, "mV"),
                "period": period,
                "dimensions": 1,
                "data": sampled_data(samples, ECG_SAMPLE_DECIMALS),
            },
            "id": recording_id
            if segment_index == 0
            else f"{recording_id}-{segment_index}",
            "identifier": [
                {
                    "system": SEGMENT_IDENTIFIER_SYSTEM,
                    "value": f"{recording_id}/{segment_index}",
                }
            ],
            "effectivePeriod": {"start": iso(segment_start), "end": iso(segment_end)},
        }
        if segment_index == 0:
            segment.update(_first_segment_details(measurement, duration))
        else:
            segment["hasMember"] = [{"reference": f"Observation/{recording_id}"}]
        segments.append(segment)
    return segments


def _first_segment_details(measurement: Resource, duration: float) -> Resource:
    details: Resource = {"component": [_duration_component(duration)]}
    diagnostic = read(measurement, "diagnostic_result")
    if diagnostic:
        details["interpretation"] = [{"text": diagnostic}]
    return details


def _duration_component(duration: float) -> Resource:
    return {
        "code": {
            "text": "measurement-duration",
            "coding": [
                {"system": DURATION_COMPONENT_SYSTEM, "code": "measurement-duration"}
            ],
        },
        "id": "measurement-duration",
        "valueQuantity": {"value": duration, "unit": "s", "code": "s", "system": UCUM},
    }


def _code_of(observation: Resource) -> str | None:
    coding = observation.get("code", {}).get("coding") or [{}]
    return coding[0].get("code")


def _quantity_value(item: Resource) -> Any:
    return (item.get("valueQuantity") or {}).get("value")


def _value_with_code(observations: list[Resource], code: str) -> Any:
    match = next((item for item in observations if _code_of(item) == code), {})
    return _quantity_value(match)


def _component_display(component: Resource) -> str | None:
    concept = component.get("code") or {}
    return concept.get("text") or (concept.get("coding") or [{}])[0].get("display")


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)
