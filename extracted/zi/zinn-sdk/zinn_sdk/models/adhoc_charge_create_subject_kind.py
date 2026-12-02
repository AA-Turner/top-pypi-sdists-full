from enum import StrEnum


class AdhocChargeCreateSubjectKind(StrEnum):
    COMPUTE_SERVICE = "compute_service"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
