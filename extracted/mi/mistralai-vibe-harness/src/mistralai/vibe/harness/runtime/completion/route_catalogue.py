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
from .config import (
    DEFAULT_MISTRAL_SERVER_URL,
    AnthropicCompletionConfig,
    CompletionConfig,
    MistralCompletionConfig,
    _host_names_the_caller,
    first_set_env_value,
    mistral_api_key_env_vars,
    parse_completion_config,
)
from .profile import (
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
from .state import CompletionCatalogueSnapshot

DEFAULT_ANTHROPIC_SERVER_URL = "https://api.anthropic.com"

type CatalogueFetcherFactory = Callable[
    [CompletionConfig, httpx.AsyncClient, Mapping[str, str] | None], CatalogueFetcher
]


def completion_catalogue_fetcher(
    config: CompletionConfig,
    client: httpx.AsyncClient,
    http_headers: Mapping[str, str] | None = None,
) -> CatalogueFetcher:
    """The catalogue fetcher for a route, with the same credential as its completions."""
    if isinstance(config, MistralCompletionConfig):
        headers = dict(http_headers or {})
        identified = _host_names_the_caller(headers)
        return MistralCatalogueFetcher(
            client,
            config.base_url or DEFAULT_MISTRAL_SERVER_URL,
            api_key=None if identified else first_set_env_value(*mistral_api_key_env_vars(config)),
            headers=headers,
        )
    if isinstance(config, AnthropicCompletionConfig):
        return AnthropicCatalogueFetcher(
            client,
            config.base_url or DEFAULT_ANTHROPIC_SERVER_URL,
            api_key=first_set_env_value(config.api_key_env_var),
        )
    return NoCatalogueFetcher()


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


def _catalogue_credential_fingerprint(
    config: CompletionConfig, http_headers: Mapping[str, str] | None
) -> str:
    if isinstance(config, MistralCompletionConfig):
        headers = dict(http_headers or {})
        identified = _host_names_the_caller(headers)
        api_key = None if identified else first_set_env_value(*mistral_api_key_env_vars(config))
        return credential_fingerprint(api_key, headers)
    if isinstance(config, AnthropicCompletionConfig):
        return credential_fingerprint(first_set_env_value(config.api_key_env_var), {})
    return ""


async def lookup_completion_catalogue(
    config: CompletionConfig,
    *,
    http_headers: Mapping[str, str] | None = None,
    fetcher_factory: CatalogueFetcherFactory | None = None,
    http_transport_pool: HttpTransportPool | None = None,
) -> CompletionCatalogueResult:
    """Ask the route's catalogue once per process; never raises for the catalogue."""
    factory = fetcher_factory if fetcher_factory is not None else default_catalogue_fetcher_factory
    if factory is no_completion_catalogue:
        return CompletionCatalogueResult(None)
    if factory is completion_catalogue_fetcher:
        endpoint = completion_catalogue_endpoint(config)
        if not endpoint:
            return CompletionCatalogueResult(None)
        credential = _catalogue_credential_fingerprint(config, http_headers)
        if (cached := PROCESS_CATALOGUE_CACHE.peek(endpoint, config.model, credential)) is not None:
            return CompletionCatalogueResult(
                CompletionCatalogueSnapshot.of(cached.endpoint, cached.model, cached.entry),
                (),
            )
        if http_transport_pool is not None:
            async with http_transport_pool.borrow_client(pool_class="catalogue") as pooled_client:
                fetcher = factory(config, pooled_client, http_headers)  # type: ignore[arg-type]
                if not fetcher.endpoint:
                    return CompletionCatalogueResult(None)
                lookup = await lookup_catalogue(fetcher, config.model)
            return CompletionCatalogueResult(
                CompletionCatalogueSnapshot.of(lookup.endpoint, lookup.model, lookup.entry),
                lookup.warnings,
            )
    async with httpx.AsyncClient() as client:
        fetcher = factory(config, client, http_headers)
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


type CatalogueSnapshotLookup = Callable[
    [CompletionConfig], Awaitable[CompletionCatalogueSnapshot | None]
]


async def resolve_completion_catalogues(
    agent_completion: CompletionConfig,
    saved_catalogue: CompletionCatalogueSnapshot | None,
    compaction_completion: Mapping[str, object] | None,
    catalogue_snapshot: CatalogueSnapshotLookup,
) -> tuple[CompletionCatalogueSnapshot | None, CompactionRoute | None]:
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
    "catalogue_lookups_enabled",
    "completion_catalogue_endpoint",
    "completion_catalogue_fetcher",
    "lookup_completion_catalogue",
    "no_completion_catalogue",
    "resolve_completion_catalogues",
    "reusable_snapshot",
    "same_catalogue_answer",
]
