"""`integrations add-glue` / `add-athena`: assume role (default) and direct IAM (`iam`)."""

from typing import Any
from unittest import TestCase
from unittest.mock import patch

from click.testing import CliRunner
from parameterized import parameterized

from montecarlodata.integrations.commands import add_athena, add_glue
from montecarlodata.queries.onboarding import (
    ADD_CONNECTION_MUTATION,
    TEST_ATHENA_CRED_MUTATION,
    TEST_GLUE_CRED_MUTATION,
)
from montecarlodata.utils import GqlWrapper
from tests.test_common_user import _SAMPLE_CONFIG

_FAKE_ROLE = "arn:aws:iam::000000000000:role/fake-role"
_FAKE_EXTERNAL_ID = "fake-external-id"
_TEMP_KEY = "fake-temp-key"
_IAM_REFUSAL = (
    "Direct IAM needs a collection agent in your AWS account. "
    "Use an assumable role for this deployment."
)

_COMMANDS = {
    "glue": (add_glue, "testGlueCredentials", TEST_GLUE_CRED_MUTATION),
    "athena": (add_athena, "testAthenaCredentials", TEST_ATHENA_CRED_MUTATION),
}


class AddGlueAthenaAuthTypeTest(TestCase):
    def setUp(self) -> None:
        # (query, variables) for each request sent to the API, variables as sent (camelCase).
        self.requests: list[tuple[str, dict[str, Any]]] = []
        self.test_errors: list[dict] | None = None

        patchers = [
            patch.object(
                GqlWrapper,
                "_make_request",
                lambda wrapper, **kwargs: self._fake_request(**kwargs),
            ),
            patch("montecarlodata.integrations.onboarding.base.UserService"),
        ]
        mocks = [patcher.start() for patcher in patchers]
        for patcher in patchers:
            self.addCleanup(patcher.stop)
        # add-athena attaches the connection to an existing warehouse selected by --name.
        mocks[1].return_value.warehouses = [{"name": "fake-name", "uuid": "fake-warehouse"}]

    def _fake_request(self, *, query: str, variables: dict | None, service: str) -> dict:
        self.requests.append((query, dict(variables or {})))
        if query == ADD_CONNECTION_MUTATION:
            return {"data": {"addConnection": {"connection": {"uuid": "fake-connection"}}}}
        operation = (
            "testGlueCredentials" if "testGlueCredentials" in query else "testAthenaCredentials"
        )
        if self.test_errors:
            return {"data": {operation: None}, "errors": self.test_errors}
        return {"data": {operation: {"key": _TEMP_KEY, "success": True}}}

    def _invoke(self, connection_type: str, *args: str):
        command = _COMMANDS[connection_type][0]
        return CliRunner().invoke(
            command,
            ["--name", "fake-name", "--auto-yes", *args],
            obj={"config": _SAMPLE_CONFIG},
        )

    def _test_variables(self, connection_type: str) -> dict[str, Any]:
        _, _, mutation = _COMMANDS[connection_type]
        tests = [variables for query, variables in self.requests if query == mutation]
        self.assertEqual(len(tests), 1, self.requests)
        return tests[0]

    @parameterized.expand(["glue", "athena"])
    def test_role_without_auth_type_sends_the_same_variables_as_before(self, connection_type):
        result = self._invoke(
            connection_type, "--role", _FAKE_ROLE, "--external-id", _FAKE_EXTERNAL_ID
        )

        self.assertEqual(result.exit_code, 0, result.output)
        variables = self._test_variables(connection_type)
        self.assertNotIn("authType", variables)
        self.assertEqual(variables["assumableRole"], _FAKE_ROLE)
        self.assertEqual(variables["externalId"], _FAKE_EXTERNAL_ID)

    @parameterized.expand(["glue", "athena"])
    def test_iam_assume_role_sends_auth_type_and_role(self, connection_type):
        result = self._invoke(
            connection_type, "--auth-type", "iam-assume-role", "--role", _FAKE_ROLE
        )

        self.assertEqual(result.exit_code, 0, result.output)
        variables = self._test_variables(connection_type)
        self.assertEqual(variables["authType"], "iam_assume_role")
        self.assertEqual(variables["assumableRole"], _FAKE_ROLE)

    @parameterized.expand(["glue", "athena"])
    def test_iam_sends_auth_type_without_role_or_external_id(self, connection_type):
        result = self._invoke(connection_type, "--auth-type", "iam", "--region", "us-east-1")

        self.assertEqual(result.exit_code, 0, result.output)
        variables = self._test_variables(connection_type)
        self.assertEqual(variables["authType"], "iam")
        self.assertEqual(variables["awsRegion"], "us-east-1")
        self.assertNotIn("assumableRole", variables)
        self.assertNotIn("externalId", variables)
        add_requests = [v for q, v in self.requests if q == ADD_CONNECTION_MUTATION]
        self.assertEqual(len(add_requests), 1)
        self.assertEqual(add_requests[0]["key"], _TEMP_KEY)

    def test_athena_iam_keeps_catalog_and_workgroup(self):
        result = self._invoke(
            "athena",
            "--auth-type",
            "iam",
            "--catalog",
            "fake_catalog",
            "--workgroup",
            "fake_workgroup",
        )

        self.assertEqual(result.exit_code, 0, result.output)
        variables = self._test_variables("athena")
        self.assertEqual(variables["catalog"], "fake_catalog")
        self.assertEqual(variables["workgroup"], "fake_workgroup")

    @parameterized.expand(
        [
            ("glue", "--role", _FAKE_ROLE),
            ("glue", "--external-id", _FAKE_EXTERNAL_ID),
            ("athena", "--role", _FAKE_ROLE),
            ("athena", "--external-id", _FAKE_EXTERNAL_ID),
        ]
    )
    def test_iam_rejects_role_options(self, connection_type, flag, value):
        result = self._invoke(connection_type, "--auth-type", "iam", flag, value)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(f"{flag} cannot be used with --auth-type iam", result.output)
        self.assertEqual(self.requests, [])

    @parameterized.expand(
        [
            ("glue", None),
            ("athena", None),
            ("glue", "iam-assume-role"),
            ("athena", "IAM-ASSUME-ROLE"),
        ]
    )
    def test_assume_role_requires_role(self, connection_type, auth_type):
        args = ["--auth-type", auth_type] if auth_type else []
        result = self._invoke(connection_type, *args)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn("--role is required unless --auth-type is iam", result.output)
        self.assertEqual(self.requests, [])

    @parameterized.expand(["glue", "athena"])
    def test_iam_surfaces_the_api_refusal(self, connection_type):
        self.test_errors = [
            {"message": _IAM_REFUSAL, "extensions": {"code": "AWS_IAM_REQUIRES_AGENT"}}
        ]

        result = self._invoke(connection_type, "--auth-type", "iam")

        self.assertNotEqual(result.exit_code, 0, result.output)
        self.assertIn(_IAM_REFUSAL, result.output)
        self.assertFalse(any(q == ADD_CONNECTION_MUTATION for q, _ in self.requests))

    @parameterized.expand(["glue", "athena"])
    def test_mutation_declares_auth_type(self, connection_type):
        _, operation, mutation = _COMMANDS[connection_type]
        self.assertIn("$authType:String", mutation)
        self.assertIn("authType:$authType", mutation)
        self.assertIn(operation, mutation)
