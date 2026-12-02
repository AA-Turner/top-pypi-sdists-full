"""Read the market-data routing from YAML. Never invent a provider.

Rule 12: which providers exist and who answers what is *strategy*, so it lives
in `defaults/skills/investing/market-data/config/providers.yaml` and there is
not one provider name, chain or ceiling defaulted in this file.

The single design decision worth stating: **a missing or malformed config
degrades to NO providers, never to a plausible one.** An empty registry
produces "nothing is configured to answer fx_rate" — an error that names the
gap and sends the user somewhere useful. A config loader that fell back to
"well, ECB is free, let's use it anyway" would be making a network call the
user never configured, and worse, would make a broken config indistinguishable
from a working one.

Parse problems are COLLECTED, not swallowed. `MarketConfig.warnings` carries
every entry that was dropped and why, and the data-sources card renders them —
a chain silently one provider shorter looks exactly like a healthy chain until
the day the first provider is down (Rule 26).
"""

from __future__ import annotations

import inspect
import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Final

from agntspace.integrations.market.base import Capability, MarketDataProvider
from agntspace.integrations.market.builtin.ecb import EcbProvider
from agntspace.integrations.market.registry import MarketDataRegistry
from agntspace.integrations.market.rest import RestProvider

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

log = logging.getLogger(__name__)

__all__ = [
    "BUILTIN_ADAPTERS",
    "MarketConfig",
    "ProviderSpec",
    "build_registry",
    "load_market_config",
]

SKILL_NAME: Final[str] = "market-data"
CONFIG_FILE: Final[str] = "providers.yaml"

# The shipped adapters, by the name YAML uses to ask for one.
#
# arch:deterministic — a module lookup, not a preference. Which adapters EXIST
# is a property of what has been written; which ones are USED, and in what
# order, is the YAML's business and appears nowhere in this map.
BUILTIN_ADAPTERS: Final[dict[str, Callable[..., MarketDataProvider]]] = {
    "ecb": EcbProvider,
    # The declarative route: a provider defined ENTIRELY in YAML (base
    # url, auth style, endpoint templates, field maps). This is what
    # makes "connect any service" a config change rather than a pull
    # request — see rest.py. Its profile still has to map `fields.as_of`,
    # so a declarative provider cannot be less honest than a coded one.
    "rest": RestProvider,
}


@dataclass(frozen=True, slots=True)
class ProviderSpec:
    """One DECLARED provider, before it is instantiated.

    A disabled provider is kept rather than discarded, because "declared but
    off" is a state the user needs to see and act on. Dropping it at parse time
    made a settings surface impossible to build: the only providers it could
    ever have listed were the ones already running.
    """

    name: str
    builtin: str
    options: dict[str, Any] = field(default_factory=dict)
    enabled: bool = True

    @property
    def credential_name(self) -> str:
        """The credential this provider expects, or "" if it needs none.

        Read from the profile rather than from a per-vendor table: a
        declarative provider names its own key, so nothing here has to know
        which vendors exist.
        """
        auth = self.options.get("auth")
        return str(auth.get("credential") or "") if isinstance(auth, dict) else ""

    @property
    def declared_capabilities(self) -> tuple[str, ...]:
        """What this provider WOULD answer, without constructing it.

        Needed because the catalog must describe a provider that is switched
        off — and constructing one to ask would open its HTTP client and, for
        a keyed vendor with no key stored, fail validation.
        """
        if self.builtin == "rest":
            endpoints = self.options.get("endpoints")
            keys = endpoints if isinstance(endpoints, dict) else {}
            return tuple(sorted(k for k in keys if k in {c.value for c in Capability}))
        factory = BUILTIN_ADAPTERS.get(self.builtin)
        declared = getattr(factory, "capabilities", frozenset())
        return tuple(sorted(c.value for c in declared)) if declared else ()


