from enum import StrEnum


class SiteDomainPointingSiteStateType2Type1(StrEnum):
    ACCESS_RULE_DENIES = "access_rule_denies"
    MAINTENANCE_MODE = "maintenance_mode"

    def __str__(self) -> str:
        return str(self.value)
