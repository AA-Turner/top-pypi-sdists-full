from enum import StrEnum


class CampaignSiteSourceCandidateKind(StrEnum):
    CUSTOM_TABLE = "custom_table"
    FORM = "form"
    WOO_CUSTOMERS = "woo_customers"
    WP_USERS = "wp_users"

    def __str__(self) -> str:
        return str(self.value)