@dataclass(frozen=True, slots=True)
class MarketConfig:
    """The routing, exactly as configured. No key here has a hidden default.

    ``max_instruments_per_run`` / ``max_pairs_per_run`` of 0 mean **no ceiling
    was declared** rather than "no work allowed" — an absent key is an absent
    decision, and a refresh run reports whether it was capped either way so the
    distinction is never invisible (Rule 20).
    """

    providers: tuple[ProviderSpec, ...] = ()
    chains: dict[str, tuple[str, ...]] = field(default_factory=dict)
    max_instruments_per_run: int = 0
    max_pairs_per_run: int = 0
    skip_if_present: bool = False
    stale_after_days: int = 0
    # Unattended refresh. `auto` off is the default and the shipped state — a
    # timer that reaches a third party on its own is a decision. An empty
    # `schedule` disables it regardless of `auto`, because a job with no
    # cadence cannot be registered and pretending otherwise would leave the UI
    # claiming a schedule that does not exist.
    auto_refresh: bool = False
    schedule: str = ""
    warnings: tuple[str, ...] = ()

    @property
    def scheduled(self) -> bool:
        return bool(self.auto_refresh and self.schedule)

    @property
    def enabled_providers(self) -> tuple[ProviderSpec, ...]:
        return tuple(p for p in self.providers if p.enabled)

    @property
    def is_empty(self) -> bool:
        """No provider is RUNNING — the state a vault starts in.

        Deliberately about enabled providers, not declared ones: a vault with
        three profiles all switched off can answer exactly as much as a vault
        with none, and reporting it as configured would be a lie the honest
        "every price here was entered by hand" message depends on.
        """
        return not self.enabled_providers


def _as_int(raw: Any, *, minimum: int = 0) -> int:
    try:
        return max(minimum, int(raw))
    except (TypeError, ValueError):
        return minimum


def build_config(raw: Mapping[str, Any] | None) -> MarketConfig:
    """Turn the parsed YAML into a config, collecting what it had to drop."""
    if not isinstance(raw, dict):
        return MarketConfig()

    warnings: list[str] = []

    providers: list[ProviderSpec] = []
    raw_providers = raw.get("providers")
    if isinstance(raw_providers, dict):
        for name, spec in raw_providers.items():
            if not isinstance(spec, dict):
                warnings.append(f"provider {name!r}: not a mapping — ignored")
                continue
            builtin = str(spec.get("builtin") or "").strip()
            if builtin not in BUILTIN_ADAPTERS:
                # Named but unbuildable. Reported rather than dropped in
                # silence: the user wrote it down and expects it to be there.
                warnings.append(
                    f"provider {name!r}: no shipped adapter named {builtin!r} "
                    f"(have: {', '.join(sorted(BUILTIN_ADAPTERS))})"
                )
                continue
            options = spec.get("options")
            providers.append(
                ProviderSpec(
                    name=str(name).strip(),
                    builtin=builtin,
                    options=dict(options) if isinstance(options, dict) else {},
                    enabled=bool(spec.get("enabled")),
                )
            )
    elif raw_providers is not None:
        warnings.append("`providers:` is not a mapping — no providers configured")

    chains: dict[str, tuple[str, ...]] = {}
    raw_chains = raw.get("chains")
    if isinstance(raw_chains, dict):
        known = {c.value for c in Capability}
        for capability, names in raw_chains.items():
            key = str(capability).strip()
            if key not in known:
                warnings.append(
                    f"chain {key!r}: not a known capability — ignored "
                    f"(have: {', '.join(sorted(known))})"
                )
                continue
            if names is None:
                chains[key] = ()
                continue
            if not isinstance(names, list):
                warnings.append(f"chain {key!r}: not a list — ignored")
                continue
            chains[key] = tuple(str(n).strip() for n in names if str(n).strip())
    elif raw_chains is not None:
        warnings.append("`chains:` is not a mapping — falling back to declared support")

    refresh = raw.get("refresh")
    refresh = refresh if isinstance(refresh, dict) else {}

    return MarketConfig(
        providers=tuple(providers),
        chains=chains,
        max_instruments_per_run=_as_int(refresh.get("max_instruments_per_run")),
        max_pairs_per_run=_as_int(refresh.get("max_pairs_per_run")),
        skip_if_present=bool(refresh.get("skip_if_present")),
        stale_after_days=_as_int(refresh.get("stale_after_days")),
        auto_refresh=bool(refresh.get("auto")),
        schedule=str(refresh.get("schedule") or "").strip(),
        warnings=tuple(warnings),
    )


