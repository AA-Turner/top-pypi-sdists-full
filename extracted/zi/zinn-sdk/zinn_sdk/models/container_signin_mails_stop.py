from enum import StrEnum


class ContainerSigninMailsStop(StrEnum):
    ALL_APPS = "all_apps"
    BOUNCES = "bounces"
    DAY = "day"
    MONTH = "month"
    ORGANISATION = "organisation"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
