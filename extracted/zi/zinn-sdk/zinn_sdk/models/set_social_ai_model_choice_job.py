from enum import StrEnum


class SetSocialAiModelChoiceJob(StrEnum):
    CAPTION = "caption"
    HASHTAGS = "hashtags"
    IMAGE = "image"

    def __str__(self) -> str:
        return str(self.value)
