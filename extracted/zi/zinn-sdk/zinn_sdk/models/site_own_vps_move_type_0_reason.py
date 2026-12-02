from enum import StrEnum


class SiteOwnVpsMoveType0Reason(StrEnum):
    OWN_VPS = "own_vps"
    OWN_VPS_ROLLBACK = "own_vps_rollback"

    def __str__(self) -> str:
        return str(self.value)
