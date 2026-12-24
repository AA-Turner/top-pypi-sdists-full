from enum import StrEnum


class ContainerAppCreateSource(StrEnum):
    README_BUTTON = "readme_button"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
