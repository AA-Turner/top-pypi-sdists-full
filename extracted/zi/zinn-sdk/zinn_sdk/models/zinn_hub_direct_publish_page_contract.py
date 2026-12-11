from enum import StrEnum


class ZinnHubDirectPublishPageContract(StrEnum):
    DIRECT_PUBLISH_FEEDV1 = "direct-publish-feed/v1"

    def __str__(self) -> str:
        return str(self.value)
