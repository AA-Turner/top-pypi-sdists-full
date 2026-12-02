"""Decimal-string money and quantity arithmetic — pure, no I/O, no clock.

The shared primitive that ``finance/types.py:13`` and ``finance/ledger.py:22``
have both referenced as "``money.py`` (Phase 1.2)" since they were written. It
lives in ``infra/`` rather than ``finance/`` so that ``investor`` and ``finance``
can both reach it without importing each other — the same placement rationale as
``infra/bayesian.py`` and ``infra/timezone.py``.

Design notes, in the order they matter:

- **Amounts are canonical decimal strings.** ``Decimal`` does not survive a JSON
  round-trip and ``float`` loses precision after a few thousand additions. The
  wire/DB/frontmatter format is always a string; ``Decimal`` is used strictly for
  the arithmetic in between.

- **Precision is a PARAMETER, never a constant.** ``finance/ledger.py``
  hard-codes ``f"{value:.2f}"`` on every path, which is correct for a receipt
  total and silently destructive for everything else: fractional shares
  (``0.4271`` → ``"0.43"``), crypto quantities (8 dp), unit prices and FX rates
  (6–8 dp), and zero-decimal currencies where ``"1500.00"`` JPY is not merely
  ugly but wrong. That function keeps its behaviour; new callers use this module.

- **``parse()`` RAISES; it does not return zero.** This is the deliberate
  divergence from ``_normalize_amount``, which returns ``"0.00"`` on any parse
  failure. A silent zero is survivable for a receipt total that an auditor
  re-checks at reconcile time. It is catastrophic for a share price, an FX rate,
  or a cost basis, where nothing downstream will ever catch it and the resulting
  number looks entirely plausible (Rule 16). Callers that genuinely want the
  lenient behaviour use ``try_parse()`` and handle ``None`` explicitly.

- **Money is Decimal; ratios are float.** A return, a Sharpe ratio and a weight
  are dimensionless — ``Decimal`` there is theatre. The bug this module guards is
  the *reverse* leak: converting a float ratio back into a currency amount. Do
  that via ``from_float()``, which goes through ``Decimal(str(x))`` and an
  explicit quantize, never ``Decimal(some_float)``.

- **``Money`` has no silent cross-currency addition.** ``Money("1", "USD") +
  Money("1", "SEK")`` raises ``CurrencyMismatchError``. The type system is what
  prevents ``usd_total + sek_total``, not a code review. Converting between
  currencies is ``infra/fx.py``'s job and always carries a rate, a date and a
  source.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Final

__all__ = [
    "CurrencyMismatchError",
    "DEFAULT_PRECISION",
    "GROUPED",
    "Money",
    "STRICT",
    "MoneyError",
    "MoneyParseError",
    "add",
    "allocate",
    "compare",
    "div",
    "fmt",
    "fmt_money",
    "fmt_qty",
    "from_float",
    "is_zero",
    "mul",
    "negate",
    "parse",
    "precision_for",
    "resolve_separators",
    "sub",
    "total",
    "try_parse",
]


class MoneyError(ValueError):
    """Base class for every failure this module raises."""


class MoneyParseError(MoneyError):
    """A value could not be parsed as a decimal amount.

    Deliberately an exception rather than a zero return. See the module
    docstring — a silently-zeroed price is a Rule 16 fabrication that nothing
    downstream can detect.
    """


class CurrencyMismatchError(MoneyError):
    """An arithmetic operation mixed two currencies without an explicit FX step."""


DEFAULT_PRECISION: Final[int] = 2

# Separator policies for resolve_separators / parse. See resolve_separators for
# why this must be the caller's decision rather than a heuristic's guess.
STRICT: Final[str] = "strict"    # machine-formatted: a lone separator is decimal
GROUPED: Final[str] = "grouped"  # human/OCR: a lone separator may be a thousands group

# ISO 4217 minor units. Only the exponent-0 and exponent-3 currencies are listed;
# everything else is the exponent-2 default. This is a published standard with
# fixed values, not a preference a user would reasonably want configured, so it
# is code rather than skill YAML.
_ZERO_DECIMAL: Final[frozenset[str]] = frozenset(  # arch:deterministic — ISO 4217 minor units, a published standard with fixed values
    {
        "BIF", "CLP", "DJF", "GNF", "ISK", "JPY", "KMF", "KRW",
        "PYG", "RWF", "UGX", "UYI", "VND", "VUV", "XAF", "XOF", "XPF",
    }
)
_THREE_DECIMAL: Final[frozenset[str]] = frozenset(  # arch:deterministic — ISO 4217 minor units, a published standard with fixed values
    {"BHD", "IQD", "JOD", "KWD", "LYD", "OMR", "TND"}
)

# Guard rail for precision arguments. Above ~18 dp a Decimal string stops being a
# meaningful money or quantity and usually signals a units bug upstream.
_MAX_PRECISION: Final[int] = 18


def precision_for(currency: str) -> int:
    """Minor-unit count for an ISO 4217 code. Unknown codes get the 2 dp default.

    ``precision_for("JPY") == 0``, ``precision_for("KWD") == 3``,
    ``precision_for("SEK") == 2``. An empty or unrecognised code returns the
    default rather than raising, because a currency this module has never heard
    of is far more likely to be a new ISO code than a bug.
    """
    code = (currency or "").strip().upper()
    if code in _ZERO_DECIMAL:
        return 0
    if code in _THREE_DECIMAL:
        return 3
    return DEFAULT_PRECISION


def _check_precision(precision: int) -> int:
    if not isinstance(precision, int) or isinstance(precision, bool):
        raise MoneyError(f"precision must be an int, got {type(precision).__name__}")
    if precision < 0 or precision > _MAX_PRECISION:
        raise MoneyError(f"precision must be 0..{_MAX_PRECISION}, got {precision}")
    return precision


def resolve_separators(s: str, *, policy: str = STRICT) -> str:
    """Resolve thousands-vs-decimal in a string of digits + ``.`` + ``,``.

    Returns a plain ``Decimal``-parseable string (digits + at most one ``.``).

    Two cases are unambiguous and are resolved identically under either policy:

    - **Both ``.`` and ``,`` present** → the one that appears LAST is the decimal
      separator; the other is a thousands group. ``"1.399,80"`` (EU) → ``1399.80``;
      ``"1,399.80"`` (US) → ``1399.80``.
    - **One separator, appearing more than once** → it is a thousands group
      (``"1.234.567"`` / ``"1,234,567"`` → ``1234567``).

    **A single separator appearing once with exactly three trailing digits is
    genuinely ambiguous** and no heuristic can settle it: ``"10.628"`` is ten
    thousand six hundred twenty-eight to a Swedish receipt and 10.628 to an FX
    feed. Both readings are correct for their source, so the caller declares
    which world it is in:

    - ``STRICT`` (default) — a lone separator is ALWAYS a decimal point.
      ``"10.628"`` → ``10.628``. Correct for machine-formatted input: broker
      CSVs, market-data APIs, FX rates, quantities. Anything that has already
      been through a serializer.
    - ``GROUPED`` — a lone separator is a thousands group when it sits in a valid
      grouping position (exactly 3 trailing digits, a 1-3 digit head not starting
      with ``0``). ``"10.628"`` → ``10628``. Correct for human/OCR input, where
      ``"1.399 kr"`` means 1399. This is ``finance/ledger.py``'s world and it
      passes this policy explicitly.

    Defaulting to ``STRICT`` is the safer failure: reading a grouped ``"1.399"``
    as 1.399 understates by 1000 and looks obviously wrong next to its
    neighbours, whereas reading a price ``"10.628"`` as 10628 overstates by 1000
    and looks like a plausible portfolio value.

    Promoted here from ``finance/ledger.py``, which now imports it, so the two
    subsystems cannot grow divergent copies — the same consolidation the five
    hand-rolled ``_slugify`` implementations needed.

    **The leading-zero guard in GROUPED is a fix, not a port.** The original
    accepted any 1-3 digit head, so ``"0.500"`` matched the grouping branch and
    parsed as ``500`` — a factor of 1000, live in finance today. No thousands
    group is ever written with a leading-zero head, so the guard costs nothing.
    """
    if policy not in (STRICT, GROUPED):
        raise MoneyError(f"unknown separator policy: {policy!r}")
    has_dot = "." in s
    has_comma = "," in s
    if has_dot and has_comma:
        if s.rfind(",") > s.rfind("."):
            return s.replace(".", "").replace(",", ".")  # EU: 1.399,80 → 1399.80
        return s.replace(",", "")                          # US: 1,399.80 → 1399.80
    sep = "." if has_dot else "," if has_comma else ""
    if not sep:
        return s
    if s.count(sep) > 1:
        return s.replace(sep, "")                          # 1,234,567 → 1234567
    whole, _, frac = s.partition(sep)
    if (
        policy == GROUPED
        and len(frac) == 3
        and 1 <= len(whole) <= 3
        and whole.isdigit()
        and not whole.startswith("0")
    ):
        return whole + frac                                # 1.399 / 1,399 → 1399
    return s if sep == "." else f"{whole}.{frac}"          # decimal


def parse(
    raw: str | int | Decimal, *, field: str = "", policy: str = STRICT
) -> Decimal:
    """Parse a locale-formatted amount into an exact ``Decimal``.

    Accepts what actually arrives from LLM extraction, broker CSVs and legacy DB
    columns: currency symbols and codes, ASCII/NBSP/thin-space thousands
    separators, EU and US grouping, accounting parentheses and the Unicode minus.

    ``policy`` decides the one genuinely ambiguous case — a lone separator with
    three trailing digits. It defaults to ``STRICT`` (``"10.628"`` is 10.628),
    which is right for the machine-formatted input this module's callers handle.
    Human/OCR input passes ``GROUPED``. See ``resolve_separators``.

    ``float`` is rejected outright. A float has already lost the precision this
    module exists to preserve, and accepting one here would make the loss
    invisible at the boundary where it is still fixable — use ``from_float()``
    when converting a genuine ratio, which forces the intent to be explicit.

    Raises ``MoneyParseError`` on anything unparseable. ``field`` is echoed into
    the message so a failure names the column it came from.
    """
    where = f" for {field}" if field else ""

    if isinstance(raw, bool):  # bool is an int subclass; never a monetary value
        raise MoneyParseError(f"cannot parse a bool as an amount{where}")
    if isinstance(raw, Decimal):
        if not raw.is_finite():
            raise MoneyParseError(f"non-finite Decimal{where}: {raw!r}")
        return raw
    if isinstance(raw, int):
        return Decimal(raw)
    if isinstance(raw, float):
        raise MoneyParseError(
            f"refusing to parse a float{where}: {raw!r} — precision is already "
            "lost. Use from_float() if this is a converted ratio."
        )
    if raw is None:
        raise MoneyParseError(f"cannot parse None as an amount{where}")

    text = str(raw).strip()
    if not text:
        raise MoneyParseError(f"empty amount{where}")

    # Negative if a leading minus (ASCII '-' or Unicode minus U+2212) or
    # accounting parentheses wrap the value ("(12,50)" → -12.50).
    negative = text.startswith(("-", "−")) or (
        text.startswith("(") and text.endswith(")")
    )
    # Keep only digits and the two separator characters. One pass drops currency
    # symbols/codes ($ € £ kr SEK), ALL whitespace (incl. U+00A0 / U+202F used as
    # thousands separators in sv/fr/de), the sign, and stray letters.
    seps = "".join(ch for ch in text if ch.isdigit() or ch in ".,")
    if not seps:
        raise MoneyParseError(f"no digits in amount{where}: {text!r}")
    try:
        value = Decimal(resolve_separators(seps, policy=policy) or "0")
    except InvalidOperation as exc:
        raise MoneyParseError(f"unparseable amount{where}: {text!r}") from exc
    return -value if negative else value


def try_parse(
    raw: str | int | Decimal, *, field: str = "", policy: str = STRICT
) -> Decimal | None:
    """``parse()`` that returns ``None`` instead of raising.

    For the genuinely optional case — an empty spreadsheet cell, a nullable
    column. The ``None`` must be handled; it must never be coerced to zero on a
    valuation path.
    """
    try:
        return parse(raw, field=field, policy=policy)
    except MoneyParseError:
        return None


def from_float(value: float, *, precision: int) -> Decimal:
    """Convert a float ratio into a Decimal at an explicit precision.

    The only sanctioned float → money crossing. Goes via ``Decimal(str(value))``
    rather than ``Decimal(value)``, which would faithfully reproduce the binary
    representation error (``Decimal(0.1)`` is ``0.1000000000000000055511...``).
    """
    _check_precision(precision)
    if value != value or value in (float("inf"), float("-inf")):  # NaN / inf
        raise MoneyParseError(f"non-finite float: {value!r}")
    return _quantize(Decimal(str(value)), precision)


def _quantize(value: Decimal, precision: int) -> Decimal:
    """Round half-up to ``precision`` decimal places.

    Half-up rather than Python's default banker's rounding: it is the
    conventional money rule and the one a user checking the arithmetic by hand
    will expect. ``finance/ledger.py`` keeps its existing ``f"{x:.2f}"``
    formatting (half-even) — this module makes no claim on that path.
    """
    exp = Decimal(1).scaleb(-precision)
    return value.quantize(exp, rounding=ROUND_HALF_UP)


def fmt(value: Decimal | str | int, *, precision: int) -> str:
    """Canonical decimal string at ``precision`` places. ``"42.50"``, never ``"42.5"``."""
    _check_precision(precision)
    return f"{_quantize(parse(value), precision):.{precision}f}"


def fmt_money(value: Decimal | str | int, currency: str) -> str:
    """Canonical string at the currency's own ISO 4217 precision."""
    return fmt(value, precision=precision_for(currency))


