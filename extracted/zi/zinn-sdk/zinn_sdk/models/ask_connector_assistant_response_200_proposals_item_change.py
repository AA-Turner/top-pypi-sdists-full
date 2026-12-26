from enum import StrEnum


class AskConnectorAssistantResponse200ProposalsItemChange(StrEnum):
    DEACTIVATE_PLUGIN = "deactivate_plugin"
    FLUSH_PERMALINKS = "flush_permalinks"

    def __str__(self) -> str:
        return str(self.value)
