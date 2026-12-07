from enum import StrEnum


class CampaignWebhookWriteEventsItem(StrEnum):
    CAMPAIGN_SENT = "campaign.sent"
    CONTACT_SUBSCRIBED = "contact.subscribed"
    CONTACT_UNSUBSCRIBED = "contact.unsubscribed"
    EMAIL_BOUNCED = "email.bounced"
    EMAIL_COMPLAINED = "email.complained"

    def __str__(self) -> str:
        return str(self.value)
