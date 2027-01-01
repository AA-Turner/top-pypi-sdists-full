"""Configured, read-only Graph medical-concept smoke scenario."""

import json
import re
from contextlib import contextmanager

from healthcloud.clients.graph import GraphClient
from healthcloud.models.generated.graph import MedicalConceptListQuery
from healthcloud.models.openapi_generated.graph.models.medical_concept_search_request import (
    MedicalConceptSearchRequest,
)


def require(condition, message):
    __tracebackhide__ = True
    if not condition:
        raise AssertionError(message)


def load_config(env):
    __tracebackhide__ = True
    require(env.get("HC_GRAPH_ENVIRONMENT") in {"dev", "uat"}, "Set HC_GRAPH_ENVIRONMENT to dev or uat")
    try:
        config = json.loads(env.get("HC_GRAPH_FIXTURE", ""))
    except ValueError, TypeError:
        raise ValueError("HC_GRAPH_FIXTURE must contain owned fixture JSON") from None
    require(isinstance(config, dict), "HC_GRAPH_FIXTURE must be an object")
    require(
        config.get("owned") is True and config.get("role") == "patient",
        "Graph smoke requires an owned patient-role fixture",
    )
    for key in ("tenant_id", "patient_id", "vocabulary", "search_term", "expected_concept_id"):
        require(isinstance(config.get(key), str) and config[key].strip(), "Fixture requires " + key)
    require(
        re.fullmatch(r"[A-Za-z0-9.-]{1,64}", config["tenant_id"]),
        "Fixture requires a valid tenant ID",
    )
    require(
        re.fullmatch(r"[A-Za-z0-9.-]{1,64}", config["patient_id"]),
        "Fixture requires a valid patient ID",
    )
    require(
        re.fullmatch(r"[A-Z][A-Z0-9_]*", config["vocabulary"]),
        "Fixture requires an uppercase vocabulary",
    )
    require(
        re.fullmatch(r"[A-Z][A-Z0-9_]*:[^\s]{1,128}", config["expected_concept_id"]),
        "Fixture requires a vocabulary-qualified concept ID",
    )
    require(
        config["expected_concept_id"].split(":", 1)[0] == config["vocabulary"],
        "Expected concept ID vocabulary must match fixture vocabulary",
    )
    token = env.get("HC_GRAPH_ACCESS_TOKEN")
    require(isinstance(token, str) and bool(token.strip()), "HC_GRAPH_ACCESS_TOKEN is required")
    return config


@contextmanager
def owned_clients(env, factory=None):
    """Validate before construction and close the owned Python client on every path."""
    config = load_config(env)
    clients = []
    try:
        if factory is None:
            graph = GraphClient(env["HC_GRAPH_ENVIRONMENT"])
            clients.append(graph)
        else:
            graph = factory()
            clients.append(graph)
        yield graph, config
    finally:
        failed = False
        for client in reversed(clients):
            try:
                client.close()
                require(client._client.is_closed, "Graph client did not close")
            except Exception:  # noqa: BLE001 - cleanup must attempt every client.
                failed = True
        if failed:
            raise AssertionError("Graph cleanup failed") from None


def run_scenario(graph, config, env):
    """Keep response values out of errors so reports cannot expose reference payloads."""
    __tracebackhide__ = True
    try:
        # OIDC token passthrough (there is no password /auth/login). The old
        # login fhir_patient_id == patient_id check is dropped: Graph exposes
        # no patient read, and these lookups are patient-independent.
        graph.set_access_token(env["HC_GRAPH_ACCESS_TOKEN"].strip())
        graph.connect()
        request = MedicalConceptSearchRequest(phrase=config["search_term"], vocabulary=config["vocabulary"], limit=20)
        search = graph.search_medical_concepts(request)
        concepts = getattr(search, "concepts", None)
        require(isinstance(concepts, list) and concepts, "Medical-concept search returned no concepts")
        matches = [item for item in concepts if getattr(item, "id", None) == config["expected_concept_id"]]
        require(len(matches) == 1, "Search did not return exactly one configured concept ID")
        detail = graph.get_medical_concept(config["expected_concept_id"])
        require(getattr(detail, "concept", None) is not None, "Medical-concept detail is malformed")
        require(
            getattr(detail.concept, "id", None) == config["expected_concept_id"],
            "Detail ID does not match configured concept",
        )
        # Retained bounded reference-list assertions. All calls remain read-only.
        require(
            isinstance(graph.list_medical_concept_vocabularies(), list),
            "Vocabulary list must be a list",
        )
        require(
            isinstance(
                graph.list_medical_concepts(MedicalConceptListQuery(vocabulary=config["vocabulary"])),
                list,
            ),
            "Concept list must be a list",
        )
        require(
            isinstance(graph.list_policy_documents(limit=1), list),
            "Policy-document list must be a list",
        )
        require(
            isinstance(graph.search_policy_documents(q=config["search_term"], limit=1), list),
            "Policy search must be a list",
        )
        require(
            isinstance(graph.list_diagnostic_specialties(), list),
            "Diagnostic-specialty list must be a list",
        )
        require(isinstance(graph.list_diagnostic_tests(), list), "Diagnostic-test list must be a list")
    except Exception:  # noqa: BLE001 - errors must not leak payloads into JUnit.
        raise AssertionError("Graph reference lookup failed: configured concept validation") from None
