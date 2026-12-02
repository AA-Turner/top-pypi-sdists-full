"""Broker CSV -> ledger transactions, with a preview that refuses.

Every trade in this book has had to be typed by hand. This reads a broker
export instead — and the whole design question is what to do with a row it
does not fully understand.

The answer is: refuse it, name it, and import the rest. The alternative is
worse in a way that is specific rather than philosophical:

* Guessing a TYPE is the most expensive error available here. Mapping a
  withdrawal to a sell invents a disposal, realises a gain that never
  happened, and consumes tax lots that are still open. The resulting book
  looks completely ordinary.
* Guessing a DATE format silently shifts a third of a year's trades when
  `03/04/2026` is read the wrong way round, and tax-lot matching is
  order-dependent, so the damage is not confined to the row.
* Guessing an INSTRUMENT turns a typo in the file into a new holding.

So the importer has two phases, and the first one writes nothing. `preview()`
returns exactly what would be written and exactly what would be skipped, with
a reason per row. `commit()` writes only what the preview showed.

**Idempotency is not optional.** People re-download statements. Every row
carries an `external_ref` — the broker's own id when the file has one, a
content hash of the row when it does not — and a row whose ref already exists
in the ledger is skipped as `already_imported`. Without this, importing the
same file twice doubles the book, and nothing about the result looks wrong.

Strategy — column aliases, type words, date formats — lives in
``defaults/skills/investing/transaction-import/config/mapping.yaml`` (Rule 12),
in the user's language rather than in English (Rule 11): a Swedish broker
writes `Antal`, not `Quantity`.
"""

from __future__ import annotations

import csv
import hashlib
import io
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

log = logging.getLogger(__name__)

__all__ = ["ImportPreview", "ImportRow", "TransactionImporter"]

# arch:deterministic — structural normalisation of a CSV header, not strategy.
# Aliases themselves are YAML; this only decides that "Trade Date" and
# "trade_date" are the same header.
_PUNCT = re.compile(r"[\s_\-./]+")


def _norm(header: str) -> str:
    return _PUNCT.sub(" ", str(header or "").strip().lower()).strip()


@dataclass
class ImportRow:
    """One CSV line, resolved or refused. Never both."""

    line_no: int
    raw: dict
    ok: bool = False
    reason: str = ""
    detail: str = ""
    external_ref: str = ""
    txn: Any = None
    already_imported: bool = False


@dataclass
class ImportPreview:
    """What a commit would do. Counts are real (Rule 20)."""

    rows: list[ImportRow] = field(default_factory=list)
    header_map: dict = field(default_factory=dict)
    unmapped_headers: list = field(default_factory=list)
    fatal: str = ""

    @property
    def importable(self) -> list[ImportRow]:
        return [r for r in self.rows if r.ok and not r.already_imported]

    @property
    def refused(self) -> list[ImportRow]:
        return [r for r in self.rows if not r.ok]

    @property
    def duplicates(self) -> list[ImportRow]:
        return [r for r in self.rows if r.already_imported]

    def as_dict(self) -> dict:
        return {
            "total_rows": len(self.rows),
            "importable": len(self.importable),
            "refused": len(self.refused),
            "already_imported": len(self.duplicates),
            "header_map": dict(self.header_map),
            "unmapped_headers": list(self.unmapped_headers),
            "fatal": self.fatal,
            "rows": [
                {
                    "line": r.line_no,
                    "ok": r.ok,
                    "reason": r.reason,
                    "detail": r.detail,
                    "already_imported": r.already_imported,
                    "external_ref": r.external_ref,
                }
                for r in self.rows
            ],
        }


