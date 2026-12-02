from enum import StrEnum


class AdminTldPriceChangeSource(StrEnum):
    CATEGORY_SWEEP = "category_sweep"
    REGISTRAR_SYNC = "registrar_sync"
    STAFF_POLICY = "staff_policy"

    def __str__(self) -> str:
        return str(self.value)
