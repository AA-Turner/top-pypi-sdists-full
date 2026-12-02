from enum import StrEnum


class SiteApplicationReinstallRefusalType3Type1(StrEnum):
    NOT_ACTIVE = "not_active"
    NOT_ON_FLEET = "not_on_fleet"
    NOT_PHP_APP = "not_php_app"
    NO_APPLICATION = "no_application"

    def __str__(self) -> str:
        return str(self.value)
