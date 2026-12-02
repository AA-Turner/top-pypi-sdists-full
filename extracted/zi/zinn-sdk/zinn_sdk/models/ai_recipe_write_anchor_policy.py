from enum import StrEnum


class AiRecipeWriteAnchorPolicy(StrEnum):
    EVERY_POST = "every_post"
    NONE = "none"
    ROTATE = "rotate"

    def __str__(self) -> str:
        return str(self.value)
