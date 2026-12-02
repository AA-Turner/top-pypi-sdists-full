from enum import StrEnum


class BoardInboundEndpointWriteSignatureScheme(StrEnum):
    GITHUB = "github"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
