from enum import StrEnum


class ReceiveAdsStockWebhookResponse200DataNote(StrEnum):
    CHANGED = "changed"
    NOSTOCK = "noStock"
    NOTJSON = "notJson"
    OTHERHOST = "otherHost"
    PING = "ping"
    SAME = "same"

    def __str__(self) -> str:
        return str(self.value)
