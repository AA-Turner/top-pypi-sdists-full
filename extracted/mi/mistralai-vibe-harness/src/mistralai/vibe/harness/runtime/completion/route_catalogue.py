"""Ask the provider's catalogue about one completion route's model.

The profile package owns the fetchers, the process cache and the range checks; this
module picks the fetcher for a parsed completion config, reads its credential, and
turns a lookup into the snapshot a Session saves. Mistral and Anthropic routes have a
catalogue; the others skip it.
"""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass

import httpx

from ..http_pool import HttpTransportPool
from ..logging import get_logger
from .config import (
    DEFAULT_MISTRAL_SERVER_URL,
    AnthropicCompletionConfig,
    BedrockAnthropicCompletionConfig,
    CompletionConfig,
    GeminiCompletionConfig,
    MistralCompletionConfig,
    OllamaCompletionConfig,
    OpenAICompletionConfig,
    OpenAIResponsesCompletionConfig,
    VertexAnthropicCompletionConfig,
    _credential_for,
    _host_names_the_caller,
    first_set_env_value,
    mistral_api_key_env_vars,
    parse_completion_config,
)
from .credentials import (
    PerProviderCredentials,
    ProviderAuthRequired,
    ProviderCredentialProvider,
)
from .models import CompletionError, CompletionExecutionFailed, CompletionExecutionResult
from .profile import (
    CATALOGUE_TIMEOUT_SECONDS,
    PROCESS_CATALOGUE_CACHE,
    AnthropicCatalogueFetcher,
    CatalogueEntry,
    CatalogueFetcher,
    CompletionWarning,
    MistralCatalogueFetcher,
    NoCatalogueFetcher,
    catalogue_endpoint,
    credential_fingerprint,
    lookup_catalogue,
)
from .providers.host_credential import credential_headers
from .state import CompletionCatalogueSnapshot

logger = get_logger(__name__)

DEFAULT_ANTHROPIC_SERVER_URL = "https://api.anthropic.com"
_DEFAULT_OPENAI_SERVER_URL = "https://api.openai.com/v1"
_DEFAULT_OLLAMA_SERVER_URL = "http://localhost:11434"
_DEFAULT_GEMINI_SERVER_URL = "https://generativelanguage.googleapis.com"

type CatalogueFetcherFactory = Callable[
    [CompletionConfig, httpx.AsyncClient, Mapping[str, str] | None], CatalogueFetcher
]


def _env_catalogue_auth(
    config: CompletionConfig, http_headers: Mapping[str, str] | None
) -> tuple[str | None, dict[str, str]]:
    if isinstance(config, MistralCompletionConfig):
        headers = dict(http_headers or {})
        identified = _host_names_the_caller(headers)
        key = None if identified else first_set_env_value(*mistral_api_key_env_vars(config))
        return key, headers
    if isinstance(config, AnthropicCompletionConfig):
        return first_set_env_value(config.api_key_env_var), {}
    return None, {}


def _build_catalogue_fetcher(
    config: CompletionConfig,
    client: httpx.AsyncClient,
    api_key: str | None,
    headers: Mapping[str, str],
) -> CatalogueFetcher:
    if isinstance(config, MistralCompletionConfig):
        url = config.base_url or DEFAULT_MISTRAL_SERVER_URL
        return MistralCatalogueFetcher(client, url, api_key=api_key, headers=headers)
    if isinstance(config, AnthropicCompletionConfig):
        url = config.base_url or DEFAULT_ANTHROPIC_SERVER_URL
        return AnthropicCatalogueFetcher(client, url, api_key=api_key, headers=headers)
    return NoCatalogueFetcher()


def completion_catalogue_fetcher(
    config: CompletionConfig,
    client: httpx.AsyncClient,
    http_headers: Mapping[str, str] | None = None,
) -> CatalogueFetcher:
    """The catalogue fetcher for a route, with the same credential as its completions."""
    return _build_catalogue_fetcher(config, client, *_env_catalogue_auth(config, http_headers))


def no_completion_catalogue(
    config: CompletionConfig,
    client: httpx.AsyncClient,
    http_headers: Mapping[str, str] | None = None,
) -> CatalogueFetcher:
    """A factory for hosts and tests that never ask a catalogue."""
    return NoCatalogueFetcher()


# Hosts read this when no factory is given; tests replace it with
# `no_completion_catalogue` so they never reach the network.
default_catalogue_fetcher_factory: CatalogueFetcherFactory = completion_catalogue_fetcher


