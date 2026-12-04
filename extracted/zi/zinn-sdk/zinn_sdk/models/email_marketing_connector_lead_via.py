from enum import StrEnum


class EmailMarketingConnectorLeadVia(StrEnum):
    JOOMLA = "joomla"
    MOODLE = "moodle"
    NEXTJS = "nextjs"
    NODE = "node"
    SNIPPET = "snippet"
    WEBHOOK = "webhook"

    def __str__(self) -> str:
        return str(self.value)
