from enum import StrEnum


class SellableLineKind(StrEnum):
    AGED_DOMAIN = "aged_domain"
    AGED_DOMAIN_TRANSFER = "aged_domain_transfer"
    BOARDS_PLAN = "boards_plan"
    COMPUTE_SERVER = "compute_server"
    DOMAIN_REGISTER = "domain_register"
    DOMAIN_RENEW = "domain_renew"
    DOMAIN_RESTORE = "domain_restore"
    DOMAIN_TRANSFER = "domain_transfer"
    DOMAIN_UPDATE_FEE = "domain_update_fee"
    EXTRA = "extra"
    HOSTING_PLAN = "hosting_plan"
    LOCAL_PRESENCE_ADDON = "local_presence_addon"
    MANAGED_DATABASE = "managed_database"
    MARKETPLACE_PACKAGE = "marketplace_package"
    PRIVACY_ADDON = "privacy_addon"

    def __str__(self) -> str:
        return str(self.value)
