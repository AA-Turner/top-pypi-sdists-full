"""`integrations add-redshift`: the password flow is unchanged, and the IAM flows use the V2 API."""

import re
from pathlib import Path
from typing import Any
from unittest import TestCase
from unittest.mock import Mock, patch

from box import Box
from click.testing import CliRunner
from parameterized import parameterized
from pycarlo.common.errors import GqlError

from montecarlodata.common.data import MonolithResponse
from montecarlodata.integrations import commands as commands_module
from montecarlodata.integrations.commands import add_redshift
from montecarlodata.queries.onboarding import (
    ADD_CONNECTION_MUTATION,
    TEST_DATABASE_CRED_MUTATION,
    TEST_REDSHIFT_CRED_V2_MUTATION,
)
from montecarlodata.utils import GqlWrapper
from tests.test_common_user import _SAMPLE_CONFIG

_HOST = "example-cluster.abc123.us-east-1.redshift.amazonaws.com"
_FAKE_PASSWORD = "not-a-real-password"
_FAKE_ROLE = "arn:aws:iam::000000000000:role/fake-role"
_FAKE_EXTERNAL_ID = "fake-external-id"
_COLLECTOR_ID = "11111111-1111-1111-1111-111111111111"
_RESOLVED_DC_ID = "22222222-2222-2222-2222-222222222222"
_TEMP_KEY = "fake-temp-key"
_VALIDATIONS = ["validate_connection", "validate_cluster_permissions"]


