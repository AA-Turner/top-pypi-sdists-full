from enum import StrEnum


class SeoClientWorkInputKind(StrEnum):
    LINK_BUILT = "link_built"
    NOTE = "note"
    ONSITE = "onsite"
    REPORT_URL = "report_url"

    def __str__(self) -> str:
        return str(self.value)
