"""Which warehouse failures pass: classified where the client's cause is known."""

import io
import json
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.error import HTTPError, URLError

import google.auth.exceptions
import ibis
import pytest
import requests
import requests.exceptions
import urllib3.exceptions
from google.api_core import exceptions as api
from google.auth.exceptions import RefreshError
from google.cloud.bigquery.job.base import _error_result_to_exception

from segmentstream import (
    RelationAddress,
    WarehouseMaterializationError,
    WarehouseResource,
    _deadline,
    _deployment_credentials,
)
from segmentstream._deployment_credentials import (
    GOOGLE_TOKEN,
    DeploymentGoogleCredentials,
    _TokenCache,
)
from segmentstream._google_credentials import RuntimeGoogleCredentials
from segmentstream._managed_credentials import ManagedExecutionCredentialsProvider
from segmentstream.warehouse import _resource
from segmentstream.warehouse._errors import (
    TransientWarehouseError,
    is_transient,
    materialization_error,
)

DML_OUTSTANDING = (
    "Resources exceeded during query execution: Too many DML statements outstanding against "
    "table ss-test-workspace:bronze.orders, limit is 20."
)
DML_RATE = (
    "Exceeded rate limits: too many table dml insert operations for this table. For more "
    "information, see https://cloud.google.com/bigquery/docs/troubleshoot-quotas"
)


def failed_job(reason: str, message: str) -> api.GoogleAPICallError:
    """The exception ``job.result()`` raises for a job that failed with this error result."""
    return _error_result_to_exception({"reason": reason, "message": message})


def response(kind: type[api.GoogleAPICallError], reason: str, message: str):
    """The exception a refused API request raises, with BigQuery's error entries."""
    return kind(message, errors=[{"reason": reason, "message": message, "domain": "global"}])


def refused(status: int, reason: str, message: str) -> api.GoogleAPICallError:
    """What the BigQuery client raises for an error response: built by ``google.api_core`` from
    the HTTP response BigQuery sends, its body as the quota troubleshooting page shows it."""
    request = requests.Request(
        "POST",
        "https://bigquery.googleapis.com/bigquery/v2/projects/ss-test-workspace/jobs"
        "?prettyPrint=false",
    ).prepare()
    reply = requests.Response()
    reply.status_code = status
    reply.request = request
    reply._content = json.dumps(
        {
            "error": {
                "code": status,
                "message": message,
                "errors": [{"message": message, "domain": "global", "reason": reason}],
                "status": "PERMISSION_DENIED",
            }
        }
    ).encode()
    return api.from_http_response(reply)


#: https://cloud.google.com/bigquery/docs/troubleshoot-queries#error_403_quota_exceeded
DML_PENDING_AND_RUNNING = (
    "Quota exceeded: Your table exceeded quota for total number of DML jobs writing to a table, "
    "pending + running."
)


TRANSIENT = {
    "DML outstanding against the table (job)": failed_job("resourcesExceeded", DML_OUTSTANDING),
    "DML outstanding against the table (insert)": response(
        api.BadRequest, "resourcesExceeded", DML_OUTSTANDING
    ),
    "DML insert rate of the table (job)": failed_job("rateLimitExceeded", DML_RATE),
    "rate limit (403 response)": response(api.Forbidden, "rateLimitExceeded", DML_RATE),
    "job rate limit": failed_job("jobRateLimitExceeded", "Exceeded rate limits: job"),
    "jobs queued per project": response(
        api.Forbidden,
        "quotaExceeded",
        "Quota exceeded: Your project and region exceeded quota for max number of jobs that "
        "can be queued per project.",
    ),
    "concurrent requests": response(
        api.Forbidden,
        "quotaExceeded",
        "Quota exceeded: Your user exceeded quota for concurrent project.lists requests.",
    ),
    "DML jobs pending and running against the table (job)": failed_job(
        "quotaExceeded", DML_PENDING_AND_RUNNING
    ),
    "DML jobs pending and running against the table (403 response)": refused(
        403, "quotaExceeded", DML_PENDING_AND_RUNNING
    ),
    "jobs in the pending state (403 response)": refused(
        403,
        "quotaExceeded",
        "Quota exceeded: concurrent number of jobs that can be in the pending state",
    ),
    # The troubleshooting page elides the rest of each message; the API's quota errors go on
    # to name the metric's limit, service and consumer.
    "API read requests (403 response)": refused(
        403,
        "apiLimitExceeded",
        "API limit exceeded: Quota exceeded for quota metric 'Read requests' and limit 'Read "
        "requests per minute' of service 'bigquery.googleapis.com' for consumer "
        "'project_number:123456789012'.",
    ),
    "API requests of the project (403 response)": refused(
        403,
        "apiLimitExceeded",
        "Quota exceeded for the project, quota metric 'Concurrent metadata evaluations'.",
    ),
    "shuffle capacity": failed_job(
        "resourcesExceeded",
        "Resources exceeded during query execution: Your project or organization exceeded the "
        "maximum disk and memory limit available for shuffle operations.",
    ),
    "backend error": failed_job("backendError", "Error encountered during execution."),
    "job backend error": failed_job("jobBackendError", "The job failed due to an internal error."),
    "internal error": response(api.InternalServerError, "internalError", "Internal error."),
    "job internal error": failed_job("jobInternalError", "The job failed internally."),
    "500 without a reason": api.InternalServerError("Internal error."),
    "502": api.BadGateway("Bad gateway."),
    "503": api.ServiceUnavailable("Service unavailable."),
    "504": api.GatewayTimeout("Gateway timeout."),
    "429 without a reason": api.TooManyRequests("Too many requests."),
    "408": api.from_http_status(408, "Request timeout."),
    "connection reset": ConnectionResetError(104, "Connection reset by peer"),
    "requests connection error": requests.exceptions.ConnectionError("Connection aborted."),
    "requests read timeout": requests.exceptions.ReadTimeout("Read timed out."),
    "socket timeout": TimeoutError("timed out"),
    "urllib3 protocol error": urllib3.exceptions.ProtocolError("Connection aborted."),
    "token refresh transport": google.auth.exceptions.TransportError("token endpoint down"),
    "client retry deadline": api.RetryError(
        "Deadline of 600.0s exceeded", cause=api.ServiceUnavailable("Service unavailable.")
    ),
}