class AddRedshiftTest(TestCase):
    def setUp(self) -> None:
        # (query, operation, variables) for each request the GqlWrapper sends.
        self.gql_requests: list[tuple[str, str, dict[str, Any]]] = []
        # (query, operation, variables) for each request the pycarlo client sends.
        self.client_requests: list[tuple[Any, str, dict[str, Any]]] = []
        self.client_error: GqlError | None = None
        self.save_succeeds = True

        patchers = [
            patch.object(
                GqlWrapper,
                "make_request_v2",
                lambda wrapper, **kwargs: self._fake_gql_request(wrapper, **kwargs),
            ),
            patch("montecarlodata.integrations.onboarding.base.UserService"),
            patch(
                "montecarlodata.integrations.commands.create_mc_client",
                return_value=Mock(side_effect=self._fake_client_request),
            ),
            patch(
                "montecarlodata.collector.validation.CollectorValidationService"
                "._get_supported_validations",
                return_value=_VALIDATIONS,
            ),
        ]
        mocks = [patcher.start() for patcher in patchers]
        for patcher in patchers:
            self.addCleanup(patcher.stop)
        user_service_class = mocks[1]
        user_service_class.return_value.get_collector.return_value = Mock(uuid=_RESOLVED_DC_ID)

    def _fake_gql_request(
        self,
        gql_wrapper: GqlWrapper,
        *,
        query: str,
        operation: str,
        service: str,
        variables: dict | None = None,
    ) -> MonolithResponse:
        camel_variables = gql_wrapper.convert_snakes_to_camels(variables or {})
        self.gql_requests.append((query, operation, camel_variables))
        if operation == "testDatabaseCredentials":
            return MonolithResponse(data=Box({"key": _TEMP_KEY}))
        if operation == "testRedshiftCredentialsV2":
            return MonolithResponse(
                data=Box({"key": _TEMP_KEY, "validationResult": {"success": self.save_succeeds}})
            )
        return MonolithResponse(data=Box({"connection": {"uuid": "fake-connection"}}))

    def _fake_client_request(
        self, query: Any, operation_name: str, variables: dict, **kwargs: Any
    ) -> Box:
        self.client_requests.append((query, operation_name, variables))
        if self.client_error:
            raise self.client_error
        return Box(
            {
                "test_redshift_credentials_v2": {
                    "key": None,
                    "validation_result": {"success": True, "errors": [], "warnings": []},
                }
            }
        )

    def _invoke(self, *args: str) -> Any:
        return CliRunner().invoke(
            add_redshift,
            ["--host", _HOST, "--database", "dev", "--name", "wh", *args],
            obj={"config": _SAMPLE_CONFIG},
        )

    # Password: the requests match what the CLI sent before IAM support.

    def test_password_sends_the_same_requests_as_before(self) -> None:
        result = self._invoke("--user", "u", "--password", _FAKE_PASSWORD, "--auto-yes")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(
            self.gql_requests,
            [
                (
                    TEST_DATABASE_CRED_MUTATION,
                    "testDatabaseCredentials",
                    {
                        "dbName": "dev",
                        "host": _HOST,
                        "user": "u",
                        "password": _FAKE_PASSWORD,
                        "port": 5439,
                        "sslCa": None,
                        "sslDisabled": None,
                        "agentId": None,
                        "connectionType": "redshift",
                    },
                ),
                (
                    ADD_CONNECTION_MUTATION,
                    "addConnection",
                    {
                        "key": _TEMP_KEY,
                        "connectionType": "redshift",
                        "createWarehouseType": "redshift",
                        "name": "wh",
                    },
                ),
            ],
        )
        self.assertEqual(self.client_requests, [])

    def test_explicit_password_auth_type_sends_the_same_request_as_before(self) -> None:
        result = self._invoke(
            "--auth-type",
            "password",
            "--user",
            "u",
            "--password",
            _FAKE_PASSWORD,
            "--port",
            "5440",
            "--ssl-disabled",
            "true",
            "--collector-id",
            _COLLECTOR_ID,
            "--test-network-only",
            "--validate-only",
        )

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(
            self.gql_requests,
            [
                (
                    TEST_DATABASE_CRED_MUTATION,
                    "testDatabaseCredentials",
                    {
                        "dbName": "dev",
                        "host": _HOST,
                        "user": "u",
                        "password": _FAKE_PASSWORD,
                        "port": 5440,
                        "sslDisabled": True,
                        "sslCa": None,
                        "agentId": None,
                        "sslOptions": {"disabled": True},
                        "connectionType": "redshift",
                        "connectionOptions": {
                            "dcId": _COLLECTOR_ID,
                            "skipPermissionTests": True,
                        },
                    },
                )
            ],
        )

    def test_password_prompt_is_kept(self) -> None:
        result = CliRunner().invoke(
            add_redshift,
            ["--host", _HOST, "--database", "dev", "--user", "u", "--password", "-1"],
            obj={"config": _SAMPLE_CONFIG},
            input=f"{_FAKE_PASSWORD}\ny\n",
        )

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.gql_requests[0][2]["password"], _FAKE_PASSWORD)

    # IAM: validated and saved through testRedshiftCredentialsV2, then added as before.

    @parameterized.expand(
        [
            (
                "iam_without_user",
                ["--auth-type", "iam"],
                {"authType": "iam"},
            ),
            (
                "iam_with_user_and_cluster",
                [
                    "--auth-type",
                    "iam",
                    "--user",
                    "u",
                    "--aws-region",
                    "us-east-1",
                    "--cluster-identifier",
                    "example-cluster",
                ],
                {
                    "authType": "iam",
                    "user": "u",
                    "awsRegion": "us-east-1",
                    "clusterIdentifier": "example-cluster",
                },
            ),
            (
                "assume_role_with_external_id_and_workgroup",
                [
                    "--auth-type",
                    "iam-assume-role",
                    "--assumable-role",
                    _FAKE_ROLE,
                    "--external-id",
                    _FAKE_EXTERNAL_ID,
                    "--workgroup-name",
                    "example-workgroup",
                ],
                {
                    "authType": "iam_assume_role",
                    "assumableRole": _FAKE_ROLE,
                    "externalId": _FAKE_EXTERNAL_ID,
                    "workgroupName": "example-workgroup",
                },
            ),
            (
                "assume_role_without_external_id",
                ["--auth-type", "iam-assume-role", "--assumable-role", _FAKE_ROLE],
                {"authType": "iam_assume_role", "assumableRole": _FAKE_ROLE},
            ),
        ]
    )
    def test_iam_variant(self, _: str, args: list[str], expected_auth: dict[str, Any]) -> None:
        result = self._invoke(*args, "--auto-yes")

        self.assertEqual(result.exit_code, 0, result.output)
        expected_details = {"host": _HOST, "port": 5439, "dbName": "dev", **expected_auth}
        # Every supported validation runs first, through the pycarlo client.
        self.assertEqual(
            self.client_requests,
            [
                (
                    TEST_REDSHIFT_CRED_V2_MUTATION,
                    "testRedshiftCredentialsV2",
                    {**expected_details, "dcId": _RESOLVED_DC_ID, "validationName": name},
                )
                for name in _VALIDATIONS
            ],
        )
        # Then the credentials are saved, and the connection added with the key.
        self.assertEqual(
            self.gql_requests,
            [
                (
                    TEST_REDSHIFT_CRED_V2_MUTATION,
                    "testRedshiftCredentialsV2",
                    {
                        **expected_details,
                        "dcId": _RESOLVED_DC_ID,
                        "validationName": "save_credentials",
                    },
                ),
                (
                    ADD_CONNECTION_MUTATION,
                    "addConnection",
                    {
                        "key": _TEMP_KEY,
                        "connectionType": "redshift",
                        "createWarehouseType": "redshift",
                        "name": "wh",
                    },
                ),
            ],
        )

    def test_iam_passes_collector_ssl_and_connection_name(self) -> None:
        result = self._invoke(
            "--auth-type",
            "iam",
            "--collector-id",
            _COLLECTOR_ID,
            "--ssl-disabled",
            "true",
            "--connection-name",
            "conn",
            "--auto-yes",
        )

        self.assertEqual(result.exit_code, 0, result.output)
        save_variables = self.gql_requests[0][2]
        self.assertEqual(save_variables["sslOptions"], {"disabled": True})
        self.assertEqual(save_variables["dcId"], _RESOLVED_DC_ID)
        self.assertEqual(
            self.gql_requests[1][2],
            {
                "key": _TEMP_KEY,
                "connectionType": "redshift",
                "createWarehouseType": "redshift",
                "name": "wh",
                "connectionName": "conn",
                "dcId": _COLLECTOR_ID,
            },
        )

    def test_iam_validate_only_does_not_save_or_add(self) -> None:
        result = self._invoke("--auth-type", "iam", "--validate-only")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(len(self.client_requests), len(_VALIDATIONS))
        self.assertEqual(self.gql_requests, [])

    def test_iam_skip_validation_saves_and_adds_without_testing(self) -> None:
        result = self._invoke("--auth-type", "iam", "--skip-validation", "--auto-yes")

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(self.client_requests, [])
        self.assertEqual(
            [operation for _, operation, _ in self.gql_requests],
            ["testRedshiftCredentialsV2", "addConnection"],
        )

    def test_iam_save_failure_exits_non_zero_without_adding(self) -> None:
        self.save_succeeds = False

        result = self._invoke("--auth-type", "iam", "--auto-yes")

        self.assertNotEqual(result.exit_code, 0, result.output)
        self.assertIn("creating credential key failed.", result.output)
        self.assertEqual(
            [operation for _, operation, _ in self.gql_requests], ["testRedshiftCredentialsV2"]
        )

    def test_iam_without_agent_explains_the_alternatives(self) -> None:
        server_message = "IAM authentication requires an AWS agent deployment."
        self.client_error = GqlError(
            body=[{"message": server_message, "code": "REDSHIFT_IAM_REQUIRES_AGENT"}],
            message=server_message,
            summary=server_message,
        )

        result = self._invoke("--auth-type", "iam", "--auto-yes")

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn(server_message, result.output)
        self.assertIn("--auth-type iam-assume-role", result.output)
        self.assertIn("add-self-hosted-credentials --connection-type redshift", result.output)
        self.assertEqual(self.gql_requests, [])

    def test_iam_other_server_errors_are_shown(self) -> None:
        server_message = "assumableRole must be an IAM role ARN."
        self.client_error = GqlError(
            body=[{"message": server_message, "code": "VALIDATION_ERROR"}],
            message=server_message,
            summary=server_message,
        )

        result = self._invoke("--auth-type", "iam-assume-role", "--assumable-role", "not-an-arn")

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn(server_message, result.output)
        self.assertNotIn("add-self-hosted-credentials", result.output)

    # Invalid combinations fail before any request.

    @parameterized.expand(
        [
            (
                "password_without_password",
                ["--user", "u"],
                "--password is required with --auth-type password.",
            ),
            (
                "password_without_user",
                ["--password", _FAKE_PASSWORD],
                "--user is required with --auth-type password.",
            ),
            (
                "password_with_iam_field",
                ["--user", "u", "--password", _FAKE_PASSWORD, "--aws-region", "us-east-1"],
                "--aws-region can only be used with --auth-type iam or iam-assume-role.",
            ),
            (
                "password_with_role",
                ["--user", "u", "--password", _FAKE_PASSWORD, "--assumable-role", _FAKE_ROLE],
                "--assumable-role can only be used with --auth-type iam-assume-role.",
            ),
            (
                "iam_with_password",
                ["--auth-type", "iam", "--password", _FAKE_PASSWORD],
                "--password cannot be used with --auth-type iam",
            ),
            (
                "assume_role_with_password",
                [
                    "--auth-type",
                    "iam-assume-role",
                    "--assumable-role",
                    _FAKE_ROLE,
                    "--password",
                    _FAKE_PASSWORD,
                ],
                "--password cannot be used with --auth-type iam-assume-role",
            ),
            (
                "iam_with_role",
                ["--auth-type", "iam", "--assumable-role", _FAKE_ROLE],
                "--assumable-role can only be used with --auth-type iam-assume-role.",
            ),
            (
                "iam_with_external_id",
                ["--auth-type", "iam", "--external-id", _FAKE_EXTERNAL_ID],
                "--external-id can only be used with --auth-type iam-assume-role.",
            ),
            (
                "assume_role_without_role",
                ["--auth-type", "iam-assume-role"],
                "--assumable-role is required with --auth-type iam-assume-role.",
            ),
            (
                "cluster_and_workgroup",
                [
                    "--auth-type",
                    "iam",
                    "--cluster-identifier",
                    "example-cluster",
                    "--workgroup-name",
                    "example-workgroup",
                ],
                "Use either --cluster-identifier (provisioned) or --workgroup-name (serverless)",
            ),
            (
                "iam_with_network_only_test",
                ["--auth-type", "iam", "--test-network-only"],
                "--test-network-only is not supported with --auth-type iam",
            ),
        ]
    )
    def test_invalid_combination(self, _: str, args: list[str], message: str) -> None:
        result = self._invoke(*args)

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(message, result.output)
        self.assertEqual(self.gql_requests, [])
        self.assertEqual(self.client_requests, [])

    def test_unknown_auth_type_is_rejected(self) -> None:
        result = self._invoke("--auth-type", "kerberos")

        self.assertEqual(result.exit_code, 2, result.output)
        self.assertIn(
            "'kerberos' is not one of 'password', 'iam', 'iam-assume-role'", result.output
        )


def test_aws_iam_auth_constants_are_defined_once() -> None:
    """Glue/Athena and Redshift share these; a merge can silently keep two identical copies."""
    source = Path(commands_module.__file__).read_text()
    for name in ("_AWS_IAM_AUTH", "_AWS_IAM_ASSUME_ROLE_AUTH"):
        assert len(re.findall(rf"^{name} = ", source, flags=re.MULTILINE)) == 1, name
