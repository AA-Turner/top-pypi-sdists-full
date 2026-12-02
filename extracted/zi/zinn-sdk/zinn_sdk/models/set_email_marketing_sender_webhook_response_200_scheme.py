from enum import StrEnum


class SetEmailMarketingSenderWebhookResponse200Scheme(StrEnum):
    MAILGUN_HMAC = "mailgun_hmac"
    SNS = "sns"
    SVIX = "svix"
    URL_TOKEN = "url_token"

    def __str__(self) -> str:
        return str(self.value)
