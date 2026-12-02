from enum import StrEnum


class BoardAutomationTriggerSource(StrEnum):
    AUTOMATION = "automation"
    GITHUB = "github"
    HUMAN = "human"
    INBOUND_WEBHOOK = "inbound_webhook"
    PLATFORM_EVENT = "platform_event"
    SCHEDULE = "schedule"

    def __str__(self) -> str:
        return str(self.value)
