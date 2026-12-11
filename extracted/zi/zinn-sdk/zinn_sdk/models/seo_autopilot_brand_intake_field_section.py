from enum import StrEnum


class SeoAutopilotBrandIntakeFieldSection(StrEnum):
    BUSINESS = "business"
    INTAKE = "intake"

    def __str__(self) -> str:
        return str(self.value)