PERMANENT = {
    "query too large for memory": failed_job(
        "resourcesExceeded",
        "Resources exceeded during query execution: The query could not be executed in the "
        "allotted memory.",
    ),
    "daily quota": response(
        api.Forbidden,
        "quotaExceeded",
        "Quota exceeded: Your table exceeded quota for Number of partition modifications to a "
        "column partitioned table.",
    ),
    "daily quota named as such": response(
        api.Forbidden,
        "quotaExceeded",
        "Quota exceeded: Your project exceeded quota for concurrent table updates per day.",
    ),
    "imports per table": response(
        api.Forbidden,
        "quotaExceeded",
        "Quota exceeded: Your table exceeded quota for imports or query appends per table.",
    ),
    "partition modifications (403 response)": refused(
        403,
        "quotaExceeded",
        "Quota exceeded: Your table exceeded quota for Number of partition modifications to a "
        "column partitioned table",
    ),
    "custom daily query quota (403 response)": refused(
        403,
        "quotaExceeded",
        "Custom quota exceeded: Your usage exceeded the custom quota for QueryUsagePerDay, which "
        "is set by your administrator.",
    ),
    "replicas added within days (403 response)": refused(
        403,
        "apiLimitExceeded",
        "API limit exceeded: Cannot add more than 4 replicas for a region within 1 day(s)",
    ),
    "invalid query": failed_job("invalidQuery", "Syntax error: Unexpected keyword FROM at [1:8]"),
    "invalid argument": response(api.BadRequest, "invalid", "Invalid table ID."),
    "schema mismatch": failed_job("invalid", "Provided Schema does not match Table."),
    "access denied": response(api.Forbidden, "accessDenied", "Access Denied: Table orders."),
    "missing table": response(api.NotFound, "notFound", "Not found: Table orders."),
    "existing table": failed_job("duplicate", "Already Exists: Table orders."),
    "job timeout": failed_job("timeout", "Job execution was cancelled: Job timed out."),
    "400 without a reason": api.BadRequest("Bad request."),
    "author error": ValueError("amount must be positive"),
    "type error": TypeError("unsupported operand"),
}


@pytest.mark.parametrize("error", TRANSIENT.values(), ids=TRANSIENT.keys())
def test_rate_capacity_internal_and_transport_failures_pass(error):
    assert is_transient(error)
    wrapped = materialization_error("Could not materialize gold.revenue.", error)
    assert isinstance(wrapped, TransientWarehouseError) and wrapped.transient
    assert isinstance(wrapped, WarehouseMaterializationError), "Dagster's consumers see no change"
    assert str(wrapped) == "Could not materialize gold.revenue."


@pytest.mark.parametrize("error", PERMANENT.values(), ids=PERMANENT.keys())
def test_schema_sql_permission_missing_and_author_failures_do_not(error):
    assert not is_transient(error)
    wrapped = materialization_error("Could not materialize gold.revenue.", error)
    assert type(wrapped) is WarehouseMaterializationError and not wrapped.transient


