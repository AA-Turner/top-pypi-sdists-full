from enum import StrEnum


class DeleteAdsCrmSourceVendor(StrEnum):
    CALLS_CSV = "calls_csv"
    CSV = "csv"
    HUBSPOT = "hubspot"
    PIPEDRIVE = "pipedrive"
    SALESFORCE = "salesforce"
    SHEET = "sheet"
    TELNYX = "telnyx"

    def __str__(self) -> str:
        return str(self.value)
