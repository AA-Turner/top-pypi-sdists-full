"""Configured, single-use Vitals write/readback scenario."""

import json
import re
from contextlib import contextmanager
from pathlib import Path

from healthcloud.clients.ehr import EhrClient
from healthcloud.clients.vitals import VitalsClient
from healthcloud.errors import HealthCloudHTTPError, HealthCloudNetworkError
from healthcloud.models.generated.vitals import SubmitVitalsRequest

MEASUREMENTS = {
    "heart_rate": 72.0,
    "temperature": 37.0,
    "weight_kg": 70.0,
    "height_cm": 170.0,
    "oxygen_saturation": 98.0,
    "systolic": 120.0,
    "diastolic": 80.0,
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def load_config(env):
    require(env.get("HC_VITALS_ENVIRONMENT") in {"dev", "uat"}, "Set HC_VITALS_ENVIRONMENT to dev or uat")
    try:
        config = json.loads(env.get("HC_VITALS_FIXTURE", ""))
    except TypeError, ValueError:
        raise ValueError("HC_VITALS_FIXTURE must contain owned fixture JSON") from None
    require(
        isinstance(config, dict) and config.get("owned") is True and config.get("exclusive") is True,
        "Fixture must declare owned=true and exclusive=true",
    )
    require(config.get("role") == "patient", "Vitals smoke supports the configured patient role")
    for key in ("tenant_id", "patient_id"):
        require(
            isinstance(config.get(key), str) and re.fullmatch(r"[A-Za-z0-9.-]{1,64}", config[key]),
            "Fixture requires valid tenant and FHIR IDs",
        )
    require(config.get("retained_writes_acknowledged") is True, "Fixture must acknowledge retained writes")
    require(env.get("HC_VITALS_ACCESS_TOKEN", "").strip(), "HC_VITALS_ACCESS_TOKEN is required")
    return config


@contextmanager
def owned_clients(env, factory=None):
    config = load_config(env)
    clients = []
    try:
        if factory is None:
            ehr = EhrClient(env["HC_VITALS_ENVIRONMENT"])
            vitals = VitalsClient(env["HC_VITALS_ENVIRONMENT"])
        else:
            ehr, vitals = factory()
        clients.extend((ehr, vitals))
        yield ehr, vitals, config
    finally:
        failed = False
        for client in reversed(clients):
            try:
                client.close()
                require(client._client.is_closed, "Vitals client did not close")
            except Exception:
                failed = True
        if failed:
            raise AssertionError("Vitals cleanup failed") from None


def write_journal(env, status, patient_id):
    root = Path(env.get("HC_INTEGRATION_REPORT_DIR", "report/python"))
    root.mkdir(parents=True, exist_ok=True)
    (root / "vitals-journal.json").write_text(
        json.dumps({"status": status, "patient_id": patient_id, "retained": True})
    )


def run_scenario(ehr, vitals, config, env):
    """No retries or rollback: an outcome after POST is journaled as retained."""
    posted = False
    try:
        # OIDC token passthrough (there is no password /auth/login). The
        # baseline read below must succeed for the fixture patient and echo its
        # ID, which replaces the old login fhir_patient_id check.
        for client in (ehr, vitals):
            client.set_access_token(env["HC_VITALS_ACCESS_TOKEN"].strip())
        baseline = ehr.list_observations(config["patient_id"])
        require(
            baseline.patient_id == config["patient_id"] and baseline.total == 0 and baseline.observations == [],
            "Fixture must be pristine",
        )
        require(
            ("systolic" in MEASUREMENTS) == ("diastolic" in MEASUREMENTS),
            "Blood pressure requires systolic and diastolic together",
        )
        request = SubmitVitalsRequest(**MEASUREMENTS)
        result = vitals.submit(config["patient_id"], request)
        posted = True
        require(
            result.patient_id == config["patient_id"] and result.observations == 6,
            "Vitals POST has wrong patient or observation count",
        )
        observations = ehr.list_observations(config["patient_id"])
        require(
            observations.patient_id == config["patient_id"] and observations.total >= 6,
            "Post-write observations are invalid",
        )
        require(
            all(
                item.get("subject", {}).get("reference") == "Patient/" + config["patient_id"]
                for item in observations.observations
            ),
            "Observation subject does not match fixture",
        )
        projection = vitals.get_vitals(config["patient_id"])
        # Generated GetVitalsResponse parses the schema's UUID patient_id, while
        # fixture configuration intentionally keeps transport IDs as strings.
        require(str(projection.patient_id) == config["patient_id"], "Vitals projection belongs to another patient")
        require(
            projection.heart_rate.rate == MEASUREMENTS["heart_rate"]
            and projection.temperature.value == MEASUREMENTS["temperature"],
            "Vitals scalar projection changed",
        )
        require(
            projection.weight.value == MEASUREMENTS["weight_kg"]
            and projection.height.value == MEASUREMENTS["height_cm"],
            "Vitals body projection changed",
        )
        require(projection.pulse_oximetry.spo2 == MEASUREMENTS["oxygen_saturation"], "Vitals oxygen projection changed")
        require(
            projection.blood_pressure.systolic == MEASUREMENTS["systolic"]
            and projection.blood_pressure.diastolic == MEASUREMENTS["diastolic"],
            "Vitals blood-pressure projection changed",
        )
        write_journal(env, "written", config["patient_id"])
    except AssertionError as error:
        if posted:
            write_journal(env, "ambiguous-or-retained", config["patient_id"])
        # Scenario assertions are fixed, non-payload messages; retaining this
        # label makes contract fixture failures actionable without leaking an
        # SDK transport error, token, or response body into JUnit.
        raise AssertionError("Vitals write/readback failed: " + str(error)) from None
    except HealthCloudHTTPError, HealthCloudNetworkError:
        if posted:
            write_journal(env, "ambiguous-or-retained", config["patient_id"])
        raise AssertionError("Vitals write/readback failed: configured fixture validation") from None
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        if posted:
            write_journal(env, "ambiguous-or-retained", config["patient_id"])
        # Only the exception class is safe diagnostic context. It distinguishes
        # a malformed synthetic model response from a contract assertion while
        # never serialising the potentially sensitive exception value.
        raise AssertionError(
            "Vitals write/readback failed: malformed fixture response (" + type(error).__name__ + ")"
        ) from None
