from enum import StrEnum


class ListAdminAdoptionFeatureOrgsState(StrEnum):
    ACTIVE = "active"
    DORMANT = "dormant"
    NEVER = "never"
    TRIED_ONCE = "tried_once"

    def __str__(self) -> str:
        return str(self.value)
