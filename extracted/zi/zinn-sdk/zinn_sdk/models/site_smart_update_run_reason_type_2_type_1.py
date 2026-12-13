from enum import StrEnum


class SiteSmartUpdateRunReasonType2Type1(StrEnum):
    CHANGED_TOO_MUCH = "changed_too_much"
    COULD_NOT_FINISH = "could_not_finish"
    HTTP_ERROR = "http_error"
    NO_PICTURES = "no_pictures"
    PAGE_BROKE = "page_broke"
    WP_BROKEN = "wp_broken"

    def __str__(self) -> str:
        return str(self.value)
