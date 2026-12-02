from enum import StrEnum


class AiModelNoticeSurface(StrEnum):
    BOARD = "board"
    RECIPE = "recipe"
    RECIPE_IMAGE = "recipe_image"

    def __str__(self) -> str:
        return str(self.value)
