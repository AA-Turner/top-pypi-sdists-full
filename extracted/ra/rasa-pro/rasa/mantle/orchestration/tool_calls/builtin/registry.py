"""Built-in tool definitions, in the order the model is offered them.

The cache order used when the tools are emitted is a separate sequence in
``llm.tool_emit``. This registry follows the order ``offered.py`` appends
them. The dispatcher looks handlers up by the same names.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Optional, Union

from rasa.mantle.llm.tool_names import (
    TOOL_ACTIVATE,
    TOOL_CANCEL,
    TOOL_CANNOT_HELP,
    TOOL_COMPLETE,
    TOOL_ENTER,
    TOOL_LISTEN,
    TOOL_RESOLVE_TOOL_CONFIRMATION,
    TOOL_SEARCH_KNOWLEDGE,
    TOOL_SET_MEMORY,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.definition import (
    ACTIVATE_TOOL,
    ENTER_TOOL,
)
from rasa.mantle.orchestration.tool_calls.builtin.activate.enter import EnterHandler
from rasa.mantle.orchestration.tool_calls.builtin.activate.handler import (
    ActivateHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.cancel.definition import CANCEL_TOOL
from rasa.mantle.orchestration.tool_calls.builtin.cancel.handler import CancelHandler
from rasa.mantle.orchestration.tool_calls.builtin.cannot_help.definition import (
    CANNOT_HELP_TOOL,
)
from rasa.mantle.orchestration.tool_calls.builtin.cannot_help.handler import (
    CannotHelpHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.complete.definition import (
    COMPLETE_TOOL,
)
from rasa.mantle.orchestration.tool_calls.builtin.complete.handler import (
    CompleteHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.definition import BuiltinTool
from rasa.mantle.orchestration.tool_calls.builtin.listen import (
    LISTEN_TOOL,
    ListenHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.resolve_definition import (
    RESOLVE_TOOL_CONFIRMATION_TOOL,
)
from rasa.mantle.orchestration.tool_calls.builtin.resolve_tool_confirmation import (
    ResolveToolConfirmationHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.search_knowledge.definition import (
    SEARCH_KNOWLEDGE_TOOL,
)
from rasa.mantle.orchestration.tool_calls.builtin.search_knowledge.handler import (
    SearchKnowledgeHandler,
)
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.definition import (
    SET_MEMORY_TOOL,
)
from rasa.mantle.orchestration.tool_calls.builtin.set_memory.dispatcher import (
    SetMemoryDispatcher,
)

# Offer order, not cache order. ``offered.py`` appends in this sequence;
# ``emit_litellm_tools`` then sorts for the cached prefix.
BUILTIN_TOOLS: tuple[BuiltinTool, ...] = (
    ACTIVATE_TOOL,
    ENTER_TOOL,
    SEARCH_KNOWLEDGE_TOOL,
    CANNOT_HELP_TOOL,
    RESOLVE_TOOL_CONFIRMATION_TOOL,
    LISTEN_TOOL,
    COMPLETE_TOOL,
    CANCEL_TOOL,
    SET_MEMORY_TOOL,
)

_TOOLS_BY_NAME: dict[str, BuiltinTool] = {tool.name: tool for tool in BUILTIN_TOOLS}

BuiltinHandler = Union[
    ListenHandler,
    EnterHandler,
    ActivateHandler,
    CompleteHandler,
    CancelHandler,
    SearchKnowledgeHandler,
    CannotHelpHandler,
    ResolveToolConfirmationHandler,
    SetMemoryDispatcher,
]


def builtin_tool(name: str) -> Optional[BuiltinTool]:
    """Return the definition for *name*, or ``None`` when it is not built-in."""
    return _TOOLS_BY_NAME.get(name)


class BuiltinHandlerRegistry:
    """Handlers for built-in tools, keyed by the names in ``BUILTIN_TOOLS``."""

    def __init__(
        self,
        *,
        listen: ListenHandler,
        enter: EnterHandler,
        activate: ActivateHandler,
        complete: CompleteHandler,
        cancel: CancelHandler,
        search_knowledge: SearchKnowledgeHandler,
        cannot_help: CannotHelpHandler,
        resolve_tool_confirmation: ResolveToolConfirmationHandler,
        set_memory: SetMemoryDispatcher,
    ) -> None:
        """Bind one handler to each offered built-in tool name."""
        self._handlers: Mapping[str, BuiltinHandler] = {
            TOOL_LISTEN: listen,
            TOOL_ENTER: enter,
            TOOL_ACTIVATE: activate,
            TOOL_COMPLETE: complete,
            TOOL_CANCEL: cancel,
            TOOL_SEARCH_KNOWLEDGE: search_knowledge,
            TOOL_CANNOT_HELP: cannot_help,
            TOOL_RESOLVE_TOOL_CONFIRMATION: resolve_tool_confirmation,
            TOOL_SET_MEMORY: set_memory,
        }

    def handler_for(self, tool_name: str) -> Optional[BuiltinHandler]:
        """Return the handler for *tool_name*, or ``None``."""
        return self._handlers.get(tool_name)
