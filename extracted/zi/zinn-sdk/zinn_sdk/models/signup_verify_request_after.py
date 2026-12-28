from enum import StrEnum


class SignupVerifyRequestAfter(StrEnum):
    NO_ANSWER = "no_answer"
    SERVER_ERROR = "server_error"
    SIGN_IN_CHECK_FAILED = "sign_in_check_failed"
    SIGN_IN_FAILED = "sign_in_failed"

    def __str__(self) -> str:
        return str(self.value)
