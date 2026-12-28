from enum import StrEnum


class ContainerAppCreateSource(StrEnum):
    BUILDER_BOLT = "builder_bolt"
    BUILDER_LOVABLE = "builder_lovable"
    BUILDER_REPLIT = "builder_replit"
    BUILDER_V0 = "builder_v0"
    README_BUTTON = "readme_button"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
