from enum import StrEnum


class AiMoveStaffWatch(StrEnum):
    FIRST_LIVE_CPANEL = "first_live_cpanel"
    FIRST_LIVE_DIRECTADMIN = "first_live_directadmin"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
