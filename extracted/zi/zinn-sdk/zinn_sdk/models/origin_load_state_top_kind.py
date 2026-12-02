from enum import StrEnum


class OriginLoadStateTopKind(StrEnum):
    ADMIN = "admin"
    OWN_JOBS = "own_jobs"
    PAGES = "pages"
    SATURATED = "saturated"
    TRANSLATED_PATHS = "translated_paths"
    VALUE_0 = ""
    VISITOR_AJAX = "visitor_ajax"

    def __str__(self) -> str:
        return str(self.value)
