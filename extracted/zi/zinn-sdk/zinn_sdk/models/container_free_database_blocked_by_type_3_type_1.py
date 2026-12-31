from enum import StrEnum


class ContainerFreeDatabaseBlockedByType3Type1(StrEnum):
    ENV_NAME = "env_name"
    OTHER_APP = "other_app"

    def __str__(self) -> str:
        return str(self.value)
