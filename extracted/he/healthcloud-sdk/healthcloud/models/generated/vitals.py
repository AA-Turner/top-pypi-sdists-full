from __future__ import annotations
from typing import Optional

from dataclasses import dataclass

from ..base import ApiModel


@dataclass
class SubmitVitalsRequest(ApiModel):
    temperature: Optional[float] = None
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    heart_rate: Optional[float] = None
    systolic: Optional[float] = None
    diastolic: Optional[float] = None
    oxygen_saturation: Optional[float] = None
    encounter_id: Optional[str] = None


@dataclass
class SubmitVitalsResponse(ApiModel):
    observations: int
    patient_id: str


@dataclass
class BloodPressure(ApiModel):
    systolic: float
    diastolic: float


@dataclass
class HeartRate(ApiModel):
    rate: float


@dataclass
class Temperature(ApiModel):
    value: float
    route: Optional[str] = None


@dataclass
class Weight(ApiModel):
    value: float
    clothed: Optional[bool] = None


@dataclass
class Height(ApiModel):
    value: float


@dataclass
class PulseOximetry(ApiModel):
    spo2: float
    on_supplemental_oxygen: Optional[bool] = None


@dataclass
class VitalsResponse(ApiModel):
    vitals_id: str
    patient_id: str
    status: str
    blood_pressure: Optional[BloodPressure] = None
    heart_rate: Optional[HeartRate] = None
    temperature: Optional[Temperature] = None
    weight: Optional[Weight] = None
    height: Optional[Height] = None
    pulse_oximetry: Optional[PulseOximetry] = None
