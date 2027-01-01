"""The client of the ai module, which composes its resources."""

from action_platform.remote.resources.ai.ai import AiAPI
from action_platform.remote.resources.ai.ai_fix import AiFixAPI


class AiClient(
    AiAPI,
    AiFixAPI,
):
    """Every resource of the ai module in one client."""
