from enum import StrEnum


class ChatWidgetInstall(StrEnum):
    SNIPPET = "snippet"
    WORDPRESS_MANAGED = "wordpress_managed"

    def __str__(self) -> str:
        return str(self.value)