def fmt_qty(value: Decimal | str | int, *, precision: int) -> str:
    """Canonical string for an instrument quantity.

    Distinct from ``fmt_money`` only in intent — a quantity is dimensionless and
    carries the instrument's precision (0 for most equities, 8 for crypto), never
    a currency's. Keeping the two named separately is what stops a share count
    from being silently rounded to a currency's 2 dp.
    """
    return fmt(value, precision=precision)


def add(a: Decimal | str | int, b: Decimal | str | int, *, precision: int) -> str:
    """``a + b`` as a canonical string."""
    _check_precision(precision)
    return fmt(parse(a) + parse(b), precision=precision)


def sub(a: Decimal | str | int, b: Decimal | str | int, *, precision: int) -> str:
    """``a - b`` as a canonical string."""
    _check_precision(precision)
    return fmt(parse(a) - parse(b), precision=precision)


def mul(a: Decimal | str | int, b: Decimal | str | int, *, precision: int) -> str:
    """``a * b`` as a canonical string.

    Multiplication is where precision is actually lost — ``qty × unit_price``
    routinely produces more places than either operand. Rounding once, here, at a
    stated precision beats letting an un-rounded product propagate.
    """
    _check_precision(precision)
    return fmt(parse(a) * parse(b), precision=precision)


