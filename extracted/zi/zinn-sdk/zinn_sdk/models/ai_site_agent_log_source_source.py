from enum import StrEnum


class AiSiteAgentLogSourceSource(StrEnum):
    CRON = "cron"
    DISK = "disk"
    MEMORY = "memory"
    PHP_FATAL = "php_fatal"
    SLOW_QUERY = "slow_query"
    WEB_ACCESS = "web_access"
    WEB_ERROR = "web_error"

    def __str__(self) -> str:
        return str(self.value)
