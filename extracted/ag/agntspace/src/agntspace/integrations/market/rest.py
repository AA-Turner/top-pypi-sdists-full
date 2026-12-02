"""A market-data provider defined entirely in YAML. No code per vendor.

This is the route the plan calls *the real answer to "any service"*: base URL,
auth style, one endpoint template per capability, and a JSON field map. The
same declarative-profile shape `imports/profile.py` already uses, applied to
market data — so connecting a vendor nobody has heard of is a config change,
not a pull request.

The honesty properties are NOT weakened by being declarative; they are simply
declared instead of coded:

**`as_of` has no default and no fallback.** A profile MUST name the field that
carries the datum's own date (`fields.as_of`), and if that field is missing from
a row, the row is DROPPED with a reason rather than stamped with the fetch time.
The ECB weekend case generalises: any vendor can return yesterday's close, and a
profile that let `as_of` default to "now" would launder every one of them.

**An empty body is not an empty result.** `not_found_when` distinguishes "this
symbol does not exist" from "this series is legitimately empty", and
`error_when` catches the vendor that answers HTTP 200 with an error object —
the exhausted-quota response that parses to `[]` and reads downstream as *"you
own nothing"*.

**Credentials never appear in the profile.** `auth.credential` names a key in
the encrypted store (Rule 7); the YAML carries the NAME, never the secret. A
profile with an inline key is rejected at build time rather than quietly
working, because a working secret in a config file is a secret that gets
committed.

A deliberately small expression language: dotted paths and nothing else. No
arithmetic, no conditionals, no eval. A field map that can compute is a field
map that can be wrong in ways nobody can review, and the failure would be a
silently mis-scaled price.
"""

from __future__ import annotations

import logging
from typing import Any

from agntspace.infra.pii_redaction import redact
from agntspace.integrations.market.base import (
    Capability,
    Freshness,
    MarketDataProvider,
    MarketResult,
    PricePoint,
    Provenance,
    err,
    not_found,
    unsupported,
    utc_now_iso,
)

log = logging.getLogger(__name__)


def _public_vendor_text(text: object, *, limit: int = 240) -> str:
    """The vendor's words, with any stored secret removed.

    A rate-limit body often repeats the caller's own key. That sentence is
    the explanation the card shows, so the key has to be gone before the
    text leaves this function.
    """
    cleaned = redact(str(text or "")).replace("\n", " ").strip()
    return cleaned[:limit]

__all__ = ["RestProvider", "RestProfileError"]

# Capability -> the method name on the provider. Declaring an endpoint for a
# capability not in here is a config error, not a silent no-op.
_ENDPOINT_CAPABILITIES: dict[str, Capability] = {
    "daily_close": Capability.DAILY_CLOSE,
    "intraday_quote": Capability.INTRADAY_QUOTE,
    "fx_rate": Capability.FX_RATE,
    "corporate_actions": Capability.CORPORATE_ACTIONS,
    "dividends": Capability.DIVIDENDS,
    "instrument_search": Capability.INSTRUMENT_SEARCH,
    "fundamentals": Capability.FUNDAMENTALS,
}

# Endpoints exempt from the `fields.as_of` requirement.
#
# The rule everywhere else — a datum with no date of its own is DROPPED, never
# stamped with the fetch time — exists because a *measurement* whose date we
# invented is worse than no measurement. `instrument_search` is not a
# measurement. "AMD is Advanced Micro Devices, NASDAQ, USD" is an IDENTITY, and
# identities have no as-of; demanding one would force every profile author to
# map a date field that does not exist, and the only way to satisfy that is to
# point it at something untrue.
#
# The exemption is deliberately a one-item closed set rather than a flag a
# profile can set. `fundamentals` is the instructive near-miss: it looks like
# reference data and is in fact deeply dated — a P/E is only meaningful against
# the fiscal period it was computed from, and a ratio silently attributed to the
# wrong quarter is precisely the fabrication this layer exists to stop. So
# fundamentals stays REQUIRED, and gets the strictest treatment of any endpoint
# here (see `fundamentals()` below).
_UNDATED_ENDPOINTS = frozenset({"instrument_search"})  # arch:deterministic — identity, not measurement

