"""Owned, read-only EHR scenario. Diagnostics intentionally omit response data."""

import json
import re
from contextlib import contextmanager

from healthcloud.clients.ehr import EhrClient

SECTIONS = (
    "allergies",
    "conditions",
    "diagnostics",
    "directives",
    "encounters",
    "family_history",
    "functional_status",
    "immunizations",
    "medications",
    "observations",
    "procedures",
    "questionnaire_responses",
    "social_history",
    "vitals",
)


def require(condition, message):
    __tracebackhide__ = True
    if not condition:
        raise AssertionError(message)


def load_config(env):
    __tracebackhide__ = True
    require(env.get("HC_EHR_ENVIRONMENT") in {"dev", "uat"}, "Set HC_EHR_ENVIRONMENT to dev or uat")
    try:
        config = json.loads(env.get("HC_EHR_FIXTURE", ""))
    except ValueError, TypeError:
        raise ValueError("HC_EHR_FIXTURE must contain EHR fixture JSON") from None
    require(isinstance(config, dict), "HC_EHR_FIXTURE must be an object")
    require(config.get("role") == "patient", "EHR smoke supports the configured patient role")
    for key in ("tenant_id", "patient_id", "resource_id"):
        require(
            isinstance(config.get(key), str) and re.fullmatch(r"[A-Za-z0-9.-]{1,64}", config[key]),
            "Fixture requires valid tenant and FHIR IDs",
        )
    require(
        isinstance(config.get("resource_type"), str) and re.fullmatch(r"[A-Z][A-Za-z]{0,63}", config["resource_type"]),
        "Fixture requires a FHIR resource type",
    )
    require(
        config.get("subject_reference") == "Patient/" + config["patient_id"], "Fixture subject must match its patient"
    )
    token = env.get("HC_EHR_ACCESS_TOKEN")
    require(isinstance(token, str) and bool(token.strip()), "HC_EHR_ACCESS_TOKEN is required")
    return config


@contextmanager
def owned_clients(env, factory=None):
    __tracebackhide__ = True
    config = load_config(env)  # All input checks happen before client construction.
    clients = []
    try:
        if factory is None:
            ehr = EhrClient(env["HC_EHR_ENVIRONMENT"])
            clients.append(ehr)
        else:
            ehr = factory()
            clients.append(ehr)
        yield ehr, config
    finally:
        failed = False
        for client in reversed(clients):
            try:
                client.close()
                require(client._client.is_closed, "EHR client did not close")
            except Exception:
                failed = True
        if failed:
            raise AssertionError("EHR cleanup failed") from None


def run_scenario(ehr, config, env):
    __tracebackhide__ = True
    try:
        # OIDC token passthrough (there is no password /auth/login). The old
        # login fhir_patient_id check is replaced by the section reads below:
        # each must succeed for the fixture patient and echo its ID.
        ehr.set_access_token(env["HC_EHR_ACCESS_TOKEN"].strip())
        ehr.connect()
        for section in SECTIONS:
            result = getattr(ehr, "list_" + section)(config["patient_id"])
            require(isinstance(getattr(result, section), list), "EHR section must contain a list")
            require(result.patient_id == config["patient_id"], "EHR section belongs to another patient")
        filtered = ehr.list_conditions(config["patient_id"], clinical_status="active")
        require(isinstance(filtered.conditions, list), "Filtered conditions must contain a list")
        require(filtered.patient_id == config["patient_id"], "Filtered conditions belong to another patient")
        record = ehr.get_health_record(config["patient_id"])
        require(record.patient_id == config["patient_id"], "Health record belongs to another patient")
        require(isinstance(record.resources, dict), "Health record requires resources")
        resources = [item for group in record.resources.values() for item in group]
        matches = [
            item
            for item in resources
            if item.get("id") == config["resource_id"] and item.get("resourceType") == config["resource_type"]
        ]
        require(len(matches) == 1, "Expected exactly one configured health record resource")
        require(
            matches[0].get("subject", {}).get("reference") == config["subject_reference"],
            "Known resource subject does not match fixture",
        )
    except Exception:
        # SDK errors can contain credentials or clinical response bodies; keep native
        # failure status without allowing those values into traceback/JUnit output.
        raise AssertionError("EHR readback failed: authentication, section, or known-resource validation") from None


def _category(observation):
    """Category of a serialized ClinicalObservation dict or VitalReading model."""
    if isinstance(observation, dict):
        return observation.get("category")
    return getattr(observation, "category", None)


def _is_vital_sign(observation):
    # Serialized ClinicalObservation/VitalReading domain model — never raw FHIR.
    return _category(observation) == "vital-signs"


def run_observations_split_scenario(ehr, config, env):
    """Observations/vitals split readback; writes raw responses to a JSON file."""
    __tracebackhide__ = True
    import json
    from pathlib import Path

    try:
        ehr.set_access_token(env["HC_EHR_ACCESS_TOKEN"].strip())
        ehr.connect()
        patient_id = config["patient_id"]

        # 1. Consolidated record — must not carry the raw observations bucket.
        record = ehr.get_health_record(patient_id)
        require(
            "observations" not in (record.resources or {}), "Health record must not expose a raw observations bucket"
        )
        require("observations" not in (record.totals or {}), "Health record totals must not track observations")
        require(isinstance(record.resources.get("vitals"), list), "Health record requires a vitals section")

        # 2. Generic observations — mapped ClinicalObservation domain models;
        #    vital signs must be excluded by default and no raw FHIR may leak.
        observations = ehr.list_observations(patient_id)
        require(
            not any(_is_vital_sign(o) for o in observations.observations),
            "list_observations must exclude vital-sign observations by default",
        )
        require(
            observations.total == len(observations.observations),
            "Observations total must match the returned list length",
        )
        for item in observations.observations:
            require("resourceType" not in item, "list_observations must return domain models, not raw FHIR resources")

        # 3. Explicit vital-signs filter still returns them via the observations route.
        vital_signs_via_observations = ehr.list_observations(patient_id, category="vital-signs")
        require(
            all(_is_vital_sign(o) for o in vital_signs_via_observations.observations),
            "Explicit category=vital-signs must return only vital-sign observations",
        )

        # 4. Dedicated vitals route — mapped VitalReading models, same vital-sign set.
        vitals = ehr.list_vitals(patient_id)
        require(vitals.total == vital_signs_via_observations.total, "Vitals route and filtered observations disagree")
        for reading in vitals.vitals:
            require(
                not hasattr(reading, "resourceType"),
                "list_vitals must return VitalReading domain models, not raw FHIR resources",
            )
            require(_is_vital_sign(reading), "Every vital reading must be a vital-signs observation")

        output = Path(
            env.get("HC_EHR_RESPONSES_FILE")
            or Path(env.get("HC_INTEGRATION_REPORT_DIR", "report/python")) / "ehr-observations-split-responses.json"
        )
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(
            json.dumps(
                {
                    "patient_id": patient_id,
                    "record": record.model_dump(mode="json"),
                    "observations": observations.model_dump(mode="json"),
                    "observations_vital_signs": vital_signs_via_observations.model_dump(mode="json"),
                    "vitals": vitals.model_dump(mode="json"),
                    "summary": {
                        "record_sections": sorted((record.resources or {}).keys()),
                        "record_has_observations_bucket": False,
                        "observations_total": observations.total,
                        "vital_signs_total": vitals.total,
                        "vitals_and_filtered_observations_agree": True,
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    except Exception:
        raise AssertionError(
            "EHR observations-split readback failed: authentication, split validation, or response-file write"
        ) from None
