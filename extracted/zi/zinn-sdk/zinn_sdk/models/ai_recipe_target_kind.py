from enum import StrEnum


class AiRecipeTargetKind(StrEnum):
    CMS_TARGETS = "cms_targets"
    NONE = "none"
    SITES = "sites"
    SITE_GROUP = "site_group"

    def __str__(self) -> str:
        return str(self.value)
