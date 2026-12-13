from enum import StrEnum


class SocialBioBlockWriteKind(StrEnum):
    CAPTURE = "capture"
    LATEST_POSTS = "latest_posts"
    LINK = "link"
    PRODUCT = "product"
    VIDEO = "video"

    def __str__(self) -> str:
        return str(self.value)
