from enum import StrEnum


class AdminOfferSignal(StrEnum):
    AI_UNUSED_30D = "ai_unused_30d"
    ALWAYS = "always"
    BACKUPS_UPGRADEABLE = "backups_upgradeable"
    NEAR_PLAN_LIMIT = "near_plan_limit"
    NO_CDN = "no_cdn"
    NO_GIT_DEPLOYS = "no_git_deploys"
    NO_INDEXING_CHECKS = "no_indexing_checks"
    NO_SEO_DATA = "no_seo_data"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
