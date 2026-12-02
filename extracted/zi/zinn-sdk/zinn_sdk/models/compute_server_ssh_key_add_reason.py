from enum import StrEnum


class ComputeServerSshKeyAddReason(StrEnum):
    BUILT_BEFORE_TERMINAL = "built_before_terminal"
    TERMINAL_OFF = "terminal_off"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
