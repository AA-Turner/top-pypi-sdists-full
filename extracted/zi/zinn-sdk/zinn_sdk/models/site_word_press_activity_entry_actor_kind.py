from enum import StrEnum


class SiteWordPressActivityEntryActorKind(StrEnum):
    API_KEY = "api_key"
    ASSISTANT = "assistant"
    AUTOMATIC_UPDATE = "automatic_update"
    PERSON = "person"
    PLATFORM = "platform"

    def __str__(self) -> str:
        return str(self.value)
