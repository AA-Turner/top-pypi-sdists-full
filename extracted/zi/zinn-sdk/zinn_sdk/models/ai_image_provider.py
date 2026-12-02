from enum import StrEnum


class AiImageProvider(StrEnum):
    GOOGLE = "google"
    OPENAI = "openai"
    XAI = "xai"

    def __str__(self) -> str:
        return str(self.value)