def catalogue_lookups_enabled() -> bool:
    """False when the process default is `no_completion_catalogue`.

    Workflow hosts check this before scheduling the catalogue activity, so a process
    without catalogues schedules nothing.
    """
    return default_catalogue_fetcher_factory is not no_completion_catalogue


def completion_catalogue_endpoint(config: CompletionConfig) -> str | None:
    """The route's catalogue endpoint, or `None` when its provider has none."""
    if isinstance(config, MistralCompletionConfig):
        return catalogue_endpoint(config.base_url or DEFAULT_MISTRAL_SERVER_URL)
    if isinstance(config, AnthropicCompletionConfig):
        return catalogue_endpoint(config.base_url or DEFAULT_ANTHROPIC_SERVER_URL)
    return None


def image_route_endpoint(config: CompletionConfig) -> str | None:
    """Normalized route endpoint for tracking refused image limits across all providers."""
    if (catalogue := completion_catalogue_endpoint(config)) is not None:
        return catalogue
    if isinstance(config, (OpenAICompletionConfig, OpenAIResponsesCompletionConfig)):
        return catalogue_endpoint(config.base_url or _DEFAULT_OPENAI_SERVER_URL)
    if isinstance(config, OllamaCompletionConfig):
        return catalogue_endpoint(config.base_url or _DEFAULT_OLLAMA_SERVER_URL)
    if isinstance(config, GeminiCompletionConfig):
        return catalogue_endpoint(config.base_url or _DEFAULT_GEMINI_SERVER_URL)
    if isinstance(config, BedrockAnthropicCompletionConfig):
        return (
            catalogue_endpoint(config.base_url) if config.base_url else f"bedrock:{config.region}"
        )
    if isinstance(config, VertexAnthropicCompletionConfig):
        return (
            catalogue_endpoint(config.base_url)
            if config.base_url
            else f"vertex:{config.project_id}:{config.region}"
        )
    return None


def same_catalogue_answer(first: CompletionConfig, second: CompletionConfig) -> bool:
    """Whether the catalogue answers both routes the same: same provider, model, endpoint and
    credential.

    The process cache keys catalogue answers by endpoint, credential and model, so a
    snapshot one route saved answers for the other only when all three match; the
    credential is compared by the API key variable each route reads. Each provider reads
    its catalogue in its own format, so routes of different providers never share one.
    """
    endpoint = image_route_endpoint(first)
    return (
        endpoint is not None
        and type(first) is type(second)
        and first.model == second.model
        and endpoint == image_route_endpoint(second)
        and _catalogue_key_env_var(first) == _catalogue_key_env_var(second)
    )


def _catalogue_key_env_var(config: CompletionConfig) -> str | None:
    if isinstance(config, MistralCompletionConfig):
        return config.resolved_api_key_env_var
    if isinstance(config, AnthropicCompletionConfig):
        return config.api_key_env_var
    return None


@dataclass(frozen=True, slots=True)
class CompletionCatalogueResult:
    """One route's catalogue snapshot (if a catalogue was asked) and its warnings."""

    snapshot: CompletionCatalogueSnapshot | None
    warnings: tuple[CompletionWarning, ...] = ()


def reusable_snapshot(
    config: CompletionConfig, saved: CompletionCatalogueSnapshot | None
) -> CompletionCatalogueSnapshot | None:
    """Return the saved snapshot when it answers for this route's model and endpoint."""
    if saved is None:
        return None
    if saved.model != config.model or saved.endpoint != image_route_endpoint(config):
        return None
    return saved


async def _resolve_catalogue_auth(
    config: CompletionConfig,
    http_headers: Mapping[str, str] | None,
    credentials: ProviderCredentialProvider | PerProviderCredentials | None,
    *,
    credential_timeout_seconds: float = CATALOGUE_TIMEOUT_SECONDS,
) -> tuple[str | None, dict[str, str]] | None:
    if not isinstance(config, (MistralCompletionConfig, AnthropicCompletionConfig)):
        return None
    try:
        provider = _credential_for(config, credentials)
    except CompletionError:
        return None
    if provider is None:
        return _env_catalogue_auth(config, http_headers)
    try:
        async with asyncio.timeout(credential_timeout_seconds):
            resolved = await provider.resolve()
    except Exception as error:
        # Host code: its error can carry a secret, so only its type is logged.
        logger.warning("catalogue_credential_resolution_failed", error_type=type(error).__name__)
        return None
    if isinstance(resolved, ProviderAuthRequired):
        return None
    is_mistral = isinstance(config, MistralCompletionConfig)
    return None, credential_headers(
        resolved,
        lambda token: {"Authorization": f"Bearer {token}"} if is_mistral else {"x-api-key": token},
    )


