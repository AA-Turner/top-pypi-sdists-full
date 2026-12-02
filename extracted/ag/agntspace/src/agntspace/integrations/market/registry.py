"""Per-CAPABILITY provider routing, not per-vendor.

Modelled on ``llm/provider_registry.py``. The user says *FX from ECB, quotes
from my broker's MCP server, fundamentals from FMP*, and each capability gets
its own ordered chain with declared fallback. Routing per vendor instead would
force one provider to be "the" provider and make every gap a dead end.

Two behaviours carry the design:

**A refusal is not a failure.** `unsupported:` and `not_found:` mean the chain
should keep asking (the next provider might support it) and STOP asking
(the symbol does not exist anywhere) respectively — those are opposite
instructions and collapsing them produces either a pointless fan-out to every
provider or a premature give-up. They are handled separately and explicitly.

**The last error survives.** When every provider declines, the caller gets the
most informative failure rather than a generic one — because "no provider
supports fx_rate" and "FMP returned 429" send the user to completely different
actions, and a merged "unavailable" sends them nowhere.

What this must never do is SYNTHESISE. If no provider can answer, the answer is
an error. There is no averaging, no last-known-value, no falling through to the
model's own knowledge — the valuation engine already knows how to exclude an
unpriced position and say so, and that is strictly better than a number nobody
can source.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from agntspace.integrations.market.base import (
    Capability,
    MarketDataProvider,
    MarketResult,
    err,
)

log = logging.getLogger(__name__)

__all__ = ["MarketDataRegistry"]


class MarketDataRegistry:
    """Ordered, per-capability provider chains."""

    def __init__(self) -> None:
        self._providers: dict[str, MarketDataProvider] = {}
        # Every provider name the CONFIG declares, enabled or not. Without it
        # `set_chain` cannot tell "you switched this off" from "you typo'd it",
        # and reports both as unknown.
        self._declared: set[str] = set()
        # capability -> ordered provider names. Order IS the priority.
        self._chains: dict[Capability, list[str]] = {}

    # ── registration ─────────────────────────────────────────────────────

    def declare(self, names) -> None:
        """Name every provider the config declares, including disabled ones."""
        self._declared |= {str(n) for n in names if n}

    def register(self, provider: MarketDataProvider) -> None:
        if not provider.name or provider.name == "unnamed":
            raise ValueError("a provider must declare a name")
        self._providers[provider.name] = provider

    def set_chain(self, capability: Capability, provider_names: list[str]) -> None:
        """Set the priority order for one capability.

        Unknown names are DROPPED with a warning rather than raising: a user
        whose YAML names a provider they have not configured should lose that
        one entry, not the whole chain — but they should be told, because a
        silently-shorter chain looks identical to a working one until the day
        the first provider is down.
        """
        kept = []
        for name in provider_names:
            if name in self._providers:
                kept.append(name)
            elif name in self._declared:
                # DECLARED but not enabled. This is the documented, expected
                # state — a profile ships disabled until the user adds a key,
                # and the chain names it so the intended priority is visible
                # before it is switched on. Warning here fires on every healthy
                # boot, once per capability per process, which is precisely how
                # a log stops being read.
                log.debug(
                    "market registry: chain for %s names %r, which is declared "
                    "but not enabled — skipping it",
                    capability.value, name,
                )
            else:
                # Genuinely absent from the config: a typo, or a provider
                # someone deleted and forgot to unwire. Kept LOUD, and now
                # actually distinguishable from the line above.
                log.warning(
                    "market registry: chain for %s names unknown provider %r — "
                    "no such provider is declared. Dropping it from the chain.",
                    capability.value, name,
                )
        self._chains[capability] = kept

    def chain(self, capability: Capability) -> list[str]:
        """The configured chain, or every provider that DECLARES support.

        Falling back to declared support means a user who registers one
        provider and writes no YAML still gets a working system — the
        zero-config path — while an explicit chain always wins.
        """
        configured = self._chains.get(capability)
        if configured:
            return list(configured)
        return [
            name for name, p in self._providers.items() if p.supports(capability)
        ]

    def capability_matrix(self) -> dict[str, list[str]]:
        """Which providers answer which capability. For the UI and the tool.

        # arch:bounded-by-domain — bounded by the capability enum and the
        # user's own configured providers.
        """
        return {
            cap.value: [
                name for name in self.chain(cap)
                if (p := self._providers.get(name)) is not None and p.supports(cap)
            ]
            for cap in Capability
        }

    @property
    def providers(self) -> dict[str, MarketDataProvider]:
        return dict(self._providers)

    # ── dispatch ─────────────────────────────────────────────────────────

    async def fetch(
        self, capability: Capability, method: str, *args: Any, **kwargs: Any
    ) -> MarketResult[Any]:
        """Ask each provider in turn until one answers. Never synthesise.

        Stops early on ``not_found:`` — the symbol does not exist, and asking
        four more providers the same question wastes four quotas to arrive at
        the same answer.
        """
        names = self.chain(capability)
        if not names:
            return err(
                "no_provider",
                f"nothing is configured to answer {capability.value}. Connect a "
                f"market-data provider, or record the value by hand — do NOT "
                f"estimate it.",
            )

        last: MarketResult[Any] | None = None
        # Counted, not assumed: a chain entry that does not SUPPORT the
        # capability is skipped without a call, and reporting it as "asked"
        # would overstate what was tried (Rule 20 — a count must be measured).
        asked = 0
        for name in names:
            provider = self._providers.get(name)
            if provider is None or not provider.supports(capability):
                continue
            asked += 1
            try:
                result = await getattr(provider, method)(*args, **kwargs)
            except Exception as exc:  # noqa: BLE001 — one bad provider must not
                # take down the chain; the NEXT one may well answer.
                log.warning(
                    "market registry: %s raised on %s", name, capability.value,
                    exc_info=True,
                )
                last = err("provider_raised", f"{name}: {exc}")
                continue

            if result.ok:
                return result
            if result.is_not_found:
                # Definitive. Asking the rest cannot change it.
                return result
            # `unsupported:` and transport errors both mean "try the next one",
            # but we keep the most recent so the caller sees a real reason.
            last = result

        if last is not None:
            return last
        if asked == 0:
            # The chain is non-empty but nothing in it answers this shape —
            # a configuration gap, and a different user action from an outage.
            return err(
                "no_provider",
                f"the chain for {capability.value} names "
                f"{len(names)} provider(s), none of which supports it. Add one "
                f"that does, or record the value by hand — do NOT estimate it.",
            )
        return err(
            "all_providers_declined",
            f"{asked} provider(s) were asked for {capability.value} and none "
            f"could answer",
        )

    async def health(self) -> dict[str, Any]:
        """Probe every provider concurrently. Never fails as a whole."""
        names = list(self._providers)
        results = await asyncio.gather(
            *(self._providers[n].health() for n in names), return_exceptions=True
        )
        out: dict[str, Any] = {}
        for name, res in zip(names, results, strict=False):
            if isinstance(res, BaseException):
                out[name] = {"ok": False, "error": f"{type(res).__name__}: {res}"}
            else:
                out[name] = {"ok": res.ok, "error": res.error}
        return out

    async def close(self) -> None:
        for provider in self._providers.values():
            try:
                await provider.close()
            except Exception:  # noqa: BLE001
                log.debug("market registry: %s failed to close", provider.name, exc_info=True)
