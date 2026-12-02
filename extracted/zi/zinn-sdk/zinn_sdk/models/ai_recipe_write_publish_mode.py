from enum import StrEnum


class AiRecipeWritePublishMode(StrEnum):
    DRAFT = "draft"
    PUBLISH = "publish"
    SCHEDULE = "schedule"

    def __str__(self) -> str:
        return str(self.value)
