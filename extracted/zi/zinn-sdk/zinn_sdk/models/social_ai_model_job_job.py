from enum import StrEnum


class SocialAiModelJobJob(StrEnum):
    CAPTION = "caption"
    HASHTAGS = "hashtags"
    IMAGE = "image"

    def __str__(self) -> str:
        return str(self.value)
