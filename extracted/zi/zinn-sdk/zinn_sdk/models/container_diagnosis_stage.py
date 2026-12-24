from enum import StrEnum


class ContainerDiagnosisStage(StrEnum):
    BUILD = "build"
    NONE = "none"
    RUNTIME = "runtime"

    def __str__(self) -> str:
        return str(self.value)
