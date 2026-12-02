from enum import StrEnum


class TicketContextType0RequestTopic(StrEnum):
    ADDON = "addon"
    BIGGER_SIZE = "bigger_size"
    FEATURE = "feature"
    INTEGRATION = "integration"
    OTHER = "other"

    def __str__(self) -> str:
        return str(self.value)
