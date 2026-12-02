from enum import StrEnum


class SeoOfferKey(StrEnum):
    BACKUPS = "backups"
    BUNDLE = "bundle"
    CDN = "cdn"
    CITATIONS = "citations"
    DOMAINS = "domains"
    EXPERTS = "experts"
    FOOTPRINT = "footprint"
    HOSTING = "hosting"
    LINKS = "links"
    MANAGED_AI = "managed_ai"
    REFERRAL = "referral"
    REPUTATION = "reputation"
    RESELLER_DATA = "reseller_data"
    SECURITY = "security"
    SERVICES = "services"
    UPDATE_GUARD = "update_guard"
    UPTIME = "uptime"
    VETTING = "vetting"
    WAYBACK = "wayback"

    def __str__(self) -> str:
        return str(self.value)
