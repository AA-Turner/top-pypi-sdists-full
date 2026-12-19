from enum import StrEnum


class ResellerExtraGroupWriteGroup(StrEnum):
    SEO_DATA = "seo_data"
    SEO_SERVICES = "seo_services"

    def __str__(self) -> str:
        return str(self.value)
