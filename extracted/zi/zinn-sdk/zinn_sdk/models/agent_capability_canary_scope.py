from enum import StrEnum


class AgentCapabilityCanaryScope(StrEnum):
    DOMAIN = "domain"
    HOST = "host"
    SITE = "site"

    def __str__(self) -> str:
        return str(self.value)
