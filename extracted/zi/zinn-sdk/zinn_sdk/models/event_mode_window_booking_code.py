from enum import StrEnum


class EventModeWindowBookingCode(StrEnum):
    EVENT_MODE_24H = "event_mode_24h"
    EVENT_MODE_3D = "event_mode_3d"
    EVENT_MODE_7D = "event_mode_7d"

    def __str__(self) -> str:
        return str(self.value)
