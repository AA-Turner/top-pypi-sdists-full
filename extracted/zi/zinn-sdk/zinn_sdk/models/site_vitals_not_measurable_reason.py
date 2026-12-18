from enum import StrEnum


class SiteVitalsNotMeasurableReason(StrEnum):
    NOT_FOUND = "not_found"
    NOT_HTML = "not_html"
    NO_DNS = "no_dns"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
