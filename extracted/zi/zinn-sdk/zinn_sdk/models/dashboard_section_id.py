from enum import StrEnum


class DashboardSectionId(StrEnum):
    ADS = "ads"
    AGENCY = "agency"
    AGENTS = "agents"
    AUTOPILOT = "autopilot"
    BOARDS = "boards"
    CAMPAIGNS = "campaigns"
    CHAT = "chat"
    DEPLOY = "deploy"
    DOMAINS = "domains"
    HOSTING = "hosting"
    SOCIAL = "social"
    UPTIME = "uptime"
    VISIBILITY = "visibility"

    def __str__(self) -> str:
        return str(self.value)
