from enum import StrEnum


class AiMoveIntakeSourceApp(StrEnum):
    JOOMLA = "joomla"
    MOODLE = "moodle"
    OTHER = "other"
    STATIC = "static"
    VALUE_0 = ""
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
