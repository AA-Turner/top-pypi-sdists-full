from enum import StrEnum


class InfrastructureAddressKind(StrEnum):
    CLUSTER_NODE = "cluster_node"
    CONTROL_PLANE = "control_plane"
    FLEET_HOST = "fleet_host"
    FLOATING = "floating"
    LOAD_BALANCER = "load_balancer"
    UNASSIGNED = "unassigned"

    def __str__(self) -> str:
        return str(self.value)
