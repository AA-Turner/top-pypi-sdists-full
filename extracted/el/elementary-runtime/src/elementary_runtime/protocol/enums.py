from elementary_runtime.protocol.base import ProtocolEnum


class TaskType(ProtocolEnum):
    SQL_TEST_V1 = "sql_test.v1"
    RUN_SQL_V1 = "run_sql.v1"


class ConnectionHealth(ProtocolEnum):
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    NOT_CHECKED = "not_checked"


class ConnectionErrorCode(ProtocolEnum):
    AUTHENTICATION_FAILED = "authentication_failed"
    NETWORK_UNREACHABLE = "network_unreachable"
    PERMISSION_DENIED = "permission_denied"
    QUERY_TIMEOUT = "query_timeout"
    QUERY_FAILED = "query_failed"


class HeartbeatStatus(ProtocolEnum):
    EXTENDED = "extended"
    STALE = "stale"
    COMPLETED = "completed"
    NOT_FOUND = "not_found"


class SubmittedResultStatus(ProtocolEnum):
    ACCEPTED = "accepted"
    ALREADY_COMPLETED = "already_completed"


class ErrorCode(ProtocolEnum):
    INVALID_REQUEST = "invalid_request"
    INVALID_TOKEN = "invalid_token"
    FORBIDDEN_CONNECTION = "forbidden_connection"
    UNKNOWN_INSTANCE = "unknown_instance"
    UNKNOWN_RESOURCE = "unknown_resource"
    INCOMPATIBLE_VERSION = "incompatible_version"
    INVALID_CONNECTION_STATE = "invalid_connection_state"
    PAYLOAD_TOO_LARGE = "payload_too_large"
    UNSUPPORTED_TASK_TYPE = "unsupported_task_type"
    INVALID_RESULT = "invalid_result"
    INVALID_TELEMETRY_EVENT = "invalid_telemetry_event"
    RATE_LIMITED = "rate_limited"
    PROCESSING_FAILED = "processing_failed"
    SERVICE_UNAVAILABLE = "service_unavailable"


class TelemetryEventType(ProtocolEnum):
    RUNTIME_STARTED = "runtime_started"
    RUNTIME_STOPPED = "runtime_stopped"
    TASK_EXECUTION_SUMMARY = "task_execution_summary"
    RUNTIME_EXCEPTION = "runtime_exception"


class RuntimeStopReason(ProtocolEnum):
    GRACEFUL = "graceful"
    DRAIN_TIMEOUT = "drain_timeout"
    FAILED = "failed"


class TaskExecutionOutcome(ProtocolEnum):
    COMPLETED = "completed"
    QUERY_ERROR = "query_error"
    TIMEOUT = "timeout"
    PERMISSION_ERROR = "permission_error"


class ExceptionComponent(ProtocolEnum):
    COORDINATOR = "coordinator"
    SQL_VALIDATOR = "sql_validator"
    WAREHOUSE_CLIENT = "warehouse_client"
    RESULT_ENCODER = "result_encoder"


class ExceptionOperation(ProtocolEnum):
    REGISTER = "register"
    STREAM_TASKS = "stream_tasks"
    HEARTBEAT = "heartbeat"
    EXECUTE = "execute"
    SUBMIT_RESULTS = "submit_results"
    SEND_TELEMETRY = "send_telemetry"
    SHUTDOWN = "shutdown"


class TestSourceType(ProtocolEnum):
    CLOUD_TEST = "cloud_test"


class StreamEventType(ProtocolEnum):
    TASK = "task"
    STREAM_END = "stream_end"
    ERROR = "error"


class StreamEndReason(ProtocolEnum):
    CAPACITY_FILLED = "capacity_filled"
    MAX_DURATION = "max_duration"
    REAUTHENTICATION_REQUIRED = "reauthentication_required"
    AUTHORIZATION_CHANGED = "authorization_changed"
    SERVER_SHUTDOWN = "server_shutdown"
