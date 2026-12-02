from enum import StrEnum


class SubmitEmailMarketingUsRegistrationBodyCampaignUsecase(StrEnum):
    MARKETING = "MARKETING"

    def __str__(self) -> str:
        return str(self.value)
