from enum import Enum


class ListLinkedDraftsJsonBodyFlowValueOnConcurrencyLimit(str, Enum):
    FAIL = "fail"
    QUEUE = "queue"

    def __str__(self) -> str:
        return str(self.value)
