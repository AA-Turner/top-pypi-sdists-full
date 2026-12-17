from __future__ import annotations

REQUEST_ID_HEADER = "x-request-id"
SESSION_ID_HEADER = "x-session-id"
SUBMITTED_AT_EPOCH_HEADER = "x-submitted-at-epoch"
ORG_ID_HEADER = "x-organization-id"
SYSTEM_USER_ID_HEADER = "x-system-user-id"
OS_NAME_HEADER = "x-os-name"
INVOCATION_ID_HEADER = "x-dbt-invocation-id"
CLOUD_RUN_ID_HEADER = "x-dbt-cloud-run-id"
CLIENT_TYPE_HEADER = "x-client-type"

CLIENT_TYPE_V1 = "v1"
CLIENT_TYPE_V2 = "v2"

NO_OP_STATUS = "NO-OP"

SUPPORTED_DIALECT_TIME_TRAVEL_DEFAULTS: dict[str, int] = {
    "bigquery": 604800,
}
