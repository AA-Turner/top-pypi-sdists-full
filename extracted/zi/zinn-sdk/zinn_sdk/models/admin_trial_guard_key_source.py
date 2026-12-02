from enum import StrEnum


class AdminTrialGuardKeySource(StrEnum):
    DERIVED = "derived"
    VAULT = "vault"

    def __str__(self) -> str:
        return str(self.value)
