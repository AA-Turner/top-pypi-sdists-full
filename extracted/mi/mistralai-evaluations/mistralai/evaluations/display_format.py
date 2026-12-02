from __future__ import annotations

import json
import math
import re
from collections.abc import Callable, Sequence
from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal, localcontext
from typing import Annotated, Literal, get_args

from pydantic import BaseModel, Field, JsonValue, StringConstraints, model_validator

from mistralai.evaluations.run_metrics import DirectionName, MetricName

DisplayFormat = Literal["number", "percent", "integer"]

MAX_DISPLAY_DECIMALS = 10
MAX_DISPLAY_UNIT_LENGTH = 20


class Display(BaseModel):
    """How AI Studio renders an evaluator's numeric values (scores, statistics, goal thresholds).

    Display only: the stored values and the statistics computed from them do not change.

    - ``format``: ``"percent"`` reads the value as a fraction (0.6341 renders as 63.4%),
      ``"integer"`` rounds it, ``"number"`` renders it as a decimal number. ``None`` keeps
      the default rendering.
    - ``unit``: a free suffix appended to the value, such as ``"s"``, ``"ms"`` or ``"chars"``. Not allowed
      with ``"percent"``, whose ``%`` is already the unit.
    - ``decimals``: the number of decimals (``"number"`` and ``"percent"``; percent defaults to 1).

    - ``metric`` (``RunEvaluator`` only): the name of the score metric this format applies to. A ``Display``
      without ``metric`` formats the main value and is the default format of every metric.

    Counts (sample counts, statistic ``count``, and the ``sum`` of a percent evaluator) are never formatted.
    """

    format: DisplayFormat | None = None
    unit: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_DISPLAY_UNIT_LENGTH)]
        | None
    ) = None
    decimals: Annotated[int, Field(ge=0, le=MAX_DISPLAY_DECIMALS)] | None = None
    metric: MetricName | None = None

    @model_validator(mode="after")
    def _no_unit_with_percent(self) -> Display:
        if self.format == "percent" and self.unit is not None:
            msg = 'unit is not allowed with format="percent"'
            raise ValueError(msg)
        return self


DEFAULT_PERCENT_DECIMALS = 1
# The decimals AI Studio shows for a number without a display format.
DEFAULT_DECIMALS = 4

_KNOWN_FORMATS: frozenset[str] = frozenset(get_args(DisplayFormat))
# Classification statistics (precision, recall, f1, f1_macro, ...) are ratios over label pairs, not on the
# scores' scale.
_CLASSIFICATION_STATISTIC = re.compile(r"^(precision|recall|f1)(_[a-z]+)?$")


# AI Studio formats numbers with JavaScript, so these helpers reproduce JavaScript's own rendering:
# Python's str() and format() differ on integers (1.0), on ties (f"{0.125:.2f}" is "0.12", toFixed gives
# "0.13") and on exponents.


def _js_string(value: float) -> str:
    """``String(value)`` in JavaScript."""
    if math.isnan(value):
        return "NaN"
    if math.isinf(value):
        return "Infinity" if value > 0 else "-Infinity"
    if value == 0:
        return "0"
    exact = Decimal(repr(value))
    if 1e-6 <= abs(value) < 1e21:
        text = format(exact, "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
    sign, digits, exponent = exact.normalize().as_tuple()
    mantissa = "".join(str(digit) for digit in digits)
    power = int(exponent) + len(mantissa) - 1
    body = mantissa[0] + (f".{mantissa[1:]}" if len(mantissa) > 1 else "")
    return f"{'-' if sign else ''}{body}e{'+' if power >= 0 else '-'}{abs(power)}"


def _js_to_fixed(value: float, decimals: int) -> str:
    """``value.toFixed(decimals)`` in JavaScript: ties round away from zero, on the exact binary value."""
    if not math.isfinite(value) or abs(value) >= 1e21:
        return _js_string(value)
    with localcontext() as context:
        context.prec = 100
        rounded = Decimal(abs(value)).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)
    return f"{'-' if value < 0 else ''}{rounded:f}"


def _js_round(value: float) -> str:
    """``String(Math.round(value))`` in JavaScript: ties round up (toward +infinity)."""
    if not math.isfinite(value) or abs(value) >= 2**52:
        return _js_string(value)
    with localcontext() as context:
        context.prec = 100
        rounded = (Decimal(value) + Decimal("0.5")).to_integral_value(rounding=ROUND_FLOOR)
    return _js_string(float(rounded))


