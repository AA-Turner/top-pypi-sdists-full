from enum import StrEnum


class IntegrationHookCreateEvent(StrEnum):
    CAMPAIGN_REPLY = "campaign.reply"
    DEPLOY_DONE = "deploy.done"
    DEPLOY_FAILED = "deploy.failed"
    LEAD_CREATED = "lead.created"
    SITE_DOWN = "site.down"

    def __str__(self) -> str:
        return str(self.value)
