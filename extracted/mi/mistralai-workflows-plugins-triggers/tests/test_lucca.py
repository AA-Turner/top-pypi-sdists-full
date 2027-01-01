from functools import partial
from typing import Any

from _key_cases import ErrorCase, key_tests, same_key

from mistralai.workflows.plugins.triggers import MissingRoutingKey, TriggerEvent, lucca

_RESOURCES = {
    "legal-entity": "LegalEntity",
    "business-establishment": "BusinessEstablishment",
    "department": "Department",
    "employee": "Employee",
    "employee-personal-record": "EmployeePersonalRecord",
    "employment": "Employment",
    "job-position": "JobPosition",
    "job-qualification": "JobQualification",
    "occupation-category": "OccupationCategory",
    "employee-attribute": "EmployeeAttribute",
}
_TOPICS = [
    (f"{resource}.{action}", getattr(lucca, f"{prefix}{action.capitalize()}"))
    for resource, prefix in _RESOURCES.items()
    for action in ("created", "updated", "deleted")
]


def _payload(body: Any) -> dict[str, Any]:
    return {"method": "POST", "headers": {"content-type": "application/json"}, "query_params": {}, "body": body}


def _lucca_body(topic: str, **fields: Any) -> dict[str, Any]:
    # Shape of a real delivery, as validated by the ingest service's Lucca contract.
    return {
        "id": "10002",
        "type": "event",
        "url": "https://example.ilucca.net/lucca-api/events/10002",
        "occurredAt": "2026-01-22T21:32:20.640558+00:00",
        "topic": topic,
        "apiVersion": "2024-11-01",
        "data": {"id": "42", "type": "employee", "url": "https://example.ilucca.net/api/employees/42"},
        "source": "https://example.ilucca.net/test.created",
        "businessEstablishment": None,
        "previousAttributes": None,
        "links": {"retry": {"href": "https://example.ilucca.net/lucca-api/webhook-deliveries"}},
        **fields,
    }


def _lucca(topic: str, **fields: Any) -> lucca.Event:
    return lucca.Event.model_validate(_payload(_lucca_body(topic, **fields)))


_RESOURCE_KEY = {"lucca_resource": "employee/42"}

TestKeys = key_tests(
    same_key(
        lucca.resource_key,
        _RESOURCE_KEY,
        *(_lucca(f"employee.{action}") for action in ("created", "updated", "deleted")),
        resource_type="Employee",
        resource_id="42",
    ),
    [
        ErrorCase(
            partial(lucca.resource_key, _lucca("employee.updated", data={"id": "42"})),
            MissingRoutingKey,
            "no body.data.type",
        ),
        ErrorCase(
            partial(lucca.resource_key, _lucca("employee.updated", data={"type": "employee"})),
            MissingRoutingKey,
            "no body.data.id",
        ),
        ErrorCase(
            partial(lucca.resource_key, TriggerEvent.model_validate(_payload({}))),
            TypeError,
            "does not accept TriggerEvent",
        ),
    ],
)
