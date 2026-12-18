from enum import StrEnum


class LineKind(StrEnum):
    ADHOC_CHARGE = "adhoc_charge"
    AGED_DOMAIN = "aged_domain"
    AGED_DOMAIN_TRANSFER = "aged_domain_transfer"
    AI_USAGE = "ai_usage"
    BOARDS_PLAN = "boards_plan"
    COMPUTE_OVERAGE = "compute_overage"
    COMPUTE_SERVER = "compute_server"
    COMPUTE_USAGE = "compute_usage"
    DOMAIN_REGISTER = "domain_register"
    DOMAIN_RENEW = "domain_renew"
    DOMAIN_RESTORE = "domain_restore"
    DOMAIN_TRANSFER = "domain_transfer"
    DOMAIN_UPDATE_FEE = "domain_update_fee"
    EXTRA = "extra"
    HOSTING_ADDON = "hosting_addon"
    HOSTING_PLAN = "hosting_plan"
    LOCAL_PRESENCE_ADDON = "local_presence_addon"
    MANAGED_DATABASE = "managed_database"
    MARKETPLACE_PACKAGE = "marketplace_package"
    PRIVACY_ADDON = "privacy_addon"
    SEO_LOOKUP_PACK = "seo_lookup_pack"
    SETUP_FEE = "setup_fee"
    SSL_CERTIFICATE = "ssl_certificate"
    STORAGE_OVERAGE = "storage_overage"
    SUBSCRIPTION_DEBT = "subscription_debt"
    SUBSCRIPTION_EXTENSION = "subscription_extension"
    TRAFFIC_PACK = "traffic_pack"
    USAGE_OVERAGE = "usage_overage"
    WHOLESALE_STATEMENT = "wholesale_statement"

    def __str__(self) -> str:
        return str(self.value)
