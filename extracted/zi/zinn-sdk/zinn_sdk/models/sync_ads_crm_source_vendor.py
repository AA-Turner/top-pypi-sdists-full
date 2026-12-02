from enum import StrEnum


class SyncAdsCrmSourceVendor(StrEnum):
    HUBSPOT = "hubspot"
    PIPEDRIVE = "pipedrive"
    SALESFORCE = "salesforce"
    SHEET = "sheet"

    def __str__(self) -> str:
        return str(self.value)
