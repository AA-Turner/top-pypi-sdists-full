from enum import StrEnum


class ReceiveZinnHubLaunchEventResponse200Result(StrEnum):
    ALREADY_TAKEN = "already_taken"
    OLDER = "older"
    STATUS_NOT_KNOWN = "status_not_known"
    STORED = "stored"
    UNKNOWN_REQUEST = "unknown_request"

    def __str__(self) -> str:
        return str(self.value)
