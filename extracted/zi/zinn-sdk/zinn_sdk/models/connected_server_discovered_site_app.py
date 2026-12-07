from enum import StrEnum


class ConnectedServerDiscoveredSiteApp(StrEnum):
    PHP = "php"
    STATIC = "static"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
