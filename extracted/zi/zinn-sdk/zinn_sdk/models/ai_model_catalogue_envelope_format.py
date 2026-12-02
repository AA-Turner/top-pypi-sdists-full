from enum import StrEnum


class AiModelCatalogueEnvelopeFormat(StrEnum):
    ZINN_AI_CATALOGUE1 = "zinn-ai-catalogue/1"

    def __str__(self) -> str:
        return str(self.value)
