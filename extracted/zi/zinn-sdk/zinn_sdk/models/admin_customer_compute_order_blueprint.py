from enum import StrEnum


class AdminCustomerComputeOrderBlueprint(StrEnum):
    BARE = "bare"
    DOCKER = "docker"
    K3S = "k3s"
    K3S_ARGOCD = "k3s_argocd"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
