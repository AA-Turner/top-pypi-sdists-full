from enum import StrEnum


class SaveOwnFreelancerProfileBodyProjectTypesItem(StrEnum):
    AI_AUTOMATION = "ai_automation"
    GUEST_POSTS = "guest_posts"
    LINK_BUILDING = "link_building"
    SEO_SERVICES = "seo_services"
    WEB_DEVELOPMENT = "web_development"

    def __str__(self) -> str:
        return str(self.value)
