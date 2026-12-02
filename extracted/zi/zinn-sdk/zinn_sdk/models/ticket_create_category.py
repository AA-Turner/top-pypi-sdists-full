from enum import StrEnum


class TicketCreateCategory(StrEnum):
    ABUSE = "abuse"
    AGED_DOMAIN = "aged_domain"
    AGENTS = "agents"
    BILLING = "billing"
    BOARDS = "boards"
    CAMPAIGNS = "campaigns"
    DATABASE = "database"
    DOMAIN = "domain"
    EMAIL = "email"
    LEGAL = "legal"
    LMS = "lms"
    MARKETPLACE = "marketplace"
    MIGRATION = "migration"
    OTHER = "other"
    PLUGIN = "plugin"
    RESELLING = "reselling"
    SEO = "seo"
    SERVER = "server"
    SITE = "site"
    VALUE_0 = ""
    ZINN_ADS = "zinn_ads"

    def __str__(self) -> str:
        return str(self.value)
