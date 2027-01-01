"""Consumer proof for previously stale models refreshed from canonical inputs."""

import json
from datetime import date

import pytest

from healthcloud.models.openapi_generated.appointments.models.appointment_type import AppointmentType
from healthcloud.models.openapi_generated.appointments.models.book_appointment_request import BookAppointmentRequest
from healthcloud.models.openapi_generated.appointments.models.pool_type import PoolType
from healthcloud.models.openapi_generated.ori.models.connect_response import ConnectResponse as OriConnectResponse
from healthcloud.models.openapi_generated.ori.models.create_ori_order_request import CreateOriOrderRequest
from healthcloud.models.openapi_generated.ori.models.get_ori_order_response import GetOriOrderResponse
from healthcloud.models.openapi_generated.provider.models.login_response import LoginResponse
from healthcloud.models.openapi_generated.rppg.models.connect_response import ConnectResponse as RppgConnectResponse
from healthcloud.models.openapi_generated.session.models.connect_response import (
    ConnectResponse as SessionConnectResponse,
)
from healthcloud.models.openapi_generated.tenantadmin.models.update_platform_account_request import (
    UpdatePlatformAccountRequest,
)
from healthcloud.models.openapi_generated.vitals.models.blood_pressure import BloodPressure
from healthcloud.models.openapi_generated.vitals.models.body_height import BodyHeight
from healthcloud.models.openapi_generated.vitals.models.body_temperature import BodyTemperature
from healthcloud.models.openapi_generated.vitals.models.body_weight import BodyWeight
from healthcloud.models.openapi_generated.vitals.models.connect_response import ConnectResponse as VitalsConnectResponse
from healthcloud.models.openapi_generated.vitals.models.heart_rate import HeartRate
from healthcloud.models.openapi_generated.vitals.models.pulse_oximetry import PulseOximetry


def test_native_internal_ori_required_tenant_nested_date_and_enum_round_trip():
    payload = {
        "tenant_id": "synthetic-tenant",
        "patient": {
            "mrn": "synthetic-mrn",
            "first_name": "Synthetic",
            "last_name": "Example",
            "date_of_birth": "2000-01-01",
            "gender": "male",
        },
    }
    result = CreateOriOrderRequest.from_dict(payload)
    assert result.patient.date_of_birth == date(2000, 1, 1)
    assert json.loads(result.to_json()) == payload
    assert CreateOriOrderRequest.from_json(result.to_json()) == result
    with pytest.raises(ValueError):
        CreateOriOrderRequest.from_dict({"patient": payload["patient"]})
    with pytest.raises(ValueError):
        CreateOriOrderRequest.from_dict({**payload, "tenant_id": None})
    with pytest.raises(ValueError):
        CreateOriOrderRequest.from_dict({**payload, "patient": {**payload["patient"], "gender": "invalid"}})


@pytest.mark.parametrize("cdx_result", [None, {"analyte": "synthetic", "readings": [0, True, "synthetic"]}])
def test_native_internal_ori_nullable_open_cdx_result_round_trip(cdx_result):
    payload = {
        "order_id": "synthetic-order",
        "patient_id": "synthetic-patient",
        "cdx_result": cdx_result,
        "complete": cdx_result is not None,
    }
    result = GetOriOrderResponse.from_dict(payload)
    assert result.to_dict() == payload
    assert GetOriOrderResponse.from_json(result.to_json()) == result


def test_native_internal_ori_connectivity_stays_two_required_strings():
    payload = {"service": "ori-api", "status": "connected"}
    assert OriConnectResponse.from_dict(payload).to_dict() == payload
    for invalid in ({"service": "ori-api"}, {"service": 123, "status": "connected"}):
        with pytest.raises(ValueError):
            OriConnectResponse.from_dict(invalid)


@pytest.mark.parametrize(
    "model,payload,null_fields",
    [
        (BloodPressure, {"systolic": 120, "diastolic": 80, "arm": None, "position": None}, {"arm", "position"}),
        (HeartRate, {"rate": 72, "rhythm": None}, {"rhythm"}),
        (
            PulseOximetry,
            {"spo2": 99, "fio2": None, "flow_rate": None, "on_supplemental_oxygen": False},
            {"fio2", "flow_rate"},
        ),
    ],
)
def test_native_vitals_standalone_null_defaults_round_trip(model, payload, null_fields):
    result = model.from_dict(payload)
    assert result.to_dict() == payload
    assert model.from_json(result.to_json()) == result
    for field in null_fields:
        assert model.model_fields[field].default is None
        assert getattr(result, field) is None


