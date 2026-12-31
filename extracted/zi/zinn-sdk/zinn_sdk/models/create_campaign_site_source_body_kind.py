from enum import StrEnum


class CreateCampaignSiteSourceBodyKind(StrEnum):
    CUSTOM_TABLE = "custom_table"
    FORM = "form"
    GOOGLE_SHEET = "google_sheet"
    SITE_FORMS = "site_forms"
    WOO_CUSTOMERS = "woo_customers"
    WP_USERS = "wp_users"

    def __str__(self) -> str:
        return str(self.value)
