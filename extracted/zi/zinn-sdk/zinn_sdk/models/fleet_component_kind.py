from enum import StrEnum


class FleetComponentKind(StrEnum):
    ALT_PHP = "alt_php"
    CLOUDFLARED = "cloudflared"
    CLOUDLINUX = "cloudlinux"
    FALCO = "falco"
    IMUNIFY = "imunify"
    KERNELCARE = "kernelcare"
    LITESPEED = "litespeed"
    PANELS = "panels"

    def __str__(self) -> str:
        return str(self.value)
