from enum import StrEnum


class ContainerBookingStaffRole(StrEnum):
    MANAGER = "manager"
    STAFF = "staff"
    VIEWER = "viewer"

    def __str__(self) -> str:
        return str(self.value)
