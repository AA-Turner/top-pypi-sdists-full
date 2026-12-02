from enum import StrEnum


class WordPressReachability(StrEnum):
    CLIENT_ERROR = "client_error"
    MAINTENANCE = "maintenance"
    OK = "ok"
    SERVER_ERROR = "server_error"
    UNKNOWN = "unknown"
    UNREACHABLE = "unreachable"

    def __str__(self) -> str:
        return str(self.value)
