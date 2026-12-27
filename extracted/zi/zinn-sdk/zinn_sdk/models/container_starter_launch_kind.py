from enum import StrEnum


class ContainerStarterLaunchKind(StrEnum):
    BOOKING = "booking"
    CONTACT = "contact"
    EVENT = "event"
    ORDER = "order"
    WAITLIST = "waitlist"

    def __str__(self) -> str:
        return str(self.value)