async def lookup_completion_catalogue(
    config: CompletionConfig,
    *,
    http_headers: Mapping[str, str] | None = None,
    fetcher_factory: CatalogueFetcherFactory | None = None,
    http_transport_pool: HttpTransportPool | None = None,
    credentials: ProviderCredentialProvider | PerProviderCredentials | None = None,
    credential_timeout_seconds: float = CATALOGUE_TIMEOUT_SECONDS,
) -> CompletionCatalogueResult:
    """Ask the route's catalogue once per process; never raises for the catalogue."""
    factory = fetcher_factory if fetcher_factory is not None else default_catalogue_fetcher_factory
    if factory is no_completion_catalogue:
        return CompletionCatalogueResult(_process_refused_snapshot(config))
    auth: tuple[str | None, Mapping[str, str]] | None = None
    if factory is completion_catalogue_fetcher:
        endpoint = completion_catalogue_endpoint(config)
        if not endpoint:
            return CompletionCatalogueResult(_process_refused_snapshot(config))
        if (
            auth := await _resolve_catalogue_auth(
                config,
                http_headers,
                credentials,
                credential_timeout_seconds=credential_timeout_seconds,
            )
        ) is None:
            return CompletionCatalogueResult(_process_refused_snapshot(config))
        if (
            cached := PROCESS_CATALOGUE_CACHE.peek(
                endpoint, config.model, credential_fingerprint(*auth)
            )
        ) is not None:
            return CompletionCatalogueResult(
                _held_to_refused_limit(
                    CompletionCatalogueSnapshot.of(cached.endpoint, cached.model, cached.entry)
                ),
            )
    client_cm = (
        http_transport_pool.borrow_client(pool_class="catalogue")
        if http_transport_pool is not None
        else httpx.AsyncClient()
    )
    async with client_cm as client:
        fetcher = (
            _build_catalogue_fetcher(config, client, *auth)  # type: ignore[arg-type]
            if auth is not None
            else factory(config, client, http_headers)  # type: ignore[arg-type]
        )
        if not fetcher.endpoint:
            return CompletionCatalogueResult(_process_refused_snapshot(config))
        lookup = await lookup_catalogue(fetcher, config.model)
    return CompletionCatalogueResult(
        _held_to_refused_limit(
            CompletionCatalogueSnapshot.of(lookup.endpoint, lookup.model, lookup.entry)
        ),
        lookup.warnings,
    )


def _process_refused_snapshot(
    config: CompletionConfig,
) -> CompletionCatalogueSnapshot | None:
    """Return a refusal-only snapshot when this process already recorded a refused limit."""
    endpoint = image_route_endpoint(config)
    if not endpoint:
        return None
    refused = PROCESS_CATALOGUE_CACHE.refused_image_limit(endpoint, config.model)
    if refused is None:
        return None
    return CompletionCatalogueSnapshot.refusal(endpoint, config.model, refused)


def _held_to_refused_limit(snapshot: CompletionCatalogueSnapshot) -> CompletionCatalogueSnapshot:
    """``snapshot`` with the image limit a refusal named in this process, if one did.

    A lookup reads the table here, in the process that asks the catalogue: a Workflow
    Host's lookup is an activity, so the Workflow reads the value from its result.
    """
    refused = PROCESS_CATALOGUE_CACHE.refused_image_limit(snapshot.endpoint, snapshot.model)
    if refused is None:
        return snapshot
    return snapshot.model_copy(update={"refused_max_images": refused})


def refused_image_limit(purpose: str, outcome: CompletionExecutionResult) -> int | None:
    """The image limit a refusal named, when ``outcome`` refused an agent request.

    Only the agent's request counts: a compaction request can go to another route,
    whose limit is not the agent's.
    """
    if purpose != "agent" or not isinstance(outcome, CompletionExecutionFailed):
        return None
    return outcome.failure.image_limit


def record_refused_image_limit(config: CompletionConfig, limit: int) -> None:
    """Record in this process that ``config``'s route refused a request at ``limit`` images.

    Later lookups of the route's model hold their snapshot to it, so a new Session in
    this process opens at most at ``limit`` (``lookup_completion_catalogue``). Durable
    Workflow hosts skip the catalogue activity for providers without a catalogue
    endpoint (avoiding an extra activity on every OpenAI Session open), so new Workflow
    Sessions on those routes learn the limit on their first refused Turn while resumed
    and refreshed Sessions keep their saved snapshot.
    """
    endpoint = image_route_endpoint(config)
    if endpoint:
        PROCESS_CATALOGUE_CACHE.record_refused_image_limit(endpoint, config.model, limit)


