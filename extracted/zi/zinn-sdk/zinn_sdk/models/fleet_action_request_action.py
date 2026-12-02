from enum import StrEnum


class FleetActionRequestAction(StrEnum):
    DRAIN = "drain"
    RESTART_LITESPEED = "restart_litespeed"
    RESTART_PANEL = "restart_panel"
    RESTART_SERVER = "restart_server"
    UNDRAIN = "undrain"

    def __str__(self) -> str:
        return str(self.value)
