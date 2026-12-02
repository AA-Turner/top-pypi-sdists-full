from enum import StrEnum


class CreateSiteSubdomainBodyStackType(StrEnum):
    PHP = "php"
    STATIC = "static"
    WOOCOMMERCE = "woocommerce"
    WORDPRESS = "wordpress"

    def __str__(self) -> str:
        return str(self.value)
