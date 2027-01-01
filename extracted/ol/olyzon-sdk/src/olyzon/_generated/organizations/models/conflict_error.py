from enum import StrEnum


class ConflictError(StrEnum):
    ALREADY_INVITED = "already_invited"
    ALREADY_MEMBER = "already_member"
    LAST_ADMIN = "last_admin"
    NAME_TAKEN = "name_taken"
    NOT_MANAGED = "not_managed"
    REGION_MISMATCH = "region_mismatch"
    SLUG_TAKEN = "slug_taken"

    def __str__(self) -> str:
        return str(self.value)
