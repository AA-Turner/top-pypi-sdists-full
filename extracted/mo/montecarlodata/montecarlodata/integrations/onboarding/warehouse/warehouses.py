from typing import Any

from pycarlo.common.errors import GqlError
from pycarlo.core import Client

from montecarlodata.collector.validation import CollectorValidationService
from montecarlodata.common.common import read_as_base64
from montecarlodata.config import Config
from montecarlodata.errors import complain_and_abort, manage_errors
from montecarlodata.integrations.onboarding.base import BaseOnboardingService
from montecarlodata.integrations.onboarding.fields import (
    BQ_CONNECTION_TYPE,
    BQ_WAREHOUSE_TYPE,
    EXPECTED_ADD_REDSHIFT_CONSUMER_RESPONSE_FIELD,
    EXPECTED_BQ_GQL_RESPONSE_FIELD,
    EXPECTED_GENERIC_DB_GQL_RESPONSE_FIELD,
    EXPECTED_SNOWFLAKE_GQL_RESPONSE_FIELD,
    REDSHIFT_CONNECTION_TYPE,
    REDSHIFT_WAREHOUSE_TYPE,
    SNOWFLAKE_CONNECTION_TYPE,
    SNOWFLAKE_WAREHOUSE_TYPE,
)
from montecarlodata.queries.onboarding import (
    ADD_REDSHIFT_CONSUMER_MUTATION,
    TEST_BQ_CRED_MUTATION,
    TEST_DATABASE_CRED_MUTATION,
    TEST_SNOWFLAKE_CRED_MUTATION,
)

REDSHIFT_IAM_AUTH_TYPES = ("iam", "iam_assume_role")
REDSHIFT_IAM_REQUIRES_AGENT_CODE = "REDSHIFT_IAM_REQUIRES_AGENT"
REDSHIFT_IAM_REQUIRES_AGENT_HINT = (
    "In this CLI: use --auth-type iam-assume-role or, with a generic agent, "
    "`montecarlo integrations add-self-hosted-credentials --connection-type redshift`."
)


