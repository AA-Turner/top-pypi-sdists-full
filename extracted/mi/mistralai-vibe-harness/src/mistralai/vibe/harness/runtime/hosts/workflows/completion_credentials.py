"""Who a Workflow-hosted request to a completion route acts as.

One rule for every request a Session sends to its model route, the completion and the model
catalogue lookup alike: a run on behalf of a user acts as that user, as a connector at
run_as="auto" does. The Host's own headers, another vendor's key, and an endpoint the agent's
author chose keep their credential.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from mistralai.workflows.core.auth import get_token_provider

from ...completion.config import (
    CompletionConfig,
    MistralCompletionConfig,
    _host_names_the_caller,
    accepts_mistral_api_key,
    first_set_env_value,
    mistral_api_key_env_vars,
)
from .executor_identity import (
    accepts_identity_token,
    runs_on_behalf_of_a_user,
    session_user_authorization,
)


@dataclass(frozen=True)
class CompletionCredentials:
    """How one request authenticates: Host headers, and the Session user's credential if any."""

    http_headers: dict[str, str]
    # Awaited for each request, so a retry after the JWT expires gets a fresh one from the
    # shared hook. None keeps the Host headers or the worker's own credential.
    authorization: Callable[[], Awaitable[str]] | None = None

    async def request_headers(self) -> dict[str, str]:
        """The headers of one request, for a caller that sends a single one."""

        if self.authorization is None:
            return dict(self.http_headers)
        return {**self.http_headers, "Authorization": await self.authorization()}


def completion_credentials(
    config: CompletionConfig,
    http_headers: dict[str, str] | None,
) -> CompletionCredentials:
    """Choose who a request to `config`'s route acts as.

    Identity headers or an `Authorization` header from the Host already name the caller, and
    another vendor bills the key it issued: those keep their credential. Otherwise a run on
    behalf of a user acts as that user, which outranks any key the worker holds, unless the
    route is an endpoint that must not receive the user's JWT. With no key set, the worker's
    own credential goes only where `MISTRAL_API_KEY` may, or to the Workflows API's origin.
    """

    request_headers = dict(http_headers or {})
    if not isinstance(config, MistralCompletionConfig):
        return CompletionCredentials(request_headers)
    if any(name.lower() == "authorization" for name in request_headers):
        return CompletionCredentials(request_headers)
    if (
        not _host_names_the_caller(request_headers)
        and runs_on_behalf_of_a_user()
        and accepts_identity_token(config.base_url)
    ):
        return CompletionCredentials(request_headers, authorization=session_user_authorization)
    if first_set_env_value(*mistral_api_key_env_vars(config)) is not None:
        return CompletionCredentials(request_headers)
    if not (accepts_mistral_api_key(config) or accepts_identity_token(config.base_url)):
        # The worker's credential is a Mistral one, for the Workflows API that issued it: it goes
        # only where `MISTRAL_API_KEY` may, or to that API's origin. The provider then fails
        # with the error that names the config's own variable.
        return CompletionCredentials(request_headers)
    token_provider = get_token_provider()
    if token_provider is not None:
        request_headers["Authorization"] = f"Bearer {token_provider.get_token()}"
    return CompletionCredentials(request_headers)


__all__ = ["CompletionCredentials", "completion_credentials"]
