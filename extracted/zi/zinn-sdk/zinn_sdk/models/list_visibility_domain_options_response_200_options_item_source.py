from enum import StrEnum


class ListVisibilityDomainOptionsResponse200OptionsItemSource(StrEnum):
    CONNECTED = "connected"
    HOSTED = "hosted"
    REGISTERED = "registered"

    def __str__(self) -> str:
        return str(self.value)
