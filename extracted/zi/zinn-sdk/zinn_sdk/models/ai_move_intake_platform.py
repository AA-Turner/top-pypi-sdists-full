from enum import StrEnum


class AiMoveIntakePlatform(StrEnum):
    CPANEL = "cpanel"
    DIRECTADMIN = "directadmin"
    JOOMLA = "joomla"
    MOODLE = "moodle"
    OTHER = "other"
    PLESK = "plesk"
    STATIC = "static"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
