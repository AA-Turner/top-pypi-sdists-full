from enum import StrEnum


class TestingAccountMode(StrEnum):
    GIVEN = "given"
    NONE = "none"
    OWN_SIGNUP = "own_signup"

    def __str__(self) -> str:
        return str(self.value)
