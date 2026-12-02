from enum import StrEnum


class MarketplaceLinkGuaranteeLastResultType2Type1(StrEnum):
    LINK_MISSING = "link_missing"
    OK = "ok"
    PAGE_ERROR = "page_error"
    UNREACHABLE = "unreachable"

    def __str__(self) -> str:
        return str(self.value)