def div(a: Decimal | str | int, b: Decimal | str | int, *, precision: int) -> str:
    """``a / b`` as a canonical string. Raises on division by zero.

    Never returns zero or infinity for a zero divisor — a cost basis divided by a
    zero quantity is a bug in the caller, and answering it with a number hides
    that bug behind a plausible value.
    """
    _check_precision(precision)
    divisor = parse(b)
    if divisor == 0:
        raise MoneyError("division by zero")
    return fmt(parse(a) / divisor, precision=precision)


def negate(a: Decimal | str | int, *, precision: int) -> str:
    """``-a`` as a canonical string."""
    _check_precision(precision)
    return fmt(-parse(a), precision=precision)


def total(values: Iterable[Decimal | str | int], *, precision: int) -> str:
    """Exact sum of a sequence of amounts.

    Summed in ``Decimal`` and rounded once at the end, so a thousand-row ledger
    total does not accumulate a thousand rounding errors.
    """
    _check_precision(precision)
    acc = Decimal(0)
    for v in values:
        acc += parse(v)
    return fmt(acc, precision=precision)


def is_zero(a: Decimal | str | int) -> bool:
    """True when the amount is exactly zero, whatever its formatting."""
    return parse(a) == 0


def compare(a: Decimal | str | int, b: Decimal | str | int) -> int:
    """``-1`` / ``0`` / ``1``. Compares by value, so ``"42.5" == "42.50"``."""
    lhs, rhs = parse(a), parse(b)
    return -1 if lhs < rhs else (1 if lhs > rhs else 0)


