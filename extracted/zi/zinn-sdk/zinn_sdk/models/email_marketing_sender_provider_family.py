from enum import StrEnum


class EmailMarketingSenderProviderFamily(StrEnum):
    ESP_API = "esp_api"
    MAILBOX = "mailbox"

    def __str__(self) -> str:
        return str(self.value)
