from enum import StrEnum


class ComputeServerMessageCodeType2Type1(StrEnum):
    BOOT_UNREACHABLE = "boot_unreachable"
    BOOT_UNREACHABLE_TICKET = "boot_unreachable_ticket"
    BUILD_FAILED_NO_TICKET = "build_failed_no_ticket"
    BUILD_FAILED_TICKET = "build_failed_ticket"
    BUILD_NEVER_BUILT_NOT_CHARGED = "build_never_built_not_charged"
    BUILD_RETRY_HELD = "build_retry_held"
    FIRST_BOOT_ERROR = "first_boot_error"

    def __str__(self) -> str:
        return str(self.value)
