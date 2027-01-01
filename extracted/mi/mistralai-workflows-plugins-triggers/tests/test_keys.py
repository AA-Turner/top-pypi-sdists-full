from functools import partial

import pytest
from _key_cases import ErrorCase, case_id, check_error

from mistralai.workflows.plugins.triggers import MissingRoutingKey, lucca


def _employee(**data: str) -> lucca.Event:
    body = {"topic": "employee.updated", "data": data}
    return lucca.Event.model_validate({"method": "POST", "headers": {}, "query_params": {}, "body": body})


_EMPLOYEE = _employee(type="employee", id="42")
_KEY = lucca.resource_key

_ERRORS = [
    ErrorCase(
        partial(_KEY, _EMPLOYEE, resource_type="employee"),
        TypeError,
        "takes an event or resource_type, resource_id, not both",
    ),
    ErrorCase(
        partial(_KEY, resource_type="employee"), TypeError, "needs an event or all of resource_type, resource_id"
    ),
    ErrorCase(partial(_KEY), TypeError, "needs an event or all of resource_type, resource_id"),
    ErrorCase(partial(_KEY, resource_type="", resource_id="42"), ValueError, "invalid resource_type: ''"),
    ErrorCase(partial(_KEY, resource_type=" ", resource_id="42"), ValueError, "invalid resource_type: ' '"),
    # Padding would build a key that never matches the one built from events.
    ErrorCase(partial(_KEY, resource_type="employee", resource_id=" 42"), ValueError, "invalid resource_id: ' 42'"),
    ErrorCase(partial(_KEY, resource_type="employee", resource_id="42\n"), ValueError, r"invalid resource_id: '42\\n'"),
    ErrorCase(partial(_KEY, _employee(type="employee", id="")), MissingRoutingKey, "no body.data.id"),
    ErrorCase(partial(_KEY, _employee(type="employee", id="  ")), MissingRoutingKey, "no body.data.id"),
]


@pytest.mark.parametrize("case", _ERRORS, ids=case_id)
def test_error(case: ErrorCase) -> None:
    check_error(case)