def test_a_refusal_is_built_as_the_client_builds_it():
    error = TRANSIENT["DML jobs pending and running against the table (403 response)"]
    assert type(error) is api.Forbidden and error.code == 403
    assert str(error) == (
        "403 POST https://bigquery.googleapis.com/bigquery/v2/projects/ss-test-workspace/jobs"
        f"?prettyPrint=false: {DML_PENDING_AND_RUNNING}"
    )
    assert error.errors[0]["reason"] == "quotaExceeded"
    job = TRANSIENT["DML jobs pending and running against the table (job)"]
    assert str(job) == f"403 {DML_PENDING_AND_RUNNING}"


def test_ids_in_the_request_url_are_no_reason():
    """A pending-sounding or day-sounding project in the URL decides nothing either way."""
    daily = "Quota exceeded: Your table exceeded quota for imports or query appends per table."
    error = refused(403, "quotaExceeded", daily)
    error.message = error.message.replace("ss-test-workspace", "pending-within-1-days")
    assert not is_transient(error)


def test_the_first_link_that_tells_decides():
    limited = failed_job("rateLimitExceeded", DML_RATE)
    try:
        try:
            raise limited
        except api.GoogleAPICallError as error:
            raise RuntimeError("the merge failed") from error
    except RuntimeError as outer:
        assert is_transient(outer), "a wrapper that says nothing is passed through"
    # A warehouse error already decided from its own cause; that decision stands.
    decided = WarehouseMaterializationError("Rows fall outside the declared replacement scopes.")
    decided.__cause__ = limited
    assert not is_transient(decided)
    transient = TransientWarehouseError("Could not load gold.revenue.")
    transient.__cause__ = ValueError("anything")
    assert is_transient(transient)
    assert not is_transient(RuntimeError("nothing tells"))


ADDRESS = RelationAddress(catalog="ss-test-workspace", namespace="gold", name="revenue")


class RefusingBackend:
    """A BigQuery backend whose writes and reads fail with the given error."""

    def __init__(self, error: BaseException) -> None:
        self.error = error
        self.client = SimpleNamespace()

    def create_database(self, name: str, **_: object) -> None:
        return None

    def create_table(self, name: str, **_: object):
        raise self.error

    def table(self, name: str, **_: object):
        raise self.error


def resource(monkeypatch, error: BaseException) -> WarehouseResource:
    monkeypatch.setattr(
        _resource, "_connect_bigquery", lambda configuration: RefusingBackend(error)
    )
    return WarehouseResource(
        engine="bigquery", catalog="ss-test-workspace", default_namespace="gold"
    )


def test_the_warehouse_resource_raises_a_transient_error_for_a_transient_cause(monkeypatch):
    expression = ibis.table({"v": "string"}, name="source")
    outstanding = failed_job("resourcesExceeded", DML_OUTSTANDING)
    with pytest.raises(TransientWarehouseError) as raised:
        resource(monkeypatch, outstanding).replace_table(address=ADDRESS, expression=expression)
    assert raised.value.__cause__ is outstanding, "the cause stays for the step's error"
    with pytest.raises(TransientWarehouseError):
        resource(monkeypatch, requests.exceptions.ConnectionError("reset")).table(name="revenue")
    missing = response(api.NotFound, "notFound", "Not found: Table revenue.")
    with pytest.raises(WarehouseMaterializationError) as raised:
        resource(monkeypatch, missing).table(name="revenue")
    assert not raised.value.transient


# ---- Google credentials that could not be refreshed ------------------------------------------


def deployed_refresh_failure(monkeypatch, failure: BaseException) -> RefreshError:
    """What the deployed engine's Google credentials raise when the request for a token, sent
    to SegmentStream, fails with ``failure``: a refresh error from the SDK's own error from it.

    The refresh is made once its work's deadline has passed, so its one request is not tried
    again (a passing failure is, while the deadline leaves time: see
    ``test_deployment_credentials``)."""
    from test_deployment_credentials import Server, identity

    monkeypatch.setattr(_deployment_credentials, "_open", Server(failure))
    credentials = DeploymentGoogleCredentials(identity(), cache=_TokenCache(GOOGLE_TOKEN))
    passed = _deadline.Deadline(0.0, clock=lambda: 1.0, sleep=lambda seconds: None)
    with _deadline.within(passed), pytest.raises(RefreshError) as raised:
        credentials.refresh(None)
    return raised.value


def broker_refresh_failure(failure: BaseException) -> RefreshError:
    """What a managed run's Google credentials raise when the broker's token request fails."""
    from test_managed_credentials import BROKER_URL, RUN_ID

    provider = ManagedExecutionCredentialsProvider(
        broker_url=BROKER_URL, grant="grant", run_id=RUN_ID
    )
    provider._opener = SimpleNamespace(open=Mock(side_effect=failure))
    with pytest.raises(RefreshError) as raised:
        RuntimeGoogleCredentials(provider).refresh(None)
    return raised.value


