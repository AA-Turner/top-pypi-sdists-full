from enum import StrEnum


class WordPressFleetSiteQuarantine(StrEnum):
    MALWARE = "malware"
    VALUE_0 = ""
    WORDPRESS_CONFIG = "wordpress_config"
    WORDPRESS_DATABASE = "wordpress_database"

    def __str__(self) -> str:
        return str(self.value)
