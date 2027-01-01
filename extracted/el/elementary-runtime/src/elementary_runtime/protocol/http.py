from typing import Final


class Paths:
    REGISTER_INSTANCE: Final = "/instances/register"
    STREAM_TASKS: Final = "/tasks/stream"
    HEARTBEAT_TASKS: Final = "/tasks/heartbeat"
    SUBMIT_RESULTS: Final = "/tasks/results"
    TELEMETRY: Final = "/telemetry"


class Headers:
    INSTANCE_ID: Final = "X-Elementary-Runtime-Instance-ID"
    REQUEST_ID: Final = "X-Request-ID"
    RETRY_AFTER: Final = "Retry-After"
