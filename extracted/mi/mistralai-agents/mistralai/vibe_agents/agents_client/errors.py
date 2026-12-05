from mistralai.vibe_agents._http import APIResponseError


class AgentsAPIError(APIResponseError):
    """The Agents API answered with an error status."""

    api_name = "Agents API"


__all__ = ["AgentsAPIError"]
