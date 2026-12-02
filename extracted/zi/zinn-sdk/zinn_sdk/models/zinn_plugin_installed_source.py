from enum import StrEnum


class ZinnPluginInstalledSource(StrEnum):
    WORDPRESS_ORG = "wordpress_org"
    ZINN = "zinn"

    def __str__(self) -> str:
        return str(self.value)