def _default_score_number(value: float) -> str:
    # Without a display format, AI Studio shows a score's integers verbatim and other numbers with 4 decimals.
    if math.isfinite(value) and value.is_integer():
        return _js_string(value)
    return _js_to_fixed(value, DEFAULT_DECIMALS)


def _default_statistic_number(value: float) -> str:
    # Without a display format, AI Studio shows a statistic with at most 4 decimals, trailing zeros dropped.
    return _js_string(float(_js_to_fixed(value, DEFAULT_DECIMALS)))


def _format_with(value: float, display: Display | None, default: Callable[[float], str]) -> str:
    # A format this SDK does not know (sent by a newer backend) leaves the whole display aside, unit included.
    if (
        display is None
        or not math.isfinite(value)
        or (display.format is not None and display.format not in _KNOWN_FORMATS)
    ):
        return default(value)
    if display.format == "percent":
        decimals = DEFAULT_PERCENT_DECIMALS if display.decimals is None else display.decimals
        body = f"{_js_to_fixed(value * 100, decimals)}%"
    elif display.format == "integer":
        body = _js_round(value)
    elif display.format == "number" and display.decimals is not None:
        body = _js_to_fixed(value, display.decimals)
    else:
        # Without a format, decimals do not apply.
        body = default(value)
    return f"{body} {display.unit}" if display.unit else body


def format_score_value(value: JsonValue, display: Display | None) -> str:
    """A score value as AI Studio shows it (a score cell, a run score card)."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return _format_with(float(value), display, _default_score_number)
    if isinstance(value, str):
        return value
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


def format_statistic_value(value: float | None, display: Display | None) -> str:
    """A number on a score's scale (a statistic, a run evaluator metric, a goal threshold) as AI Studio shows
    it. ``None`` (not evaluable) reads as a dash."""
    if value is None:
        return "-"
    return _format_with(float(value), display, _default_statistic_number)


def statistic_display(statistic: str, display: Display | None) -> Display | None:
    """The display a statistic takes: none for counts (``count``, and the ``sum`` of a percent evaluator, a
    number of successes) and classification ratios, the evaluator's otherwise."""
    if statistic == "count" or _CLASSIFICATION_STATISTIC.match(statistic):
        return None
    if statistic == "sum" and display is not None and display.format == "percent":
        return None
    return display


def main_display(displays: Sequence[Display]) -> Display | None:
    """The format of the main value, also the default of every metric: the entry without ``metric``."""
    return next((display for display in displays if display.metric is None), None)


def metric_display(displays: Sequence[Display], metric: str) -> Display | None:
    """A metric's format: its own entry, else the main value's."""
    return next((display for display in displays if display.metric == metric), None) or main_display(displays)


class EvaluatorFormatting:
    """Reads an evaluator's values as AI Studio shows them, and which way each one improves.

    Shared by the evaluators you declare (``Evaluator``, ``RunEvaluator``) and the ones the API returns
    (``EvaluatorResponse``)."""

    def _display_list(self) -> Sequence[Display]:
        raise NotImplementedError

    def _value_direction(self) -> DirectionName | None:
        raise NotImplementedError

    def _metric_direction(self, metric: str) -> DirectionName | None:
        return None

    def format_score(self, value: JsonValue) -> str:
        """A score value as AI Studio shows it: ``format_score(0.8995)`` is ``"90.0%"`` for a percent evaluator."""
        return format_score_value(value, main_display(self._display_list()))

    def format_statistic(self, statistic: str, value: float | None) -> str:
        """A statistic of this evaluator by id (``"avg"``, ``"sum"``, ``"p95"``...) as AI Studio shows it:
        ``format_statistic("sum", 3.950898)`` is ``"3.9509 USD"``. Counts and classification ratios are not
        formatted; ``None`` (not evaluable) reads as ``"-"``."""
        return format_statistic_value(value, statistic_display(statistic, main_display(self._display_list())))

    def format_metric(self, metric: str, value: float) -> str:
        """A run evaluator score metric as AI Studio shows it, with its own display or else the value's."""
        return format_statistic_value(value, metric_display(self._display_list(), metric))

    def direction_of(self, metric: str | None = None) -> DirectionName | None:
        """Which way the main value (``metric=None``) or a run evaluator metric improves, as AI Studio colors
        it: ``"maximize"``, ``"minimize"``, or ``None`` when not declared."""
        if metric is None:
            return self._value_direction()
        return self._metric_direction(metric)
