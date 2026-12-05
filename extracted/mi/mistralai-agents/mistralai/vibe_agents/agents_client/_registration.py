"""Private Agent registration operation shared by authenticated clients."""

from collections.abc import Collection
from http import HTTPMethod

from mistralai.vibe_agents._http import _InternalHTTPClient
from mistralai.vibe_agents.agents_client.api_models import (
    AgentConfigurationRequest,
    RegisterAgentRequest,
    RegisterAgentResponse,
)
from mistralai.vibe_agents.agents_client.errors import AgentsAPIError
from mistralai.vibe_agents.agents_client.must_understand import (
    agent_settings_request,
    must_understand_request,
    warn_about_ignored_settings,
)
from mistralai.vibe_agents.session_workflow.agent_settings import AgentSettings

# A registration without configuration is an idempotent upsert, so any gateway status or transport
# error is safe to send again. One with configuration stores a new snapshot each time it reaches the
# service. A 502, a 504, a client timeout, or a reset after the request was forwarded can follow a
# commit, so none of those is sent again. Only a 503, which the mesh returns for a reset upstream
# connection before the request reaches the service, is safe to send again, along with a transport
# error raised before the request is sent.
_REGISTER_RETRIES = 3
_REGISTER_RETRY_STATUS_CODES = frozenset({502, 503, 504})
_REGISTER_WITH_CONFIGURATION_RETRY_STATUS_CODES = frozenset({503})
_CONFIGURATION_FIELDS = tuple(AgentConfigurationRequest.model_fields)


async def _register_agent(
    client: _InternalHTTPClient,
    body: RegisterAgentRequest,
    *,
    allow_unsupported_settings: Collection[str] = (),
    agent_settings: AgentSettings | None = None,
) -> RegisterAgentResponse:
    """Register one self-hosted Agent binding.

    The service returns the existing Agent with status 201 for an identical
    restart. A 409 means that the name has another Workflow or deployment
    binding and must remain an error. Without a deployment name, the service
    chooses one and returns it.
    """

    declares_configuration = agent_settings is not None or any(getattr(body, field) for field in _CONFIGURATION_FIELDS)
    if agent_settings is None:
        payload, headers = must_understand_request(body, allow_unsupported=allow_unsupported_settings)
    else:
        payload, headers = agent_settings_request(body, agent_settings, allow_unsupported=allow_unsupported_settings)
    response = await client.make_request(
        HTTPMethod.POST,
        "/agents/register",
        json=payload,
        headers=headers,
        retries=_REGISTER_RETRIES,
        retries_codes=(
            _REGISTER_WITH_CONFIGURATION_RETRY_STATUS_CODES if declares_configuration else _REGISTER_RETRY_STATUS_CODES
        ),
        # make_request retries every TransportError while retries is non-zero, including a read timeout
        # after the service committed. A configuration register must not send that request again.
        only_retry_unsent_transport_errors=declares_configuration,
    )
    await AgentsAPIError.raise_for_status(response)
    # A registered agent runs on the operator's own worker, from its code.
    warn_about_ignored_settings(response, agent_has_code=True)
    return RegisterAgentResponse.model_validate(response.json())


__all__: list[str] = []
