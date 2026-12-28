"""What a GPU machine is called, for the SDK, the CLI and the MCP. Front door."""

from .machine_name import get_machine_name

__all__ = ["get_machine_name"]
