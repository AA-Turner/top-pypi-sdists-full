from enum import StrEnum


class TrialMilestoneKind(StrEnum):
    ASSISTANT_CHAT = "assistant_chat"
    DOMAIN_BOUGHT = "domain_bought"
    DOMAIN_POINTED = "domain_pointed"
    LAST_SEEN = "last_seen"
    LIVE_CHAT = "live_chat"
    PLUGIN_INSTALLED = "plugin_installed"
    SIGNED_IN = "signed_in"
    SIGNED_UP = "signed_up"
    SITE_ADDED = "site_added"
    SITE_LIVE = "site_live"
    SITE_LIVE_OWN_DOMAIN = "site_live_own_domain"
    TEAM_INVITED = "team_invited"
    TICKET_OPENED = "ticket_opened"
    TRIAL_STARTED = "trial_started"

    def __str__(self) -> str:
        return str(self.value)
