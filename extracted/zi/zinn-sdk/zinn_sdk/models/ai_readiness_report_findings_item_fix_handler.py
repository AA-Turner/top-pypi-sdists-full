from enum import StrEnum


class AiReadinessReportFindingsItemFixHandler(StrEnum):
    BUILD_WITH_ZINN = "build_with_zinn"
    CANNOT_FIX = "cannot_fix"
    LLMS_FILES = "llms_files"

    def __str__(self) -> str:
        return str(self.value)
