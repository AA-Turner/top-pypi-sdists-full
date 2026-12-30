# Python internals
from enum import StrEnum


class TExposeSpecInterfaceType0(StrEnum):
    GUI = "gui"
    MCP = "mcp"
    REST_API = "rest_api"

    def __str__(self) -> str:
        return str(self.value)
