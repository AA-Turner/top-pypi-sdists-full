from enum import StrEnum


class SocialPersonRequiredCode(StrEnum):
    PERSON_REQUIRED = "PERSON_REQUIRED"

    def __str__(self) -> str:
        return str(self.value)
