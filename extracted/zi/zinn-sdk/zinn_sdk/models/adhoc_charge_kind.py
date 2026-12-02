from enum import StrEnum


class AdhocChargeKind(StrEnum):
    COMPUTE_SERVER = "compute_server"
    COMPUTE_SERVICE = "compute_service"
    CONNECTED_SERVER = "connected_server"
    EXTRA_PURCHASE = "extra_purchase"
    VALUE_0 = ""
    WHMCS_LICENCE = "whmcs_licence"

    def __str__(self) -> str:
        return str(self.value)
