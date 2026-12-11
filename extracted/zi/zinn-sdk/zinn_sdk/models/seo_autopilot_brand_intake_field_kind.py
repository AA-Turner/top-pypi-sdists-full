from enum import StrEnum


class SeoAutopilotBrandIntakeFieldKind(StrEnum):
    CHOICE = "choice"
    LINES = "lines"
    LONGTEXT = "longtext"
    NAMES = "names"
    SOCIALS = "socials"
    TEXT = "text"
    URL = "url"
    YEAR = "year"

    def __str__(self) -> str:
        return str(self.value)
