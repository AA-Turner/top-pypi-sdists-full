from enum import StrEnum


class SocialQueueSlotSuggestionsSource(StrEnum):
    NETWORK_DEFAULT = "network_default"

    def __str__(self) -> str:
        return str(self.value)
