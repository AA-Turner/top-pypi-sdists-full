from enum import StrEnum


class SeoConnectionUpdateScopesItem(StrEnum):
    SEO_NOTICES = "seo.notices"
    SEO_READ = "seo.read"
    SEO_RUN = "seo.run"
    SEO_SPEND = "seo.spend"

    def __str__(self) -> str:
        return str(self.value)