# These are KEY NAMES this module defines, in the same category as a
# frontmatter field name or a cite key — stable technical identifiers, not
# user-facing text (CLAUDE.md Rule 11). A user cannot reasonably want
# `auth.style` to be spelled differently; they would just be writing a key
# nothing reads. That is why the marker is honest here rather than an
# escape hatch.
#
# The auth block is a CLOSED schema. Anything else is rejected outright,
# which is strictly better than the substring heuristic this replaced:
# that one only caught English-looking key names, so `nyckel: sk-live-…`
# would have sailed through. A closed set needs no guessing.
_AUTH_KEYS = frozenset({  # arch:deterministic — the auth block's SCHEMA, not a policy
    "style", "param", "header", "credential",
})


class RestProfileError(ValueError):
    """A profile that cannot be trusted to produce honest data."""


def _dig(payload: Any, path: str) -> Any:
    """Dotted-path lookup. `[]` walks into a list's first element.

    Deliberately the entire expression language — see the module docstring.

    **An exact key wins over dotted traversal.** Real vendors put periods
    inside field names: Alpha Vantage's close is literally ``"4. close"``, and
    splitting that on ``.`` looks for a key ``"4"`` and finds nothing. Checking
    for the whole path as a literal key first costs one dict lookup and makes
    those vendors addressable without an escaping syntax nobody would guess.
    The ambiguous case (a vendor with BOTH a literal ``"a.b"`` key and a nested
    ``a → b``) resolves to the literal, which is the more predictable of two
    rules and the one a profile author actually wrote down.
    """
    if not path:
        return None
    if isinstance(payload, dict) and path in payload:
        return payload[path]
    current = payload
    for part in path.split("."):
        if current is None:
            return None
        if part == "[]":
            if not isinstance(current, list) or not current:
                return None
            current = current[0]
            continue
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


