from enum import StrEnum


class AiReportKind(StrEnum):
    AI_UPDATE_GUARD = "ai_update_guard"
    AI_WEBMASTER = "ai_webmaster"

    def __str__(self) -> str:
        return str(self.value)