def allocate(
    amount: Decimal | str | int,
    weights: Sequence[Decimal | str | int],
    *,
    precision: int,
) -> list[str]:
    """Split ``amount`` across ``weights`` so the parts sum EXACTLY to the whole.

    Largest-remainder apportionment: floor every share to ``precision``, then hand
    the leftover minor units out one at a time to the largest fractional parts.
    Ties break on the larger exact share, then on the lower index, so the result
    is deterministic for identical inputs.

    This is the function that keeps a pro-rata allocation from leaking öre. A
    naive ``round(total * w / sum_w)`` per slice does not sum back to the total,
    and once the parts stop tying out to the whole, every reconciliation
    downstream inherits an unexplainable residual.

    Used for allocating sale proceeds across consumed tax lots, fees across line
    items, and a fund's value across its look-through constituents.

    Weights must be non-negative and must not all be zero — an undefined split is
    an error, not a reason to fall back to an equal division nobody asked for.
    """
    _check_precision(precision)
    if not weights:
        raise MoneyError("cannot allocate across an empty weight sequence")

    parsed_weights = [parse(w, field=f"weights[{i}]") for i, w in enumerate(weights)]
    if any(w < 0 for w in parsed_weights):
        raise MoneyError("allocation weights must be non-negative")
    weight_sum = sum(parsed_weights, Decimal(0))
    if weight_sum == 0:
        raise MoneyError("allocation weights sum to zero")

    scale = Decimal(10) ** precision
    signed_units = (parse(amount) * scale).quantize(Decimal(1), rounding=ROUND_HALF_UP)
    sign = -1 if signed_units < 0 else 1
    units = int(abs(signed_units))

    exact = [Decimal(units) * w / weight_sum for w in parsed_weights]
    base = [int(e.to_integral_value(rounding=ROUND_DOWN)) for e in exact]
    remainder = units - sum(base)

    # 0 <= remainder < len(weights): every discarded fraction is < 1 unit.
    order = sorted(
        range(len(parsed_weights)),
        key=lambda i: (-(exact[i] - base[i]), -exact[i], i),
    )
    for i in order[:remainder]:
        base[i] += 1

    if sum(base) != units:  # pragma: no cover — arithmetic invariant
        raise MoneyError(
            f"allocation did not reconcile: {sum(base)} != {units} minor units"
        )

    return [fmt(Decimal(sign * u) / scale, precision=precision) for u in base]


