from enum import StrEnum


class CheckOutboundMailBodyProvider(StrEnum):
    MAILGUN = "mailgun"
    POSTMARK = "postmark"
    RESEND = "resend"
    SENDGRID = "sendgrid"
    SES = "ses"
    SMTP = "smtp"

    def __str__(self) -> str:
        return str(self.value)