def compaction_shares_image_route(
    agent: CompletionConfig, compaction: CompletionConfig | None
) -> bool:
    """Whether a separate compaction model is the agent's model on the agent's route.

    An image limit the agent's route refused at then holds that compaction model too.
    """
    if compaction is None:
        return False
    endpoint = image_route_endpoint(agent)
    return (
        bool(endpoint)
        and type(compaction) is type(agent)
        and compaction.model == agent.model
        and image_route_endpoint(compaction) == endpoint
    )


@dataclass(frozen=True, slots=True)
class CompactionRoute:
    """The completion route of compaction calls, when it is not the agent's."""

    config: CompletionConfig
    catalogue: CompletionCatalogueSnapshot | None = None

    def catalogue_entry(self) -> CatalogueEntry | None:
        """The catalogue's entry for the model, when the Host fetched one."""
        return self.catalogue.entry() if self.catalogue is not None else None


# The agent route's catalogue snapshot, and the compaction route with its own.
type RouteCatalogues = tuple[CompletionCatalogueSnapshot | None, CompactionRoute | None]


type CatalogueSnapshotLookup = Callable[
    [CompletionConfig], Awaitable[CompletionCatalogueSnapshot | None]
]


async def resolve_completion_catalogues(
    agent_completion: CompletionConfig,
    saved_catalogue: CompletionCatalogueSnapshot | None,
    compaction_completion: Mapping[str, object] | None,
    catalogue_snapshot: CatalogueSnapshotLookup,
) -> RouteCatalogues:
    """The agent route's catalogue snapshot, and the separate compaction route, if any.

    ``catalogue_snapshot`` is the Host's catalogue lookup. ``saved_catalogue``, when it
    answers for the agent's model, keeps its facts except the image limit, which the
    lookup reads again (`_agent_catalogue`). A compaction model the catalogue answers
    the same way as the agent's takes the agent's snapshot. Another one is looked up at
    the same time as the agent's, so a Host whose lookup is an activity waits for one
    round trip, not two.
    """
    if compaction_completion is None:
        return await _agent_catalogue(agent_completion, saved_catalogue, catalogue_snapshot), None
    compaction = parse_completion_config(compaction_completion)
    agent = _agent_catalogue(agent_completion, saved_catalogue, catalogue_snapshot)
    if same_catalogue_answer(compaction, agent_completion):
        catalogue = await agent
        return catalogue, CompactionRoute(compaction, catalogue)
    catalogue, compaction_catalogue = await asyncio.gather(agent, catalogue_snapshot(compaction))
    return catalogue, CompactionRoute(compaction, compaction_catalogue)


async def _agent_catalogue(
    config: CompletionConfig,
    saved: CompletionCatalogueSnapshot | None,
    catalogue_snapshot: CatalogueSnapshotLookup,
) -> CompletionCatalogueSnapshot | None:
    """The catalogue's answer now, or ``saved`` with the image limit of that answer.

    A restored Session keeps the facts it opened with, so its requests do not change
    shape. The image limit is asked for again, as at an open: a limit the server changed
    since applies. A lookup without a usable answer (it failed, or the card is empty)
    keeps the saved limit. A limit a refusal named stays apart from the card's
    (``refused_max_images``) and holds the Session's limit, whatever the card says now:
    the lower of the saved one and the one this process recorded since.
    """
    current = await catalogue_snapshot(config)
    reused = reusable_snapshot(config, saved)
    if reused is None:
        return current
    if current is None:
        return reused
    refused = [
        limit
        for limit in (reused.refused_max_images, current.refused_max_images)
        if limit is not None
    ]
    refused_limit = min(refused) if refused else None
    if reused.refusal_only and current.entry() != CatalogueEntry():
        return current.model_copy(update={"refused_max_images": refused_limit})
    update: dict[str, object] = {"refused_max_images": refused_limit}
    if current.entry() != CatalogueEntry():
        update["max_images"] = current.max_images
    return reused.model_copy(update=update)


__all__ = [
    "DEFAULT_ANTHROPIC_SERVER_URL",
    "DEFAULT_MISTRAL_SERVER_URL",
    "CatalogueFetcherFactory",
    "CompactionRoute",
    "CompletionCatalogueResult",
    "RouteCatalogues",
    "catalogue_lookups_enabled",
    "compaction_shares_image_route",
    "completion_catalogue_endpoint",
    "completion_catalogue_fetcher",
    "image_route_endpoint",
    "lookup_completion_catalogue",
    "record_refused_image_limit",
    "refused_image_limit",
    "no_completion_catalogue",
    "resolve_completion_catalogues",
    "reusable_snapshot",
    "same_catalogue_answer",
]
