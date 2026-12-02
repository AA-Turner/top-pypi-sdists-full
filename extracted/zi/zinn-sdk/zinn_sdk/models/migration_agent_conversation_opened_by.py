from enum import StrEnum


class MigrationAgentConversationOpenedBy(StrEnum):
    AGENT = "agent"
    CUSTOMER = "customer"
    STAFF = "staff"

    def __str__(self) -> str:
        return str(self.value)
