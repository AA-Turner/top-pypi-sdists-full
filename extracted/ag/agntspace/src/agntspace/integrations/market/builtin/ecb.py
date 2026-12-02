"""ECB reference rates. The provider that proves the ``as_of`` rule.

Chosen as the first built-in for three reasons, in order of importance:

1. **It makes the provenance rule concrete.** The ECB publishes reference rates
   once per TARGET business day, around 16:00 CET. Fetch on a Saturday and you
   get *Friday's* rate. A design that stamps `as_of = now` reports a weekend
   rate that never existed — and it looks entirely normal, which is what makes
   it dangerous. This adapter takes `as_of` from the payload's own `time`
   attribute, always, and there is no code path that substitutes the clock.
2. **No API key and no quota**, so the whole provider chain can be exercised
   end-to-end by a user who has connected nothing.
3. **FX is the capability Phase 1 most needs.** The valuation engine already
   refuses to roll up mixed currencies without a rate; this is the first thing
   that can supply one automatically, and it inherits the same staleness
   discipline `infra/fx.py` already enforces.

The feed is the daily XML at
``https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml``, which quotes
everything against EUR. Cross rates (SEK/USD) are derived via EUR and the
derivation is RECORDED in the provenance note — a triangulated rate presented as
a direct quote is the subtle fabrication `infra/fx.py` already guards against,
and it would be silly to reintroduce it one layer up.
"""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation
from typing import Any

from agntspace.infra.safe_xml import parse_xml_safely
from agntspace.integrations.market.base import (
    Capability,
    Freshness,
    MarketDataProvider,
    MarketResult,
    Provenance,
    err,
    not_found,
    utc_now_iso,
)

log = logging.getLogger(__name__)

__all__ = ["EcbProvider"]

_FEED = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"


class EcbProvider(MarketDataProvider):
    """European Central Bank euro foreign-exchange reference rates."""

    name = "ecb"
    capabilities = frozenset({Capability.FX_RATE})

    def __init__(self, *, client: Any = None, feed_url: str = _FEED) -> None:
        self._client = client
        self._own_client = client is None
        self._feed_url = feed_url

    async def _http(self):
        if self._client is None:
            import httpx  # noqa: PLC0415 — optional at import time

            self._client = httpx.AsyncClient(timeout=20.0)
        return self._client

    async def close(self) -> None:
        if self._own_client and self._client is not None:
            try:
                await self._client.aclose()
            except Exception:  # noqa: BLE001
                log.debug("ecb: client close failed", exc_info=True)
            self._client = None

    async def fx_rate(self, base: str, quote: str, *, on: str = "") -> MarketResult[dict]:
        """One rate, with the publication date the ECB itself stamped.

        ``on`` is accepted for interface symmetry but the daily feed carries
        only the latest publication. Rather than silently ignoring a requested
        date — which would return today's rate labelled as the user's date —
        a mismatch is reported as an error. Historical rates need the SDW
        series endpoint, which is a separate capability, not a silent guess.
        """
        base, quote = (base or "").upper(), (quote or "").upper()
        if not base or not quote:
            return err("bad_request", "both base and quote currencies are required")
        if base == quote:
            return err(
                "identity",
                "base equals quote — the caller should short-circuit this, not "
                "spend a fetch on it",
            )

        try:
            client = await self._http()
            response = await client.get(self._feed_url)
        except Exception as exc:  # noqa: BLE001
            return err("transport", f"{type(exc).__name__}: {exc}")

        status = getattr(response, "status_code", 0)
        if status != 200:
            return err("http", f"{status} from {self._feed_url}")

        try:
            rates, published = _parse_daily(response.text)
        except Exception as exc:  # noqa: BLE001
            # A 200 whose BODY is an error page parses to nothing. Treating that
            # as "no rates today" would read as a legitimate empty result, which
            # downstream becomes "we cannot value anything" — indistinguishable
            # from a real outage and far too quiet.
            return err("parse", f"feed did not parse as ECB daily XML: {exc}")

        if not published:
            return err("parse", "feed carried no publication date")
        if on and on[:10] != published:
            return err(
                "date_unavailable",
                f"the ECB daily feed publishes only {published}; it cannot "
                f"answer for {on[:10]}. Historical rates need the SDW series, "
                f"not this endpoint — do not substitute the latest rate.",
            )

        rate, via = _resolve(rates, base, quote)
        if rate is None:
            missing = quote if quote not in rates and quote != "EUR" else base
            return not_found(missing)

        return MarketResult(
            data={
                "base": base,
                "quote": quote,
                "rate": str(rate),
                "rate_date": published,
                "via": via,
            },
            provenance=Provenance(
                provider=self.name,
                source=self._feed_url,
                # FROM THE PAYLOAD. The whole point of this adapter.
                as_of=published,
                fetched_at=utc_now_iso(),
                freshness=Freshness.END_OF_DAY,
                note=(
                    f"ECB reference rate published {published}"
                    + (f"; derived via {via}" if via else "")
                ),
            ),
        )


def _parse_daily(xml_text: str) -> tuple[dict[str, Decimal], str]:
    """Return ({currency: rate-per-EUR}, publication_date)."""
    # A network-fetched feed is untrusted-capable regardless of whose
    # domain it is on — DNS, TLS interception and a compromised CDN all
    # put a hostile body on the wire, and an XML bomb costs the process.
    # `parse_xml_safely` refuses a DTD first, then parses normally.
    root = parse_xml_safely(xml_text)
    published = ""
    rates: dict[str, Decimal] = {}
    for cube in root.iter():
        tag = cube.tag.rsplit("}", 1)[-1]
        if tag != "Cube":
            continue
        if "time" in cube.attrib:
            published = str(cube.attrib["time"])[:10]
        currency = cube.attrib.get("currency")
        raw = cube.attrib.get("rate")
        if currency and raw:
            try:
                rates[currency.upper()] = Decimal(raw)
            except (InvalidOperation, TypeError):
                continue
    return rates, published


def _resolve(
    rates: dict[str, Decimal], base: str, quote: str
) -> tuple[Decimal | None, str]:
    """EUR-quoted rates -> the requested pair, recording any derivation.

    The feed gives X-per-EUR. So:
      EUR->X  is a direct lookup
      X->EUR  is its inverse
      X->Y    goes through EUR, and says so in `via`
    """
    if base == "EUR":
        rate = rates.get(quote)
        return (rate, "") if rate is not None else (None, "")
    if quote == "EUR":
        rate = rates.get(base)
        return ((Decimal(1) / rate), "") if rate else (None, "")
    left, right = rates.get(base), rates.get(quote)
    if not left or not right:
        return None, ""
    # Recorded, never hidden: a cross rate is a derived number and the user is
    # entitled to know it was not quoted directly.
    return (right / left), "EUR"
