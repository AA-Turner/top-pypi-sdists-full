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
    CompletionConfig,
    MistralCompletionConfig,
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
from .models import CompletionError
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


def same_catalogue_answer(first: CompletionConfig, second: CompletionConfig) -> bool:
    """Whether the catalogue answers both routes the same: same provider, model, endpoint and
    credential.

    The process cache keys catalogue answers by endpoint, credential and model, so a
    snapshot one route saved answers for the other only when all three match; the
    credential is compared by the API key variable each route reads. Each provider reads
    its catalogue in its own format, so routes of different providers never share one.
    """
    return (
        type(first) is type(second)
        and first.model == second.model
        and completion_catalogue_endpoint(first) == completion_catalogue_endpoint(second)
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
    if saved.model != config.model or saved.endpoint != completion_catalogue_endpoint(config):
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
        return CompletionCatalogueResult(None)
    auth: tuple[str | None, Mapping[str, str]] | None = None
    if factory is completion_catalogue_fetcher:
        endpoint = completion_catalogue_endpoint(config)
        if not endpoint:
            return CompletionCatalogueResult(None)
        if (
            auth := await _resolve_catalogue_auth(
                config,
                http_headers,
                credentials,
                credential_timeout_seconds=credential_timeout_seconds,
            )
        ) is None:
            return CompletionCatalogueResult(None)
        if (
            cached := PROCESS_CATALOGUE_CACHE.peek(
                endpoint, config.model, credential_fingerprint(*auth)
            )
        ) is not None:
            return CompletionCatalogueResult(
                CompletionCatalogueSnapshot.of(cached.endpoint, cached.model, cached.entry),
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
            return CompletionCatalogueResult(None)
        lookup = await lookup_catalogue(fetcher, config.model)
    return CompletionCatalogueResult(
        CompletionCatalogueSnapshot.of(lookup.endpoint, lookup.model, lookup.entry),
        lookup.warnings,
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
    shape. The image limit is asked for again: a limit the server lowered since would
    refuse every turn. The process cache answers a model it already looked up, so a
    long-lived process sees a new limit only after it restarts. With no answer now,
    the limit falls to the next layer, as at an open.
    """
    current = await catalogue_snapshot(config)
    reused = reusable_snapshot(config, saved)
    if reused is None:
        return current
    max_images = None
    if current is not None:
        max_images = current.max_images
    return reused.model_copy(update={"max_images": max_images})


__all__ = [
    "DEFAULT_ANTHROPIC_SERVER_URL",
    "DEFAULT_MISTRAL_SERVER_URL",
    "CatalogueFetcherFactory",
    "CompactionRoute",
    "CompletionCatalogueResult",
    "RouteCatalogues",
    "catalogue_lookups_enabled",
    "completion_catalogue_endpoint",
    "completion_catalogue_fetcher",
    "lookup_completion_catalogue",
    "no_completion_catalogue",
    "resolve_completion_catalogues",
    "reusable_snapshot",
    "same_catalogue_answer",
]
