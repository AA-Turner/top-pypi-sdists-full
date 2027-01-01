from enum import StrEnum


class CallerIdentityCred(StrEnum):
    API_KEY = "api_key"
    GRANT = "grant"
    M2M = "m2m"
    OAUTH = "oauth"
    SESSION = "session"

    def __str__(self) -> str:
        return str(self.value)
