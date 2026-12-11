from enum import StrEnum


class SeoAutopilotAccessPlatformRole(StrEnum):
    MANAGER = "manager"
    PAGE_ADMIN = "page_admin"
    PARTNER = "partner"
    TEAM_MEMBER = "team_member"

    def __str__(self) -> str:
        return str(self.value)