class RestProvider(MarketDataProvider):
    """One vendor, described by a profile dict rather than by code."""

    def __init__(
        self,
        *,
        name: str = "rest",
        base_url: str = "",
        endpoints: dict[str, Any] | None = None,
        auth: dict[str, Any] | None = None,
        freshness: str = "unknown",
        client: Any = None,
        credential_lookup: Any = None,
    ) -> None:
        self.name = name
        self._base = (base_url or "").rstrip("/")
        self._endpoints = dict(endpoints or {})
        self._auth = dict(auth or {})
        self._client = client
        self._own_client = client is None
        self._credential_lookup = credential_lookup
        try:
            self._freshness = Freshness(freshness)
        except ValueError:
            self._freshness = Freshness.UNKNOWN

        self._validate()
        self.capabilities = frozenset(
            _ENDPOINT_CAPABILITIES[key]
            for key in self._endpoints
            if key in _ENDPOINT_CAPABILITIES
        )

    # ── validation ───────────────────────────────────────────────────────

    def _validate(self) -> None:
        if not self._base:
            raise RestProfileError(f"{self.name}: base_url is required")

        for key, spec in self._endpoints.items():
            if key not in _ENDPOINT_CAPABILITIES:
                raise RestProfileError(
                    f"{self.name}: endpoint {key!r} is not a known capability; "
                    f"one of {sorted(_ENDPOINT_CAPABILITIES)}"
                )
            if not isinstance(spec, dict):
                raise RestProfileError(f"{self.name}: endpoint {key!r} must be a mapping")
            if not spec.get("path"):
                raise RestProfileError(f"{self.name}: endpoint {key!r} needs a path")
            if key == "daily_close" and "symbol_map" in spec:
                symbols = spec["symbol_map"]
                if not isinstance(symbols, dict) or any(
                    not isinstance(symbol, str) or not symbol.strip()
                    or not isinstance(listing, str) or not listing.strip()
                    for symbol, listing in symbols.items()
                ):
                    raise RestProfileError(f"{self.name}: daily_close symbol_map must map symbols to listings")
            fields = spec.get("fields")
            if not isinstance(fields, dict):
                raise RestProfileError(f"{self.name}: endpoint {key!r} needs a `fields` map")
            # THE load-bearing check. Without it a profile can produce numbers
            # with no date, and the fetch time would be the only thing left to
            # stamp — which is the exact fabrication this layer exists to stop.
            if key not in _UNDATED_ENDPOINTS and not fields.get("as_of"):
                raise RestProfileError(
                    f"{self.name}: endpoint {key!r} must map `fields.as_of` to the "
                    f"field carrying the DATUM'S OWN date. There is no default: a "
                    f"value whose date we invented is worse than no value."
                )

        # A secret in a config file is a secret that gets committed. Rather
        # than guess which key names LOOK like secrets, reject every key the
        # schema does not define: a profile cannot carry a secret in a field
        # that is not allowed to exist.
        unknown = sorted(set(self._auth) - _AUTH_KEYS)
        if unknown:
            raise RestProfileError(
                f"{self.name}: auth has unknown key(s) {unknown}. Only "
                f"{sorted(_AUTH_KEYS)} are allowed — a secret belongs in the "
                f"encrypted credential store, referenced by NAME with "
                f"`auth.credential` (CLAUDE.md Rule 7), never inline."
            )

    # ── plumbing ─────────────────────────────────────────────────────────

    async def _http(self):
        if self._client is None:
            import httpx  # noqa: PLC0415

            self._client = httpx.AsyncClient(timeout=20.0)
        return self._client

    async def close(self) -> None:
        if self._own_client and self._client is not None:
            try:
                await self._client.aclose()
            except Exception:  # noqa: BLE001
                log.debug("%s: client close failed", self.name, exc_info=True)
            self._client = None

    def _secret(self) -> str:
        name = str(self._auth.get("credential") or "")
        if not name or self._credential_lookup is None:
            return ""
        try:
            return str(self._credential_lookup(name) or "")
        except Exception:  # noqa: BLE001
            log.debug("%s: credential lookup failed for %r", self.name, name, exc_info=True)
            return ""

    def _request_parts(self, spec: dict, subs: dict[str, str]) -> tuple[str, dict, dict]:
        path = str(spec.get("path") or "")
        for key, value in subs.items():
            path = path.replace("{" + key + "}", value)
        params = {
            k: str(v).format(**subs) if isinstance(v, str) else v
            for k, v in (spec.get("params") or {}).items()
        }
        headers = dict(spec.get("headers") or {})

        style = str(self._auth.get("style") or "").lower()
        secret = self._secret()
        if secret:
            if style == "query":
                params[str(self._auth.get("param") or "apikey")] = secret
            elif style == "bearer":
                headers["Authorization"] = f"Bearer {secret}"
            elif style == "header":
                headers[str(self._auth.get("header") or "X-API-Key")] = secret
        return f"{self._base}/{path.lstrip('/')}", params, headers

    async def _call(self, spec: dict, subs: dict[str, str]) -> tuple[Any, str] | MarketResult[Any]:
        url, params, headers = self._request_parts(spec, subs)
        try:
            client = await self._http()
            response = await client.get(url, params=params, headers=headers)
        except Exception as exc:  # noqa: BLE001
            return err("transport", f"{type(exc).__name__}: {exc}")

        status = getattr(response, "status_code", 0)
        if status != 200:
            # The body is the explanation (a 402 names the plan limit). The
            # URL is not: it carries no query string, and the body can.
            raw = getattr(response, "text", "") or ""
            snippet = _public_vendor_text(raw)
            detail = f"{status} from {url}"
            if snippet:
                detail = f"{detail}: {snippet}"
            return err("http", detail)
        try:
            payload = response.json()
        except Exception as exc:  # noqa: BLE001
            return err("parse", f"body was not JSON: {exc}")

        # The vendor that answers 200 with an error object. Left unchecked this
        # parses to an empty series and reads as "you own nothing".
        #
        # A LIST is accepted because one vendor routinely needs more than one
        # marker: Alpha Vantage reports a bad key under `Error Message` and an
        # exhausted quota under `Information`, both with HTTP 200. Supporting
        # only one would leave the other parsing to an empty series — the
        # precise failure this check exists to prevent.
        markers = spec.get("error_when")
        if markers:
            for marker in markers if isinstance(markers, list) else [markers]:
                found = _dig(payload, str(marker))
                if found not in (None, "", [], {}):
                    return err("provider_error", _public_vendor_text(f"{url}: {found}", limit=500))

        marker = spec.get("not_found_when")
        if marker and _dig(payload, str(marker)) in (None, "", [], {}):
            return not_found(subs.get("symbol") or subs.get("base") or "?")

        return payload, url

    # ── capabilities ─────────────────────────────────────────────────────

    async def daily_close(
        self, instrument: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[PricePoint]]:
        spec = self._endpoints.get("daily_close")
        if not spec:
            return unsupported(Capability.DAILY_CLOSE)
        symbol = instrument
        if "symbol_map" in spec:
            symbol = spec["symbol_map"].get(instrument.strip().upper(), "")
            if not symbol:
                return not_found(instrument)
        outcome = await self._call(
            spec, {"symbol": symbol, "start": start or "", "end": end or ""}
        )
        if isinstance(outcome, MarketResult):
            return outcome
        payload, url = outcome

        fields = spec["fields"]
        rows = _dig(payload, str(spec.get("rows") or "")) if spec.get("rows") else payload
        if rows is None:
            rows = []
        if isinstance(rows, dict):
            if spec.get("rows_keyed_by_date"):
                # A very common vendor shape: `{"2026-07-31": {...}, ...}` —
                # the date is the KEY, not a field. Without this the whole map
                # collapses to ONE row with no date, every row is dropped, and
                # the caller gets `no_dated_rows` for a perfectly good payload.
                #
                # It must be DECLARED rather than sniffed: guessing "this dict
                # looks date-keyed" would eventually mis-read some other map
                # and invent a date, which is the one thing this module exists
                # to prevent. Declared, the key is a real date the vendor
                # published, and it lands in the same `fields.as_of` slot every
                # other profile uses.
                rows = [{**value, str(fields["as_of"]): key}
                        for key, value in rows.items()
                        if isinstance(value, dict)]
            else:
                rows = [rows]
        if not isinstance(rows, list):
            return err("shape", f"{url}: rows did not resolve to a list")

        points: list[PricePoint] = []
        dropped = 0
        newest = ""
        for row in rows:
            as_of = _dig(row, str(fields["as_of"]))
            close = _dig(row, str(fields.get("close") or ""))
            if not as_of or close is None:
                # DROPPED, never stamped with the fetch time.
                dropped += 1
                continue
            as_of = str(as_of)[:10]
            newest = max(newest, as_of)
            points.append(
                PricePoint(
                    instrument=instrument,
                    price_date=as_of,
                    close=str(close),
                    currency=str(_dig(row, str(fields.get("currency") or "")) or ""),
                )
            )

        if not points:
            return err(
                "no_dated_rows",
                f"{url}: {dropped} row(s) had no usable date or close. A value "
                f"whose date we invented is worse than no value.",
            )
        return MarketResult(
            data=points,
            provenance=Provenance(
                provider=self.name,
                source=url,
                as_of=newest,
                fetched_at=utc_now_iso(),
                freshness=self._freshness,
                note=(f"{dropped} row(s) dropped for a missing date" if dropped else ""),
            ),
        )

    # ── Dated event endpoints (corporate actions, dividends) ─────────
    #
    # Both are "a list of things that happened to this instrument on a date",
    # so they share one parser. What they are NOT is prices: a split or a
    # dividend that lands on the wrong date silently corrupts a cost basis or
    # double-counts income, and unlike a stale price nothing about the result
    # looks wrong afterwards. So the same refusal applies — a row with no
    # usable date is DROPPED and counted, never stamped with the fetch time.

    async def _dated_events(
        self,
        endpoint: str,
        capability: Capability,
        instrument: str,
        *,
        required: tuple[str, ...],
        start: str = "",
        end: str = "",
    ) -> MarketResult[list[dict]]:
        """Shared reader for `corporate_actions` and `dividends`.

        ``required`` names the profile ``fields`` keys a row cannot be useful
        without (the split factor, the dividend amount). A row missing one is
        dropped rather than defaulted: a split with no ratio and a dividend
        with no amount are both un-actionable, and inventing 1.0 or 0.00 would
        write a no-op transaction into the user's ledger that looks deliberate.
        """
        spec = self._endpoints.get(endpoint)
        if not spec:
            return unsupported(capability)
        outcome = await self._call(
            spec, {"symbol": instrument, "start": start or "", "end": end or ""}
        )
        if isinstance(outcome, MarketResult):
            return outcome
        payload, url = outcome

        fields = spec["fields"]
        rows = _dig(payload, str(spec.get("rows") or "")) if spec.get("rows") else payload
        if rows is None:
            rows = []
        if isinstance(rows, dict):
            if spec.get("rows_keyed_by_date"):
                rows = [{**value, str(fields["as_of"]): key}
                        for key, value in rows.items()
                        if isinstance(value, dict)]
            else:
                rows = [rows]
        if not isinstance(rows, list):
            return err("shape", f"{url}: rows did not resolve to a list")

        events: list[dict] = []
        dropped = 0
        newest = ""
        for row in rows:
            if not isinstance(row, dict):
                dropped += 1
                continue
            as_of = _dig(row, str(fields["as_of"]))
            if not as_of:
                dropped += 1
                continue
            as_of = str(as_of)[:10]
            # Window filtering happens HERE rather than being trusted to the
            # vendor: several return the full history regardless of the range
            # asked for, and a caller that assumes otherwise re-proposes a
            # 1999 split forever.
            if start and as_of < start[:10]:
                continue
            if end and as_of > end[:10]:
                continue

            event = {"date": as_of}
            missing = False
            for key, path in fields.items():
                if key == "as_of":
                    continue
                value = _dig(row, str(path))
                if value is None or value == "":
                    if key in required:
                        missing = True
                        break
                    continue
                event[key] = str(value)
            if missing:
                dropped += 1
                continue

            newest = max(newest, as_of)
            events.append(event)

        # An EMPTY list is a real answer here, unlike for prices: most
        # instruments have no split this year, and "nothing happened" must be
        # distinguishable from "the feed failed" (which returns err()). So an
        # empty result is returned as data, with its own provenance.
        return MarketResult(
            data=events,
            provenance=Provenance(
                provider=self.name,
                source=url,
                as_of=newest or (end or start or "")[:10],
                fetched_at=utc_now_iso(),
                freshness=self._freshness,
                note=(f"{dropped} row(s) dropped for a missing date or value"
                      if dropped else ""),
            ),
        )

    async def corporate_actions(
        self, instrument: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[dict]]:
        return await self._dated_events(
            "corporate_actions", Capability.CORPORATE_ACTIONS, instrument,
            required=("split_factor",), start=start, end=end,
        )

    async def dividends(
        self, instrument: str, *, start: str = "", end: str = ""
    ) -> MarketResult[list[dict]]:
        return await self._dated_events(
            "dividends", Capability.DIVIDENDS, instrument,
            required=("amount",), start=start, end=end,
        )

    # ── Identity resolution ──────────────────────────────────────────────
    #
    # `instrument_search` answers "which listing does the user mean?", and it is
    # the ONE endpoint here that returns no measurement. Its whole job is to let
    # a human CONFIRM, so the shape is built around disambiguation rather than
    # around a value: a bare "AMD" is not an answer, because AMD is listed in
    # several places in several currencies and the wrong one silently books a
    # position against a security the user does not own.
    #
    # Hence: a candidate with no symbol is dropped, and the exchange/currency
    # fields are carried through even when the vendor leaves them blank — a
    # missing exchange must reach the confirm card AS missing, so the user sees
    # that the thing they are about to accept is under-identified.

    async def instrument_search(self, query: str) -> MarketResult[list[dict]]:
        spec = self._endpoints.get("instrument_search")
        if not spec:
            return unsupported(Capability.INSTRUMENT_SEARCH)
        outcome = await self._call(spec, {"query": query, "symbol": query})
        if isinstance(outcome, MarketResult):
            return outcome
        payload, url = outcome

        fields = spec["fields"]
        rows = _dig(payload, str(spec.get("rows") or "")) if spec.get("rows") else payload
        if rows is None:
            rows = []
        if isinstance(rows, dict):
            rows = [rows]
        if not isinstance(rows, list):
            return err("shape", f"{url}: rows did not resolve to a list")

        candidates: list[dict] = []
        dropped = 0
        for row in rows:
            if not isinstance(row, dict):
                dropped += 1
                continue
            symbol = _dig(row, str(fields.get("symbol") or ""))
            if not symbol:
                # Un-actionable: there is nothing to create an instrument from.
                dropped += 1
                continue
            candidate = {"symbol": str(symbol)}
            for key, path in fields.items():
                if key == "symbol":
                    continue
                value = _dig(row, str(path))
                # Empty string, not omission: the confirm card distinguishes
                # "this vendor did not say" from "this key is not in the shape".
                candidate[key] = "" if value is None else str(value)
            candidates.append(candidate)

        # An empty result is a real answer — the user may have typed a symbol
        # that does not exist, and that is exactly what they need to be told.
        return MarketResult(
            data=candidates,
            provenance=Provenance(
                provider=self.name,
                source=url,
                # A catalog lookup IS live: "AMD is Advanced Micro Devices on
                # NASDAQ" is what the vendor's register says right now, so
                # today's date is the truth rather than a stand-in for one.
                # This follows the liveness probe's precedent exactly, note and
                # all — the note is the part that carries the weight, because it
                # is what stops a downstream reader treating this stamp as a
                # dated market observation.
                as_of=utc_now_iso()[:10],
                fetched_at=utc_now_iso(),
                freshness=Freshness.REALTIME,
                note="; ".join(filter(None, [
                    "catalog lookup, not market data",
                    f"{dropped} candidate(s) dropped for a missing symbol"
                    if dropped else "",
                ])),
            ),
        )

    # ── Fundamentals ─────────────────────────────────────────────────────
    #
    # The strictest endpoint in this module, and the reason is worth stating:
    # a fundamentals payload LOOKS like reference data and behaves like a dated
    # measurement. "P/E 28.4" is meaningless without the fiscal period it was
    # computed from — attributed to the wrong quarter it is not a stale number,
    # it is a false one, and nothing downstream can tell. So the whole payload
    # is refused when it carries no report date, rather than served with the
    # fetch time standing in.

    async def fundamentals(self, instrument: str) -> MarketResult[dict]:
        spec = self._endpoints.get("fundamentals")
        if not spec:
            return unsupported(Capability.FUNDAMENTALS)
        outcome = await self._call(spec, {"symbol": instrument})
        if isinstance(outcome, MarketResult):
            return outcome
        payload, url = outcome

        fields = spec["fields"]
        rows = _dig(payload, str(spec.get("rows") or "")) if spec.get("rows") else payload
        if isinstance(rows, list):
            # Vendors commonly return a list of periods, newest first. One
            # snapshot is what this capability promises, so take the newest —
            # explicitly, by date, rather than trusting the vendor's ordering.
            dated = [r for r in rows if isinstance(r, dict)
                     and _dig(r, str(fields["as_of"]))]
            if not dated:
                return err(
                    "no_dated_rows",
                    f"{url}: no row carried {fields['as_of']!r}. A ratio "
                    f"attributed to a period we guessed is worse than no ratio.",
                )
            rows = max(dated, key=lambda r: str(_dig(r, str(fields["as_of"])))[:10])
        if not isinstance(rows, dict):
            return err("shape", f"{url}: rows did not resolve to a mapping")

        as_of = _dig(rows, str(fields["as_of"]))
        if not as_of:
            return err(
                "no_dated_rows",
                f"{url}: the payload carried no report date. A ratio attributed "
                f"to a period we guessed is worse than no ratio.",
            )
        as_of = str(as_of)[:10]

        metrics: dict[str, str] = {}
        for key, path in fields.items():
            if key == "as_of":
                continue
            value = _dig(rows, str(path))
            if value is None or value == "":
                # Omitted, not zeroed. A missing margin rendered as 0% would
                # trip a policy rule the company never actually broke.
                continue
            metrics[key] = str(value)

        if not metrics:
            return err(
                "no_metrics",
                f"{url}: the report date resolved but every mapped metric was "
                f"absent — the profile's field map does not match this payload.",
            )

        return MarketResult(
            data={"as_of": as_of, "metrics": metrics},
            provenance=Provenance(
                provider=self.name,
                source=url,
                as_of=as_of,
                fetched_at=utc_now_iso(),
                freshness=self._freshness,
                note="",
            ),
        )

    async def fx_rate(self, base: str, quote: str, *, on: str = "") -> MarketResult[dict]:
        spec = self._endpoints.get("fx_rate")
        if not spec:
            return unsupported(Capability.FX_RATE)
        base, quote = (base or "").upper(), (quote or "").upper()
        outcome = await self._call(
            spec, {"base": base, "quote": quote, "pair": f"{base}{quote}", "on": on or ""}
        )
        if isinstance(outcome, MarketResult):
            return outcome
        payload, url = outcome

        fields = spec["fields"]
        as_of = _dig(payload, str(fields["as_of"]))
        rate = _dig(payload, str(fields.get("rate") or ""))
        if not as_of or rate is None:
            return err(
                "no_dated_rate",
                f"{url}: the response carried no usable date or rate",
            )
        return MarketResult(
            data={"base": base, "quote": quote, "rate": str(rate),
                  "rate_date": str(as_of)[:10], "via": ""},
            provenance=Provenance(
                provider=self.name,
                source=url,
                as_of=str(as_of)[:10],
                fetched_at=utc_now_iso(),
                freshness=self._freshness,
            ),
        )

    async def intraday_quote(self, instrument: str) -> MarketResult[PricePoint]:
        spec = self._endpoints.get("intraday_quote")
        if not spec:
            return unsupported(Capability.INTRADAY_QUOTE)
        outcome = await self._call(spec, {"symbol": instrument})
        if isinstance(outcome, MarketResult):
            return outcome
        payload, url = outcome

        fields = spec["fields"]
        as_of = _dig(payload, str(fields["as_of"]))
        price = _dig(payload, str(fields.get("close") or ""))
        if not as_of or price is None:
            return err("no_dated_quote", f"{url}: no usable date or price")
        return MarketResult(
            data=PricePoint(
                instrument=instrument,
                price_date=str(as_of)[:10],
                close=str(price),
                currency=str(_dig(payload, str(fields.get("currency") or "")) or ""),
            ),
            provenance=Provenance(
                provider=self.name, source=url, as_of=str(as_of)[:10],
                fetched_at=utc_now_iso(), freshness=self._freshness,
            ),
        )
