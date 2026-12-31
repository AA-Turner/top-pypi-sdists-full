from enum import StrEnum


class ContainerBookingStaffChangeRole(StrEnum):
    MANAGER = "manager"
    STAFF = "staff"
    VIEWER = "viewer"

    def __str__(self) -> str:
        return str(self.value)