class TransactionImporter:
    """Parse, preview, then commit. The preview writes nothing."""

    def __init__(self, *, ledger: Any, config: dict | None = None) -> None:
        self._ledger = ledger
        self._config = config or {}

    # ── Config ───────────────────────────────────────────────────────

    @property
    def _columns(self) -> dict:
        return dict(self._config.get("columns") or {})

    @property
    def _types(self) -> dict:
        return dict(self._config.get("types") or {})

    @property
    def _date_formats(self) -> list:
        return list(self._config.get("date_formats") or ["%Y-%m-%d"])

    @property
    def _decimal_style(self) -> str:
        return str(self._config.get("decimal_style") or "auto")

    # ── Header mapping ───────────────────────────────────────────────

    def map_headers(self, headers: list) -> tuple[dict, list, str]:
        """(field -> header, unmapped headers, fatal reason).

        A header matching two fields is FATAL rather than resolved by order:
        a file where `valuta` could mean settlement-date or currency must not
        be imported on a coin flip. The Swedish case is real — `valuta` is the
        settlement date in Avanza/Nordnet exports and the currency in others.
        """
        aliases: dict[str, str] = {}
        collisions: dict[str, list] = {}
        for field_name, words in self._columns.items():
            for word in words or []:
                key = _norm(word)
                if key in aliases and aliases[key] != field_name:
                    collisions.setdefault(key, [aliases[key]]).append(field_name)
                    continue
                aliases[key] = field_name

        mapping: dict[str, str] = {}
        unmapped: list[str] = []
        ambiguous: list[str] = []
        for header in headers or []:
            key = _norm(header)
            if key in collisions:
                ambiguous.append(f"{header} (could be {', '.join(collisions[key])})")
                continue
            target = aliases.get(key)
            if target is None:
                unmapped.append(header)
            elif target in mapping:
                ambiguous.append(f"{header} (already mapped to {target})")
            else:
                mapping[target] = header

        if ambiguous:
            return mapping, unmapped, (
                "ambiguous columns: " + "; ".join(ambiguous)
                + ". Rename one in the file, or add it to the mapping config."
            )
        for required in ("trade_date", "txn_type"):
            if required not in mapping:
                return mapping, unmapped, (
                    f"no column maps to `{required}`. Headers seen: "
                    f"{', '.join(str(h) for h in headers)}. Add your broker's "
                    f"spelling to transaction-import/config/mapping.yaml."
                )
        return mapping, unmapped, ""

    # ── Value parsing ────────────────────────────────────────────────

    def parse_date(self, value: str) -> str:
        raw = str(value or "").strip()
        if not raw:
            return ""
        for fmt in self._date_formats:
            try:
                return datetime.strptime(raw, fmt).date().isoformat()
            except ValueError:
                continue
        return ""

    def parse_decimal(self, value: str) -> Decimal | None:
        """Decimal-comma aware. Returns None for genuinely ambiguous input.

        `1,234` is 1234 in the US and 1.234 in Sweden, and both parse cleanly,
        so with `decimal_style: auto` a lone comma with exactly three trailing
        digits is REFUSED. Being wrong here is a factor-of-1000 error in a
        money column.
        """
        raw = str(value or "").strip().replace(" ", " ")
        if not raw:
            return None
        neg = raw.startswith("(") and raw.endswith(")")
        if neg:
            raw = raw[1:-1]
        raw = re.sub(r"[^\d,.\-+ ]", "", raw).strip()
        if not raw:
            return None
        style = self._decimal_style
        if style == "comma":
            raw = raw.replace(" ", "").replace(".", "").replace(",", ".")
        elif style == "point":
            raw = raw.replace(" ", "").replace(",", "")
        else:
            last_comma, last_dot = raw.rfind(","), raw.rfind(".")
            if last_comma >= 0 and last_dot >= 0:
                # Both present: the RIGHTMOST is the decimal separator.
                if last_comma > last_dot:
                    raw = raw.replace(" ", "").replace(".", "").replace(",", ".")
                else:
                    raw = raw.replace(" ", "").replace(",", "")
            elif last_comma >= 0:
                tail = raw[last_comma + 1:]
                if len(tail) == 3 and tail.isdigit():
                    return None  # ambiguous: 1,234
                raw = raw.replace(" ", "").replace(",", ".")
            else:
                raw = raw.replace(" ", "")
        try:
            out = Decimal(raw)
        except (InvalidOperation, ValueError):
            return None
        return -out if neg else out

    def map_type(self, value: str) -> str:
        want = _norm(value)
        if not want:
            return ""
        for txn_type, words in self._types.items():
            for word in words or []:
                if _norm(word) == want:
                    return txn_type
        return ""

    # ── Preview ──────────────────────────────────────────────────────

    async def preview(
        self, content: str, *, account_id: str, source: str = "",
    ) -> ImportPreview:
        """Parse and resolve every row. WRITES NOTHING."""
        out = ImportPreview()
        try:
            reader = csv.DictReader(io.StringIO(content))
            headers = list(reader.fieldnames or [])
        except Exception as exc:  # noqa: BLE001
            out.fatal = f"could not read the file as CSV: {exc}"
            return out
        if not headers:
            out.fatal = "the file has no header row"
            return out

        mapping, unmapped, fatal = self.map_headers(headers)
        out.header_map, out.unmapped_headers, out.fatal = mapping, unmapped, fatal
        if fatal:
            return out

        instruments = await self._instrument_index()
        for line_no, raw in enumerate(reader, start=2):
            out.rows.append(
                await self._resolve_row(
                    line_no, raw, mapping, instruments,
                    account_id=account_id, source=source,
                )
            )
        return out

    async def _resolve_row(
        self, line_no: int, raw: dict, mapping: dict, instruments: dict,
        *, account_id: str, source: str,
    ) -> ImportRow:
        from agntspace.investor.types import (
            TXN_EFFECTS,
            InvestorTransaction,
            RecordSource,
            TxnType,
        )

        row = ImportRow(line_no=line_no, raw=dict(raw))

        def cell(name: str) -> str:
            header = mapping.get(name)
            return str(raw.get(header, "") or "").strip() if header else ""

        trade_date = self.parse_date(cell("trade_date"))
        if not trade_date:
            row.reason = "unparseable_date"
            row.detail = (
                f"{cell('trade_date')!r} matches none of the configured date "
                f"formats. Guessing would shift trades by months."
            )
            return row

        type_word = cell("txn_type")
        mapped = self.map_type(type_word)
        if not mapped:
            row.reason = "unknown_type"
            row.detail = (
                f"{type_word!r} is not a transaction type this importer knows. "
                f"Add it under `types:` in the mapping config — guessing could "
                f"turn a withdrawal into a sale and invent a realised gain."
            )
            return row
        try:
            txn_type = TxnType(mapped)
        except ValueError:
            row.reason = "unknown_type"
            row.detail = f"mapping config names {mapped!r}, which is not a TxnType"
            return row

        instrument_id = ""
        symbol = cell("symbol")
        if TXN_EFFECTS[txn_type].requires_instrument:
            if not symbol:
                row.reason = "missing_instrument"
                row.detail = f"a {mapped} needs an instrument and the row names none"
                return row
            instrument_id = instruments.get(_norm(symbol), "")
            if not instrument_id:
                row.reason = "unknown_instrument"
                row.detail = (
                    f"no instrument in this book matches {symbol!r}. Add it "
                    f"first — creating one here would turn a typo in the file "
                    f"into a holding."
                )
                return row

        numbers: dict[str, str] = {}
        for name in ("quantity", "unit_price", "gross_amount", "fees", "tax_withheld"):
            text = cell(name)
            if not text:
                continue
            value = self.parse_decimal(text)
            if value is None:
                row.reason = "ambiguous_number"
                row.detail = (
                    f"{name} {text!r} could be read two ways (decimal comma vs "
                    f"thousands separator). Set `decimal_style` in the mapping "
                    f"config to say which."
                )
                return row
            numbers[name] = str(abs(value) if name == "quantity" else value)

        external_ref = cell("external_ref") or self._content_ref(
            account_id, trade_date, mapped, symbol, numbers,
        )
        row.external_ref = external_ref
        if await self._already_imported(external_ref):
            row.ok = True
            row.already_imported = True
            row.reason = "already_imported"
            row.detail = "a transaction with this reference is already in the ledger"
            return row

        row.txn = InvestorTransaction(
            txn_id="",
            account_id=account_id,
            txn_type=txn_type,
            trade_date=trade_date,
            settle_date=self.parse_date(cell("settle_date")),
            instrument_id=instrument_id,
            quantity=numbers.get("quantity", "0"),
            unit_price=numbers.get("unit_price", ""),
            gross_amount=numbers.get("gross_amount", ""),
            fees=numbers.get("fees", "0"),
            tax_withheld=numbers.get("tax_withheld", "0"),
            currency=cell("currency"),
            # `source` is a RecordSource ENUM, not a free string — a
            # made-up value writes rows that raise on the way back OUT.
            source=RecordSource.IMPORT,
            external_ref=external_ref,
            note=(f"Imported from {source}" if source else "CSV import"),
        )
        row.ok = True
        return row

    # ── Commit ───────────────────────────────────────────────────────

    async def commit(self, preview: ImportPreview) -> dict:
        """Write exactly what the preview said was importable.

        Re-checks `already_imported` per row rather than trusting the preview,
        because a preview can be minutes old and two imports of the same file
        can overlap. Cheap, and the failure it prevents is a duplicated book.
        """
        written, failed, skipped = 0, [], 0
        for row in preview.importable:
            if await self._already_imported(row.external_ref):
                skipped += 1
                continue
            try:
                await self._ledger.record_transaction(row.txn)
                written += 1
            except Exception as exc:  # noqa: BLE001 — report per row, keep going
                failed.append({"line": row.line_no, "error": str(exc)})
        # THE COUNTS MUST ADD UP TO THE FILE. Duplicates are caught during
        # preview, so they never reach `importable` and `skipped` above stays
        # 0 on a re-import — which left a report saying "wrote 0 of 3, 1
        # refused" and no account of the other two. A reader would reasonably
        # conclude rows had vanished. `already_imported` closes the arithmetic:
        # written + failed + refused + already_imported == total_rows.
        return {
            "written": written,
            "failed": failed,
            "skipped_duplicate": skipped,
            "already_imported": len(preview.duplicates) + skipped,
            # Named so a caller can say "12 of 20" instead of implying 12 was
            # everything there was (Rule 20).
            "refused": len(preview.refused),
            "total_rows": len(preview.rows),
        }

    # ── Helpers ──────────────────────────────────────────────────────

    @staticmethod
    def _content_ref(
        account_id: str, trade_date: str, txn_type: str, symbol: str, numbers: dict,
    ) -> str:
        """A deterministic id for a file that carries none of its own.

        Deliberately built from the row's ECONOMIC content, so the same trade
        re-exported with different column order or spacing hashes the same.
        Two genuinely identical trades on one day collide — that is the known
        cost, and it errs toward not double-importing.
        """
        parts = [account_id, trade_date, txn_type, _norm(symbol)]
        parts += [f"{k}={numbers.get(k, '')}" for k in sorted(numbers)]
        digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:16]
        return f"csv:{digest}"

    async def _already_imported(self, external_ref: str) -> bool:
        if not external_ref:
            return False
        try:
            found = await self._ledger.count_transactions(external_ref=external_ref)
            return int(found) > 0
        except Exception:  # noqa: BLE001 — unknown means DO NOT write
            log.debug("duplicate check failed for %s", external_ref, exc_info=True)
            return True

    async def _instrument_index(self) -> dict:
        """symbol/isin -> instrument_id, normalised for matching."""
        index: dict[str, str] = {}
        offset = 0
        while True:
            page = await self._ledger.list_instruments(limit=200, offset=offset)
            rows = page.get("items") if isinstance(page, dict) else page
            rows = rows or []
            for ins in rows:
                for token in (
                    getattr(ins, "symbol", ""),
                    getattr(ins, "isin", ""),
                    getattr(ins, "name", ""),
                ):
                    if token:
                        index.setdefault(_norm(token), ins.instrument_id)
            if not (isinstance(page, dict) and page.get("has_more")):
                break
            offset += len(rows)
        return index