@pytest.mark.parametrize(
    "model,valid,invalid",
    [
        (BloodPressure, {"systolic": 120, "diastolic": 80}, {"systolic": 0, "diastolic": 80}),
        (HeartRate, {"rate": 350}, {"rate": 351}),
        (BodyTemperature, {"value": 37}, {"value": 50}),
        (BodyHeight, {"value": 180}, {"value": 0}),
        (BodyWeight, {"value": 70}, {"value": 0}),
        (PulseOximetry, {"spo2": 100, "fio2": 21, "flow_rate": 0}, {"spo2": 101}),
    ],
)
def test_native_vitals_numeric_constraint_meaning_is_preserved(model, valid, invalid):
    model(**valid)
    with pytest.raises(ValueError):
        model(**invalid)


def test_native_vitals_connectivity_environment_remains_required():
    payload = {"environment": "synthetic", "service": "vitals-api", "status": "connected"}
    assert VitalsConnectResponse.from_dict(payload).to_dict() == payload
    with pytest.raises(ValueError):
        VitalsConnectResponse(service="vitals-api", status="connected")


@pytest.mark.parametrize(
    "service,model",
    [
        ("session", SessionConnectResponse),
        ("rppg", RppgConnectResponse),
    ],
)
def test_native_connectivity_required_strict_strings_round_trip(service, model):
    payload = {"service": service, "status": "connected"}
    result = model.from_dict(payload)
    assert result.to_dict() == payload
    assert model.from_json(result.to_json()) == result
    assert set(model.model_fields) == {"service", "status"}
    for field in ("service", "status"):
        missing = dict(payload)
        missing.pop(field)
        with pytest.raises(ValueError):
            model.from_dict(missing)
        for invalid in (None, 123):
            with pytest.raises(ValueError):
                model.from_dict({**payload, field: invalid})


def test_optional_provider_refresh_token_round_trip():
    payload = {"access_token": "synthetic-access", "expires_in": 3600, "refresh_token": "synthetic-refresh"}
    result = LoginResponse.from_dict(payload)
    assert {key: result.to_dict()[key] for key in payload} == payload
    assert LoginResponse.from_json(result.to_json()).refresh_token == payload["refresh_token"]
    assert LoginResponse(access_token="synthetic-access", expires_in=3600).refresh_token is None


def test_optional_tenantadmin_default_provider_round_trip():
    payload = {"default_provider": {"name": "Synthetic Clinician", "npi": "1234567890"}}
    result = UpdatePlatformAccountRequest.from_dict(payload)
    sent = {key: value for key, value in result.to_dict()["default_provider"].items() if value is not None}
    assert sent == payload["default_provider"]
    assert UpdatePlatformAccountRequest.from_json(result.to_json()).default_provider.npi == "1234567890"
    assert UpdatePlatformAccountRequest().default_provider is None


def test_native_appointments_required_and_nullable_request_round_trip():
    payload = {"patient_id": "synthetic-patient", "slot_id": "synthetic-slot", "note": None}
    result = BookAppointmentRequest.from_dict(payload)
    assert {key: result.to_dict()[key] for key in payload} == payload
    assert result.start is None
    assert BookAppointmentRequest.from_json(result.to_json()) == result
    with pytest.raises(ValueError):
        BookAppointmentRequest.from_dict({"patient_id": "synthetic-patient"})


def test_native_standalone_appointments_enum_values_are_preserved():
    assert [value.value for value in AppointmentType] == ["ROUTINE", "WALKIN", "CHECKUP", "FOLLOWUP", "Emergency"]
    assert [value.value for value in PoolType] == ["patient", "provider", "person", "tenantadmin"]
    assert AppointmentType.from_json('"Emergency"') is AppointmentType.EMERGENCY
    assert PoolType.from_json('"tenantadmin"') is PoolType.TENANTADMIN
    with pytest.raises(ValueError):
        AppointmentType("EMERGENCY")
    with pytest.raises(ValueError):
        PoolType("unknown")
