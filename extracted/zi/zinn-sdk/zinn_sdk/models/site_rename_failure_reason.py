from enum import StrEnum


class SiteRenameFailureReason(StrEnum):
    ACCOUNT_ON_HOLD = "account_on_hold"
    CERTIFICATE_NOT_ISSUED = "certificate_not_issued"
    DNS_NEVER_POINTED = "dns_never_pointed"
    DOMAIN_ENDING_NOT_REAL = "domain_ending_not_real"
    DOMAIN_IN_OTHER_DNS_ACCOUNT = "domain_in_other_dns_account"
    DOMAIN_IN_USE = "domain_in_use"
    OUR_SIDE = "our_side"

    def __str__(self) -> str:
        return str(self.value)
