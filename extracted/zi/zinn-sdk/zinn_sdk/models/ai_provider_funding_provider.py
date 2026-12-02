from enum import StrEnum


class AiProviderFundingProvider(StrEnum):
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OPENAI = "openai"
    XAI = "xai"

    def __str__(self) -> str:
        return str(self.value)
