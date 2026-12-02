from enum import StrEnum


class PublicCartItemKind(StrEnum):
    COMPUTE_SERVER = "compute_server"
    DOMAIN_REGISTER = "domain_register"
    EXTRA = "extra"
    HOSTING_PLAN = "hosting_plan"
    MARKETPLACE_PACKAGE = "marketplace_package"

    def __str__(self) -> str:
        return str(self.value)
