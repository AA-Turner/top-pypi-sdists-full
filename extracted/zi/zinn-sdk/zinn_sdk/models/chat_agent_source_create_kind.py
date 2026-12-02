from enum import StrEnum


class ChatAgentSourceCreateKind(StrEnum):
    CRAWL = "crawl"
    HOSTED_FILES = "hosted_files"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
