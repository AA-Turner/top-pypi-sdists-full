from enum import StrEnum


class ListManagedHostsEstate(StrEnum):
    CLUSTER_NODE = "cluster_node"
    STANDALONE = "standalone"
    WORKER = "worker"
    WORKLOAD = "workload"

    def __str__(self) -> str:
        return str(self.value)
