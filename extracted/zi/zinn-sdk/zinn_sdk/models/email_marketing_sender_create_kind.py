from enum import StrEnum


class EmailMarketingSenderCreateKind(StrEnum):
    BREVO = "brevo"
    ELASTICEMAIL = "elasticemail"
    MAILGUN = "mailgun"
    MAILJET = "mailjet"
    MANAGED = "managed"
    POOL = "pool"
    POSTMARK = "postmark"
    RESEND = "resend"
    SENDGRID = "sendgrid"
    SES = "ses"
    SMTP = "smtp"
    SMTP2GO = "smtp2go"
    SPARKPOST = "sparkpost"

    def __str__(self) -> str:
        return str(self.value)
