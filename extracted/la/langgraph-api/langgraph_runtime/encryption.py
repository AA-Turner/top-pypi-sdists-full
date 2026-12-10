from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from langgraph_api.runtime.encryption import *  # noqa: F403
else:
    from langgraph_runtime import _alias

    _alias(__name__)
