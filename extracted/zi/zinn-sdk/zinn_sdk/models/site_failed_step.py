from enum import StrEnum


class SiteFailedStep(StrEnum):
    ACCOUNT = "account"
    ACTIVATE = "activate"
    BEGIN = "begin"
    BLUEPRINT = "blueprint"
    CDN = "cdn"
    DNS = "dns"
    PLACEMENT = "placement"
    VERIFY = "verify"

    def __str__(self) -> str:
        return str(self.value)
