from enum import StrEnum


class SiteSmartUpdateRunPagesItemBroke(StrEnum):
    BLANK = "blank"
    GONE = "gone"
    NO_ANSWER = "no_answer"
    PHP_ERROR = "php_error"
    SERVER_ERROR = "server_error"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
