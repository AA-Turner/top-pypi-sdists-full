from enum import Enum


class FlowModuleValue2Type9ToolsItemValueType1ToolType(str, Enum):
    MCP = "mcp"

    def __str__(self) -> str:
        return str(self.value)
