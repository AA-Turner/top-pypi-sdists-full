from enum import StrEnum


class EmailMarketingConnectServerLeadXZinnSource(StrEnum):
    JOOMLA = "joomla"
    MOODLE = "moodle"
    NEXTJS = "nextjs"
    NODE = "node"

    def __str__(self) -> str:
        return str(self.value)
