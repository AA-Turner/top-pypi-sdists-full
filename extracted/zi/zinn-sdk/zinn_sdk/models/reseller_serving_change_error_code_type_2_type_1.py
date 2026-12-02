from enum import StrEnum


class ResellerServingChangeErrorCodeType2Type1(StrEnum):
    BOX_UNCONFIRMED = "box_unconfirmed"
    CONFLICT = "conflict"
    GONE = "gone"
    UNSUPPORTED = "unsupported"

    def __str__(self) -> str:
        return str(self.value)
