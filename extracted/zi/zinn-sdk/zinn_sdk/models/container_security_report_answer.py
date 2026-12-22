from enum import StrEnum


class ContainerSecurityReportAnswer(StrEnum):
    NOT_ANSWERING = "not_answering"
    VALUE_0 = ""
    WEBSOCKET_ONLY = "websocket_only"

    def __str__(self) -> str:
        return str(self.value)