def load_market_config(skill_loader: Any) -> MarketConfig:
    """Read the skill YAML through the loader. Degrade to EMPTY, never to a guess."""
    raw: Mapping[str, Any] | None = None
    if skill_loader is not None:
        try:
            raw = skill_loader.load_skill_config_file(SKILL_NAME, CONFIG_FILE)
        except Exception as exc:  # noqa: BLE001 — an unreadable config means no
            # providers, which is honest. It must never mean a default provider.
            log.warning("market-data config did not load: %s", exc, exc_info=True)
            return MarketConfig(
                warnings=(f"providers.yaml did not load: {type(exc).__name__}: {exc}",)
            )
    return build_config(raw if isinstance(raw, dict) else None)


def default_credential_lookup(name: str) -> str:
    """Resolve a credential NAME to its secret, from the encrypted store only.

    `rest.py` accepts a `credential_lookup` so a profile can name a key
    (`auth.credential: myvendor_key`) without the secret ever touching YAML
    (Rule 7). Nothing was passing one, so `_secret()` returned `""` and every
    keyed vendor would have called out UNAUTHENTICATED — a profile that builds,
    registers, joins the chain, and then fails on every request with whatever
    the vendor says about a missing key. The dead-substrate shape one layer
    down: present, tested, and reachable by nobody.

    Both shapes the store is used with are accepted, because channel
    credentials established the dict form and a bare string is the obvious
    thing a user of a single-secret vendor would store.
    """
    from agntspace.infra.credentials import CredentialStore  # noqa: PLC0415

    record = CredentialStore.default().get(name)
    if isinstance(record, dict):
        for key in ("api_key", "key", "token", "secret", "value"):
            if record.get(key):
                return str(record[key])
        return ""
    return str(record or "")


def credential_lookup_for(store: Any) -> Callable[[str], str]:
    """A lookup over an EXISTING store instance.

    Preferred over `default_credential_lookup` anywhere an app is running: the
    process already holds one `CredentialStore`, and constructing a second on
    every call re-reads and re-decrypts the file for no reason. It also means a
    caller that injected a store — a test, or any future alternative backend —
    is actually honoured instead of silently bypassed.
    """
    def lookup(name: str) -> str:
        if not name or store is None:
            return ""
        record = store.get(name)
        if isinstance(record, dict):
            for key in ("api_key", "key", "token", "secret", "value"):
                if record.get(key):
                    return str(record[key])
            return ""
        return str(record or "")

    return lookup


def build_registry(
    config: MarketConfig, *, credential_lookup: Callable[[str], str] | None = None
) -> MarketDataRegistry:
    """Instantiate the configured providers and wire the chains.

    A provider whose constructor raises is skipped rather than taking the whole
    registry down — one misconfigured vendor must not remove the others — and
    the failure is logged with its name so it is findable.
    """
    registry = MarketDataRegistry()
    lookup = credential_lookup or default_credential_lookup
    # Only ENABLED providers are instantiated. The disabled ones exist in the
    # config so the settings surface can offer them; instantiating one would
    # open its client and, for a keyed vendor with no key yet, fail validation.
    for spec in config.enabled_providers:
        factory = BUILTIN_ADAPTERS.get(spec.builtin)
        if factory is None:  # pragma: no cover — build_config already filtered
            continue
        try:
            # Only adapters that ASK for a lookup receive one, so a built-in
            # with a fixed keyless feed keeps its narrow constructor.
            options = dict(spec.options)
            if "credential_lookup" in inspect.signature(factory).parameters:
                options.setdefault("credential_lookup", lookup)
            provider = factory(**options)
        except Exception:  # noqa: BLE001
            log.warning(
                "market-data: provider %r (%s) failed to construct — skipping it",
                spec.name, spec.builtin, exc_info=True,
            )
            continue
        # The YAML key is the name the chains refer to, so a user can run two
        # instances of one adapter against different endpoints.
        provider.name = spec.name or provider.name
        registry.register(provider)

    # Tell the registry what the config DECLARES before wiring the chains, so
    # a chain naming a disabled provider reads as "switched off" rather than as
    # "unknown" — the first is the expected state on every boot, the second is
    # a typo worth shouting about.
    registry.declare(spec.name for spec in config.providers)

    for capability in Capability:
        names = config.chains.get(capability.value)
        if names is not None:
            registry.set_chain(capability, list(names))
    return registry
