from enum import StrEnum


class SiteSource(StrEnum):
    BLUEPRINT = "blueprint"
    MIGRATE = "migrate"
    SITE_BLUEPRINT = "site_blueprint"
    WAYBACK = "wayback"

    def __str__(self) -> str:
        return str(self.value)