class WarehouseOnboardingService(BaseOnboardingService):
    def __init__(
        self, config: Config, command_name: str, mc_client: Client | None = None, **kwargs
    ):
        super().__init__(config, command_name=command_name, **kwargs)
        self._config = config
        self._mc_client = mc_client

    @manage_errors
    def onboard_redshift(self, auth_type: str | None = None, **kwargs) -> None:
        """
        Onboard a redshift connection by validating and adding a connection.

        `auth_type` "iam" or "iam_assume_role" validates through testRedshiftCredentialsV2, the
        only mutation that accepts IAM fields. Password connections (no `auth_type`) keep using
        testDatabaseCredentials, so their requests are unchanged.
        """
        # Translate --ssl-ca/--ssl-disabled into the ssl_options payload (CA-only SSL).
        # The certs are baked into the temp credentials key during validation, so only
        # the validation mutation (testDatabaseCredentials) needs to receive them.
        ssl_options = self.load_ssl_options(options=kwargs)
        if ssl_options:
            kwargs["ssl_options"] = ssl_options

        if auth_type in REDSHIFT_IAM_AUTH_TYPES:
            self._onboard_redshift_iam(auth_type=auth_type, **kwargs)
            return

        kwargs["connectionType"] = REDSHIFT_CONNECTION_TYPE
        kwargs["warehouseType"] = REDSHIFT_WAREHOUSE_TYPE
        self.onboard(
            validation_query=TEST_DATABASE_CRED_MUTATION,
            validation_response=EXPECTED_GENERIC_DB_GQL_RESPONSE_FIELD,
            connection_type=REDSHIFT_CONNECTION_TYPE,
            **kwargs,
        )

    def _onboard_redshift_iam(
        self,
        auth_type: str,
        dbName: str | None = None,
        host: str | None = None,
        port: int | None = None,
        user: str | None = None,
        ssl_options: dict | None = None,
        assumable_role: str | None = None,
        external_id: str | None = None,
        aws_region: str | None = None,
        cluster_identifier: str | None = None,
        workgroup_name: str | None = None,
        dc_id: str | None = None,
        agent_id: str | None = None,
        skip_validation: bool = False,
        validate_only: bool = False,
        auto_yes: bool = False,
        warehouseName: str | None = None,
        connection_name: str | None = None,
        **_: Any,  # SSL file paths, already folded into ssl_options.
    ) -> None:
        """
        Runs every supported Redshift validation through testRedshiftCredentialsV2, saves the
        credentials, then adds the connection with the returned key, as the UI does.
        """
        assert self._mc_client is not None, "IAM authentication requires a pycarlo client."
        connection_details = {
            "host": host,
            "port": port,
            "db_name": dbName,
            "user": user,
            "auth_type": auth_type,
            "assumable_role": assumable_role,
            "external_id": external_id,
            "aws_region": aws_region,
            "cluster_identifier": cluster_identifier,
            "workgroup_name": workgroup_name,
            "ssl_options": ssl_options,
        }
        validation_service = CollectorValidationService(
            config=self._config,
            mc_client=self._mc_client,
            command_name=self._command_name,
            user_service=self._user_service,
            request_wrapper=self._request_wrapper,
        )
        try:
            key = validation_service.test_new_credentials(
                connection_type=REDSHIFT_CONNECTION_TYPE,
                dc_id=dc_id,  # type: ignore[arg-type]
                # Only controls the "continue?" prompt before the credentials are saved.
                generate_key=not auto_yes,
                skip_validation=skip_validation,
                validate_only=validate_only,
                # Every argument here is also sent as a GraphQL variable, so leave out unset ones.
                **{
                    k: v
                    for k, v in {**connection_details, "agent_id": agent_id}.items()
                    if v is not None
                },
            )
        except GqlError as error:
            message = str(error)
            if _gql_error_code(error) == REDSHIFT_IAM_REQUIRES_AGENT_CODE:
                message = f"{message} {REDSHIFT_IAM_REQUIRES_AGENT_HINT}"
            complain_and_abort(message)
            return
        if not key:
            return

        self.add_connection(
            key=key,
            connection_type=REDSHIFT_CONNECTION_TYPE,
            connectionType=REDSHIFT_CONNECTION_TYPE,
            warehouseType=REDSHIFT_WAREHOUSE_TYPE,
            warehouseName=warehouseName,
            connection_name=connection_name,
            dc_id=dc_id,
            agent_id=agent_id,
        )

    @manage_errors
    def onboard_redshift_consumer(self, **kwargs) -> None:
        """
        Onboard a redshift consumer connection by validating and adding a connection.
        """
        kwargs["connectionType"] = REDSHIFT_CONNECTION_TYPE
        self.onboard(
            validation_query=TEST_DATABASE_CRED_MUTATION,
            validation_response=EXPECTED_GENERIC_DB_GQL_RESPONSE_FIELD,
            connection_type=REDSHIFT_CONNECTION_TYPE,
            connection_query=ADD_REDSHIFT_CONSUMER_MUTATION,
            connection_response=EXPECTED_ADD_REDSHIFT_CONSUMER_RESPONSE_FIELD,
            is_consumer_connection=True,
            **kwargs,
        )

    @manage_errors
    def onboard_snowflake(self, **kwargs) -> None:
        """
        Onboard a snowflake connection by validating and adding a connection.
        """
        kwargs["warehouseType"] = SNOWFLAKE_WAREHOUSE_TYPE
        if kwargs.get("private_key"):
            kwargs["private_key"] = read_as_base64(kwargs.pop("private_key")).decode("utf-8")
        self.onboard(
            validation_query=TEST_SNOWFLAKE_CRED_MUTATION,
            validation_response=EXPECTED_SNOWFLAKE_GQL_RESPONSE_FIELD,
            connection_type=SNOWFLAKE_CONNECTION_TYPE,
            **kwargs,
        )

    @manage_errors
    def onboard_bq(self, **kwargs) -> None:
        """
        Onboard a BigQuery connection by validating and adding a connection.

        Reads and encodes service file as base64.
        """
        kwargs["warehouseType"] = BQ_WAREHOUSE_TYPE
        kwargs["serviceJson"] = read_as_base64(kwargs.pop("ServiceFile")).decode("utf-8")
        self.onboard(
            validation_query=TEST_BQ_CRED_MUTATION,
            validation_response=EXPECTED_BQ_GQL_RESPONSE_FIELD,
            connection_type=BQ_CONNECTION_TYPE,
            **kwargs,
        )


def _gql_error_code(error: GqlError) -> str | None:
    """The `code` of the first GraphQL error in `error`, at the top level or in extensions."""
    body = error.body
    first = body[0] if isinstance(body, list) and body else body
    if not isinstance(first, dict):
        return None
    extensions = first.get("extensions")
    if isinstance(extensions, dict) and extensions.get("code"):
        return extensions["code"]
    return first.get("code")
