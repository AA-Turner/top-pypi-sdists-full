from enum import StrEnum


class TestingKind(StrEnum):
    ONLINE_STORE = "online_store"
    WEBSITE = "website"
    WEB_APP = "web_app"

    def __str__(self) -> str:
        return str(self.value)
