from enum import StrEnum


class PluginRolloutSelector(StrEnum):
    ALL = "all"
    ORG = "org"
    PRODUCT_LINE = "product_line"
    SITES = "sites"

    def __str__(self) -> str:
        return str(self.value)
