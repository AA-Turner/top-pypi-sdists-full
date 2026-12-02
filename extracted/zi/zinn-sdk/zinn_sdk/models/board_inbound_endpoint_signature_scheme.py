from enum import StrEnum


class BoardInboundEndpointSignatureScheme(StrEnum):
    GITHUB = "github"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
