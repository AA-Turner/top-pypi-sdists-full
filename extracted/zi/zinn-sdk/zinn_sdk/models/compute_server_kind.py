from enum import StrEnum


class ComputeServerKind(StrEnum):
    GPU = "gpu"
    METAL = "metal"
    VM = "vm"

    def __str__(self) -> str:
        return str(self.value)
