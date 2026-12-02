from enum import StrEnum


class MigrationReason(StrEnum):
    CAPACITY = "capacity"
    CUSTOMER_REQUEST = "customer_request"
    DECOMMISSION = "decommission"
    FOOTPRINT = "footprint"
    INCIDENT = "incident"
    OWN_VPS = "own_vps"
    OWN_VPS_ROLLBACK = "own_vps_rollback"
    REBALANCE = "rebalance"

    def __str__(self) -> str:
        return str(self.value)
