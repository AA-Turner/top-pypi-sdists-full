from enum import StrEnum


class CertificateProductCategory(StrEnum):
    DOMAIN_VALIDATION = "domain_validation"
    EXTENDED_VALIDATION = "extended_validation"
    MULTI_DOMAIN = "multi_domain"
    ORGANIZATION_VALIDATION = "organization_validation"
    WILDCARD = "wildcard"

    def __str__(self) -> str:
        return str(self.value)