def answered(status: int, code: str | None = None) -> HTTPError:
    body = json.dumps({"error": code, "requestId": "req-1"} if code else {}).encode()
    return HTTPError("https://segmentstream.example", status, "answer", {}, io.BytesIO(body))


PASSING_REFRESHES = {
    "credentials briefly unavailable (503)": lambda: answered(
        503, "runtime_credentials_unavailable"
    ),
    "internal error (500)": lambda: answered(500),
    # A front such as Cloudflare answers with its own 5xx when the origin is unreachable.
    "origin error (520)": lambda: answered(520),
    "origin unreachable (522)": lambda: answered(522),
    "origin timed out (524)": lambda: answered(524),
    "rate limited (429)": lambda: answered(429),
    "request timeout (408)": lambda: answered(408),
    "connection refused": lambda: URLError(ConnectionRefusedError(111, "Connection refused")),
    "timed out": lambda: TimeoutError("timed out"),
}
REFUSED_REFRESHES = {
    "unauthorized (401)": lambda: answered(401, "runtime_unauthorized"),
    "not granted (403)": lambda: answered(403, "runtime_value_not_granted"),
    "invalid grant (400)": lambda: answered(400, "invalid_grant"),
}


@pytest.mark.parametrize("source", ["deployed", "broker"])
@pytest.mark.parametrize("failure", PASSING_REFRESHES.values(), ids=PASSING_REFRESHES.keys())
def test_credentials_briefly_unavailable_pass(monkeypatch, source, failure):
    """A refresh that met a 5xx, a 408 or a 429, or a failed transport, may succeed when it is
    tried again, however many links lie between the warehouse's error and the response."""
    error = (
        deployed_refresh_failure(monkeypatch, failure())
        if source == "deployed"
        else broker_refresh_failure(failure())
    )
    assert is_transient(error)
    wrapped = materialization_error("Could not create warehouse namespace gold.", error)
    assert isinstance(wrapped, TransientWarehouseError)


@pytest.mark.parametrize("source", ["deployed", "broker"])
@pytest.mark.parametrize("failure", REFUSED_REFRESHES.values(), ids=REFUSED_REFRESHES.keys())
def test_credentials_refused_do_not_pass(monkeypatch, source, failure):
    error = (
        deployed_refresh_failure(monkeypatch, failure())
        if source == "deployed"
        else broker_refresh_failure(failure())
    )
    assert not is_transient(error)


def test_a_refresh_google_auth_marks_retryable_passes_and_others_do_not():
    assert is_transient(RefreshError("temporarily_unavailable", retryable=True))
    assert not is_transient(RefreshError("invalid_grant: Bad Request"))
    invalid = RefreshError("SegmentStream could not refresh workspace Google credentials.")
    invalid.__cause__ = ValueError("Invalid token")
    assert not is_transient(invalid), "a token SegmentStream sent and nobody can use"


class UnauthorizedBackend:
    """A backend whose client cannot refresh its credentials: every request raises ``error``."""

    def __init__(self, error: BaseException) -> None:
        self.error = error
        self.client = SimpleNamespace()

    def create_database(self, name: str, **_: object) -> None:
        raise self.error


def test_a_namespace_that_could_not_be_created_for_a_credential_outage_is_transient(monkeypatch):
    """The live failure: ``Could not create warehouse namespace ...; caused by RefreshError:
    ... 503, runtime_credentials_unavailable`` is retried under the asset's policy."""
    outage = deployed_refresh_failure(monkeypatch, answered(503, "runtime_credentials_unavailable"))
    monkeypatch.setattr(
        _resource, "_connect_bigquery", lambda configuration: UnauthorizedBackend(outage)
    )
    warehouse = WarehouseResource(
        engine="bigquery", catalog="ss-test-workspace", default_namespace="gold"
    )
    with pytest.raises(WarehouseMaterializationError) as raised:
        warehouse.ensure_namespace("gold")
    assert raised.value.transient and raised.value.__cause__ is outage
    refused_now = deployed_refresh_failure(monkeypatch, answered(401, "runtime_unauthorized"))
    monkeypatch.setattr(
        _resource, "_connect_bigquery", lambda configuration: UnauthorizedBackend(refused_now)
    )
    warehouse = WarehouseResource(
        engine="bigquery", catalog="ss-test-workspace", default_namespace="gold"
    )
    with pytest.raises(WarehouseMaterializationError) as raised:
        warehouse.ensure_namespace("gold")
    assert not raised.value.transient
