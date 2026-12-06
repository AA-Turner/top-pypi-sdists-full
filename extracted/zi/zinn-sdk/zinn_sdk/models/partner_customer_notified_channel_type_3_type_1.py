from enum import StrEnum


class PartnerCustomerNotifiedChannelType3Type1(StrEnum):
    EMAIL = "email"
    EMAIL_AND_IN_APP = "email_and_in_app"
    IN_APP = "in_app"
    OTHER = "other"
    SMS = "sms"

    def __str__(self) -> str:
        return str(self.value)
