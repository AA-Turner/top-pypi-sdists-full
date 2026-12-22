from enum import StrEnum


class SitePhpExtensionAvailability(StrEnum):
    NOT_IN_SERVER_BUILD = "not_in_server_build"
    SERVER_BUILD = "server_build"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
