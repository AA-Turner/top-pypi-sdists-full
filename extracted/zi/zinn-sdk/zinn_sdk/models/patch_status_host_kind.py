from enum import StrEnum


class PatchStatusHostKind(StrEnum):
    BOX = "box"
    CI = "ci"
    CLUSTER_NODE = "cluster_node"
    WORKER = "worker"

    def __str__(self) -> str:
        return str(self.value)
