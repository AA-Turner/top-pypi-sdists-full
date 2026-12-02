from enum import StrEnum


class OpsDigestKind(StrEnum):
    DEPENDENCY = "dependency"
    HEALTH = "health"
    LOG_REVIEW = "log_review"
    PUBLIC_WEB_COST = "public_web_cost"

    def __str__(self) -> str:
        return str(self.value)
