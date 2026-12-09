from enum import StrEnum


class ChatAgentSourceKind(StrEnum):
    CRAWL = "crawl"
    HOSTED_FILES = "hosted_files"
    MANUAL = "manual"
    UPLOAD = "upload"

    def __str__(self) -> str:
        return str(self.value)