@dataclass(frozen=True, slots=True)
class Money:
    """An amount bound to its currency.

    The point of the type is what it *refuses*: there is no cross-currency
    addition. ``Money("100", "USD") + Money("100", "SEK")`` raises rather than
    producing a meaningless 200. Conversion is ``infra/fx.py``'s job, and it
    always carries a rate, a rate date and a source, because a converted total
    without those is a fabricated number (Rule 16).

    ``amount`` is always canonical at the currency's ISO 4217 precision, so two
    ``Money`` values that are numerically equal are also structurally equal and
    compare correctly as dataclasses.
    """

    amount: str
    currency: str

    @classmethod
    def of(cls, value: Decimal | str | int, currency: str) -> Money:
        """Build from any parseable value, normalising both fields."""
        code = (currency or "").strip().upper()
        if not code:
            raise MoneyError("Money requires an ISO 4217 currency code")
        return cls(amount=fmt_money(value, code), currency=code)

    @classmethod
    def zero(cls, currency: str) -> Money:
        return cls.of(0, currency)

    @property
    def decimal(self) -> Decimal:
        return parse(self.amount)

    @property
    def precision(self) -> int:
        return precision_for(self.currency)

    def _same_currency(self, other: Money) -> None:
        if self.currency != other.currency:
            raise CurrencyMismatchError(
                f"cannot combine {self.currency} and {other.currency} without an "
                "explicit FX conversion — see infra/fx.py"
            )

    def __add__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._same_currency(other)
        return Money.of(self.decimal + other.decimal, self.currency)

    def __sub__(self, other: Money) -> Money:
        if not isinstance(other, Money):
            return NotImplemented
        self._same_currency(other)
        return Money.of(self.decimal - other.decimal, self.currency)

    def __neg__(self) -> Money:
        return Money.of(-self.decimal, self.currency)

    def scaled(self, factor: Decimal | str | int) -> Money:
        """Multiply by a dimensionless factor (a quantity, a weight, an FX rate).

        Deliberately a named method rather than ``__mul__``: at a call site,
        ``price.scaled(qty)`` says which operand is the money and which is the
        multiplier, where ``price * qty`` does not.
        """
        return Money.of(self.decimal * parse(factor), self.currency)

    def is_zero(self) -> bool:
        return self.decimal == 0

    def __str__(self) -> str:
        return f"{self.amount} {self.currency}"
