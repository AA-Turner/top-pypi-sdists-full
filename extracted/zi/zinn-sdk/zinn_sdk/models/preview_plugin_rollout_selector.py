from enum import StrEnum


class PreviewPluginRolloutSelector(StrEnum):
    ALL = "all"
    ORG = "org"
    PRODUCT_LINE = "product_line"

    def __str__(self) -> str:
        return str(self.value)
