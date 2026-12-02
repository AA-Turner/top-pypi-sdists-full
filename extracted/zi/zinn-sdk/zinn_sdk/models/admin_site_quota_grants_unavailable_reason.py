from enum import StrEnum


class AdminSiteQuotaGrantsUnavailableReason(StrEnum):
    DELETED = "deleted"
    EXTERNAL = "external"
    FLEET_UNSUPPORTED = "fleet_unsupported"
    NOT_SUPPORTED = "not_supported"
    OWN_COMPUTE = "own_compute"
    PANEL_HOSTED = "panel_hosted"
    STATIC_EDGE = "static_edge"
    VALUE_0 = ""
    VENDOR_HOSTED = "vendor_hosted"

    def __str__(self) -> str:
        return str(self.value)
