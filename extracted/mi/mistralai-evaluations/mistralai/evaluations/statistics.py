import math
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Literal

from pydantic import BaseModel, model_validator
from pydantic.types import JsonValue

from mistralai.evaluations.statistic import (
    DEFAULT_NUMERIC_STATISTIC_KINDS,
    ClassificationStatisticSpec,
    PassStatisticSpec,
    PercentileStatisticSpec,
    SimpleNumericStatisticSpec,
    StatisticSpec,
    default_numeric_statistics,
    weighted_avg_id,
)

# Above this many distinct classes an N×N confusion matrix is unrenderable and can freeze the eval
# page, so we omit the matrix past this limit (the scalar metrics stay valid). Mirrored in the
# backend and the console frontend.
MAX_CONFUSION_MATRIX_LABELS = 25


class ScalarStatisticValue(BaseModel):
    """A single scalar run-level statistic: its canonical id and numeric value.

    ``value`` is ``None`` when the statistic is not evaluable — e.g. a ``sum`` or percentile over an
    empty numeric sample. A declared ``count`` is always evaluable and is ``0`` on an empty sample.

    The ``type`` discriminator lets future result shapes (e.g. a categorical ``categories`` or a
    ``distribution``) join a union without overloading this model; consumers dispatch on ``type``.
    """

    type: Literal["scalar"] = "scalar"
    id: str
    value: float | None = None
    # Number of scores that fed this statistic, set only when it can differ from the evaluator's
    # ``sample_count``: a weighted ``avg`` leaves out the scores without a valid weight.
    sample_count: int | None = None


# The computed-value contract. Only the scalar variant ships in V1; future categorical shapes join
# this as a discriminated union keyed by ``type``.
StatisticValue = ScalarStatisticValue


class HistogramBin(BaseModel):
    """One bin of a numeric evaluator's score histogram: the scores from ``start`` up to ``end``.

    A bin includes ``start`` and excludes ``end``, except the last bin, which includes ``end``. The
    first and last bins also count the scores below and above the range.
    """

    start: float
    end: float
    count: int


class NumericStatistics(BaseModel):
    type: Literal["numeric"] = "numeric"
    # Authoritative, ordered, subset-capable declared statistics. The first entry is the headline.
    # ``None`` marks an old-shape payload with no persisted declaration — new clients synthesize the
    # canonical list from the legacy projection below (see :func:`effective_statistic_values`). An
    # explicit empty declaration is ``[]`` (no user-facing statistics), never ``None``.
    values: list[StatisticValue] | None = None
    # Successful, non-null numeric scores that fed the computation. ``0`` on an empty sample.
    sample_count: int = 0
    # Deprecated compatibility projection kept so older SDKs can still deserialize the run. New
    # clients and the frontend treat ``values`` as authoritative and never surface these as declared
    # statistics. ``None`` when there is no numeric sample to project.
    avg: float | None = None
    min: float | None = None
    max: float | None = None
    std: float | None = None
    count: int = 0
    # Coverage counters, in scores: ``expected_count`` is records x generations x the evaluator's
    # ``num_scores`` at this scope; a task error loses every score of its generation, a scorer error one
    # score. ``None`` on statistics computed before the counters existed.
    expected_count: int | None = None
    task_error_count: int | None = None
    scorer_error_count: int | None = None
    # Standard error of ``avg``, clustered by output record (the K generations of a record are not
    # independent samples). A 95% interval is ``avg ± 1.96 × std_error``. ``None`` when fewer than two
    # records fed the statistic (so always for a generation or a record).
    std_error: float | None = None
    # Distribution of the scores, as AI Studio computes it for a saved run. ``None`` for a generation
    # or a record, in local mode, for runs computed before it existed, and with an older backend.
    # Equal-width bins over the evaluator's declared ``min_value``..``max_value`` when it has both, else
    # over the observed min..max. One bin when every score is equal.
    histogram: list[HistogramBin] | None = None

    @model_validator(mode="after")
    def _backfill_sample_count(self) -> "NumericStatistics":
        # Old-shape payloads (persisted before declarative statistics) carry no ``values`` or
        # ``sample_count``; their ``count`` is the sample count. Backfill it so existing runs don't
        # deserialize as zero samples while their synthesized values are non-zero.
        if self.values is None and self.sample_count == 0:
            self.sample_count = self.count
        return self


class ConfusionMatrix(BaseModel):
    """A confusion matrix over ``(expected, predicted)`` label pairs.

    ``matrix[i][j]`` is the number of samples whose expected label is ``labels[i]`` and predicted
    label is ``labels[j]``. It is the complete, aggregatable representation: precision/recall/f1 for
    any class derive from it, and matrices from several runs merge by element-wise sum.
    """

    labels: list[str]
    matrix: list[list[int]]


class CategoricalStatistics(BaseModel):
    type: Literal["categorical"] = "categorical"
    frequencies: dict[str, int]
    mode: list[str]
    count: int
    # Declared classification metrics (precision/recall/f1), in declaration order. ``None`` for a
    # plain distribution result (the historical categorical shape). A metric ``value`` is ``None``
    # when it is undefined (e.g. precision with no positive predictions), rendered as "-".
    values: list[StatisticValue] | None = None
    # Successful scores dropped from the confusion matrix because they carried no expected label. The
    # UI surfaces this next to ``count`` so users see how many samples actually fed the metric.
    excluded_count: int = 0
    # The confusion matrix the classification metrics were computed from (``None`` for a plain
    # distribution result). Kept so the matrix can be displayed and aggregated across runs.
    confusion_matrix: ConfusionMatrix | None = None
    # Coverage counters, in scores: ``expected_count`` is records x generations x the evaluator's
    # ``num_scores`` at this scope; a task error loses every score of its generation, a scorer error one
    # score. ``None`` on statistics computed before the counters existed.
    expected_count: int | None = None
    task_error_count: int | None = None
    scorer_error_count: int | None = None


class UnsupportedStatistics(BaseModel):
    type: Literal["unsupported"] = "unsupported"
    count: int
    # Same coverage counters as the other shapes. An evaluator with no successful score at all gets this
    # shape (``count == 0``) so its counters still show why nothing was scored.
    expected_count: int | None = None
    task_error_count: int | None = None
    scorer_error_count: int | None = None


type EvaluatorStatistics = NumericStatistics | CategoricalStatistics | UnsupportedStatistics


def successful_score_count(stats: EvaluatorStatistics) -> int:
    """Successful, non-null scores behind ``stats``, including those a classification left out."""
    if isinstance(stats, NumericStatistics):
        return stats.sample_count
    if isinstance(stats, CategoricalStatistics):
        return stats.count + stats.excluded_count
    return stats.count


def coverage_ratio(stats: EvaluatorStatistics) -> float | None:
    """Successful scores / expected scores, or ``None`` without counters or when nothing was expected."""
    if not stats.expected_count:
        return None
    return min(successful_score_count(stats) / stats.expected_count, 1.0)


def percentile_type7(sorted_values: Sequence[float], p: float) -> float:
    """The ``p``-th percentile (``0 <= p <= 100``) via the Hyndman-Fan type-7 algorithm (NumPy's
    default). For sorted ``x`` and rank ``h = (n - 1) * p / 100``, linearly interpolate between
    ``x[floor(h)]`` and ``x[ceil(h)]``. A single sample returns that sample.

    The identical algorithm is used in the TypeScript SDK and the backend so all three produce the
    same value from the same scores (guarded by shared conformance fixtures).
    """
    n = len(sorted_values)
    if n == 0:
        msg = "percentile_type7 requires at least one value"
        raise ValueError(msg)
    if n == 1:
        return float(sorted_values[0])
    rank = (n - 1) * (p / 100.0)
    low = math.floor(rank)
    high = math.ceil(rank)
    low_value = float(sorted_values[low])
    if low == high:
        return low_value
    high_value = float(sorted_values[high])
    return low_value + (rank - low) * (high_value - low_value)


def _all_numeric(values: Sequence[JsonValue]) -> list[float] | None:
    result: list[float] = []
    for v in values:
        if isinstance(v, bool):
            return None
        if isinstance(v, int | float):
            result.append(float(v))
        else:
            return None
    return result


def _all_categorical(values: Sequence[JsonValue]) -> list[str] | None:
    """Return string values if all are the same categorical type (all str or all bool), else None."""
    first = values[0]
    if isinstance(first, bool):
        return [str(v).lower() for v in values] if all(isinstance(v, bool) for v in values) else None
    if isinstance(first, str):
        return [str(v) for v in values] if all(isinstance(v, str) for v in values) else None
    return None


def _weight(meta: JsonValue, weight_key: str) -> float | None:
    """A score's weight read from its metadata, or ``None`` when missing, non-numeric, non-finite or
    negative (such a score is left out of the weighted mean)."""
    weight = meta.get(weight_key) if isinstance(meta, Mapping) else None
    if isinstance(weight, bool) or not isinstance(weight, int | float):
        return None
    try:
        weight = float(weight)
    except OverflowError:  # a JSON integer too large for a float
        return None
    if not math.isfinite(weight) or weight < 0:
        return None
    return weight


def _weighted_avg(values: Sequence[float], metadata: Sequence[JsonValue], weight_key: str) -> ScalarStatisticValue:
    """``sum(w * x) / sum(w)`` over the scores with a valid weight; ``None`` when ``sum(w)`` is 0."""
    pairs = [
        (value, weight)
        for value, meta in zip(values, metadata, strict=True)
        if (weight := _weight(meta, weight_key)) is not None
    ]
    # Scale the weights by the largest one so neither a product nor the weight total overflows: huge
    # but finite weights (two 1e308) then behave like any others.
    max_weight = max((weight for _, weight in pairs), default=0.0)
    if max_weight == 0:
        return ScalarStatisticValue(id=weighted_avg_id(weight_key), value=None, sample_count=len(pairs))
    total_weight = math.fsum(weight / max_weight for _, weight in pairs)
    value = math.fsum(value * (weight / max_weight) for value, weight in pairs) / total_weight
    return ScalarStatisticValue(id=weighted_avg_id(weight_key), value=value, sample_count=len(pairs))


def _declared_weighted_avg(
    spec: StatisticSpec, values: Sequence[float], metadata: Sequence[JsonValue]
) -> ScalarStatisticValue | None:
    """The weighted mean when ``spec`` is an ``avg`` with a ``weight_key``, else ``None``."""
    if not isinstance(spec, SimpleNumericStatisticSpec) or spec.weight_key is None:
        return None
    return _weighted_avg(values, metadata, spec.weight_key)


def _declared_special_value(
    spec: StatisticSpec,
    values: Sequence[float],
    metadata: Sequence[JsonValue],
    record_keys: Sequence[str] | None,
    generation_keys: Sequence[str] | None = None,
) -> ScalarStatisticValue | None:
    """The value of a declaration that needs more than the plain numeric sample: a pass statistic
    (``pass_at``/``pass_k``, grouped by record and generation) or a weighted ``avg``. ``None`` for the plain
    reductions, which ``value_for`` handles."""
    if isinstance(spec, PassStatisticSpec):
        return _pass_statistic_value(spec, values, record_keys, generation_keys)
    return _declared_weighted_avg(spec, values, metadata)


def _pass_statistic_value(
    spec: PassStatisticSpec,
    values: Sequence[float],
    record_keys: Sequence[str] | None,
    generation_keys: Sequence[str] | None = None,
) -> ScalarStatisticValue:
    """pass@k / pass^k over the generations grouped by record.

    A pass statistic counts GENERATIONS, not scores. ``record_keys`` (aligned with ``values``)
    carries each score's output-record id and ``generation_keys`` (also aligned) the id of the
    generation it scores; when an evaluator scores a generation several times, the scores of one
    generation are averaged and the generation passes when that mean is at or above the threshold.
    A missing ``record_keys`` makes every score its own record; a missing ``generation_keys`` makes
    every score its own generation. A record with fewer than ``k`` generations (with a successful
    score) is excluded. The value is the mean of the per-record estimators over the included records,
    and ``sample_count`` is the number of included records (``value=None`` when there are none).
    """
    k = spec.k
    if k is None:
        msg = (
            f"statistic '{spec.kind}' has k=None: resolve it to the run's num_generations "
            "(resolve_pass_statistic_k) before computing"
        )
        raise ValueError(msg)
    keys = list(record_keys) if record_keys is not None else [str(i) for i in range(len(values))]
    gen_keys = list(generation_keys) if generation_keys is not None else [str(i) for i in range(len(values))]
    groups: dict[str, dict[str, list[float]]] = {}
    for score, key, gen_key in zip(values, keys, gen_keys, strict=True):
        groups.setdefault(key, {}).setdefault(gen_key, []).append(score)
    per_record: list[float] = []
    for generations in groups.values():
        n = len(generations)
        if n < k:
            continue
        c = sum(1 for scores in generations.values() if math.fsum(scores) / len(scores) >= spec.threshold)
        if spec.kind == "pass_at":
            per_record.append(1.0 - math.comb(n - c, k) / math.comb(n, k))
        else:  # pass_k
            per_record.append(math.comb(c, k) / math.comb(n, k))
    value = math.fsum(per_record) / len(per_record) if per_record else None
    return ScalarStatisticValue(id=spec.id, value=value, sample_count=len(per_record))


def _clustered_std_error(values: Sequence[float], record_keys: Sequence[str], avg: float) -> float | None:
    """Standard error of the mean clustered by record: ``sqrt(C/(C-1) × Σ_c (Σ_{j∈c}(s_j - avg))²) / n``.

    Same formula as the server (Inspect AI's clustered ``stderr``): the K scores of a record are
    correlated, so they are summed per record before the variance is taken. ``None`` below two records.
    """
    deviation_by_record: dict[str, list[float]] = {}
    for value, key in zip(values, record_keys, strict=True):
        deviation_by_record.setdefault(key, []).append(value - avg)
    records = len(deviation_by_record)
    if records < 2:
        return None
    sum_sq = math.fsum(math.fsum(deviations) ** 2 for deviations in deviation_by_record.values())
    return math.sqrt(records / (records - 1) * sum_sq) / len(values)


def _headline_is_not_the_plain_avg(specs: Sequence[StatisticSpec]) -> bool:
    """A pass statistic or a weighted ``avg`` is not the plain ``avg`` the standard error measures."""
    return any(
        isinstance(spec, PassStatisticSpec)
        or (isinstance(spec, SimpleNumericStatisticSpec) and spec.weight_key is not None)
        for spec in specs
    )


def _std_error(
    values: Sequence[float], specs: Sequence[StatisticSpec], record_keys: Sequence[str] | None, avg: float
) -> float | None:
    if record_keys is None or _headline_is_not_the_plain_avg(specs):
        return None
    return _clustered_std_error(values, record_keys, avg)


def _numeric_statistics(
    values: list[float],
    specs: Sequence[StatisticSpec],
    metadata_values: Sequence[JsonValue] | None = None,
    record_keys: Sequence[str] | None = None,
    generation_keys: Sequence[str] | None = None,
) -> NumericStatistics:
    """Compute the declared ``specs`` over ``values`` plus the legacy compatibility projection.

    An empty ``values`` yields ``sample_count=0``: a declared ``count`` is ``0`` and every other
    declared statistic is ``None`` (so an empty dataset never accidentally satisfies e.g. ``sum<=0``).
    ``metadata_values`` (aligned with ``values``) carries the weights of a weighted ``avg``.
    ``record_keys`` (also aligned with ``values``) carries each score's record id, which the pass
    statistics (``pass_at``/``pass_k``) group by; without it each score is its own record.
    ``generation_keys`` (also aligned) carries the id of the generation each score belongs to.
    """
    metadata = list(metadata_values) if metadata_values is not None else [None] * len(values)

    def special(spec: StatisticSpec) -> ScalarStatisticValue | None:
        return _declared_special_value(spec, values, metadata, record_keys, generation_keys)

    n = len(values)
    if n == 0:
        empty_values = [
            special(spec) or ScalarStatisticValue(id=spec.id, value=(0.0 if spec.kind == "count" else None))
            for spec in specs
        ]
        return NumericStatistics(values=empty_values, sample_count=0, count=0)

    ordered = sorted(values)
    total = math.fsum(values)
    avg = total / n
    variance = math.fsum((v - avg) ** 2 for v in values) / n
    std = math.sqrt(variance)
    minimum = ordered[0]
    maximum = ordered[-1]

    def value_for(spec: StatisticSpec) -> float | None:
        if isinstance(spec, PercentileStatisticSpec):
            return percentile_type7(ordered, spec.percentile)
        kind = spec.kind
        if kind == "avg":
            return avg
        if kind == "sum":
            return total
        if kind == "min":
            return minimum
        if kind == "max":
            return maximum
        if kind == "std":
            return std
        return float(n)  # count

    computed_values = [special(spec) or ScalarStatisticValue(id=spec.id, value=value_for(spec)) for spec in specs]
    return NumericStatistics(
        values=computed_values,
        sample_count=n,
        avg=avg,
        min=minimum,
        max=maximum,
        std=std,
        count=n,
        std_error=_std_error(values, specs, record_keys, avg),
    )


def _compute_categorical_statistics(values: list[str]) -> CategoricalStatistics:
    frequencies = Counter(values)
    max_freq = max(frequencies.values())
    mode = [key for key, freq in frequencies.items() if freq == max_freq]
    return CategoricalStatistics(
        frequencies=dict(frequencies),
        mode=mode,
        count=len(values),
    )


def _as_label(value: JsonValue) -> str:
    """Canonical string form of a class label.

    Matches the TS SDK's ``String()`` so the same scores classify identically across languages:
    booleans lowercase (``True`` -> ``"true"``) and integral floats drop the decimal (``1.0`` -> ``"1"``,
    same class as ``1``).
    """
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _ratio(numerator: float, denominator: float) -> float | None:
    """A metric ratio, or ``None`` when the denominator is zero (the metric is undefined)."""
    return numerator / denominator if denominator else None


def _label_pairs(
    raw_values: Sequence[JsonValue],
    metadata: Sequence[JsonValue],
    expected_key: str,
) -> tuple[list[tuple[str, str]], int]:
    """Build ``(expected, predicted)`` label pairs, counting scores dropped for a missing expected.

    The predicted label is the score ``value``; the expected label is read from the score metadata
    under ``expected_key``. Scores with no expected label cannot enter the confusion matrix and are
    reported as excluded.
    """
    pairs: list[tuple[str, str]] = []
    excluded = 0
    for predicted, meta in zip(raw_values, metadata, strict=False):
        expected = meta.get(expected_key) if isinstance(meta, Mapping) else None
        if expected is None:
            excluded += 1
            continue
        pairs.append((_as_label(expected), _as_label(predicted)))
    return pairs, excluded


def _class_counts(pairs: Sequence[tuple[str, str]], label: str) -> tuple[int, int, int]:
    """``(tp, fp, fn)`` for one class treated as the positive class."""
    tp = sum(1 for expected, predicted in pairs if expected == label and predicted == label)
    fp = sum(1 for expected, predicted in pairs if expected != label and predicted == label)
    fn = sum(1 for expected, predicted in pairs if expected == label and predicted != label)
    return tp, fp, fn


def _metric_from_counts(kind: str, tp: int, fp: int, fn: int) -> float | None:
    """precision/recall/f1 from confusion counts; ``None`` when undefined (zero denominator)."""
    if kind == "precision":
        return _ratio(tp, tp + fp)
    if kind == "recall":
        return _ratio(tp, tp + fn)
    return _ratio(2 * tp, 2 * tp + fp + fn)  # f1


def _per_class_metric(kind: str, tp: int, fp: int, fn: int) -> float:
    """Per-class metric for macro/weighted averaging; an undefined class contributes ``0`` (sklearn's
    ``zero_division=0`` default) so one empty class does not void the whole average."""
    return _metric_from_counts(kind, tp, fp, fn) or 0.0


def _averaged_classification_value(
    kind: str, pairs: Sequence[tuple[str, str]], average: str, labels: Sequence[str] | None
) -> float | None:
    classes = list(labels) if labels is not None else sorted({lab for pair in pairs for lab in pair})
    if not classes:
        return None
    counts = {label: _class_counts(pairs, label) for label in classes}
    if average == "micro":
        tp = sum(c[0] for c in counts.values())
        fp = sum(c[1] for c in counts.values())
        fn = sum(c[2] for c in counts.values())
        return _metric_from_counts(kind, tp, fp, fn)
    per_class = {label: _per_class_metric(kind, *counts[label]) for label in classes}
    if average == "macro":
        return math.fsum(per_class.values()) / len(classes)
    # weighted: each class weighted by its support (number of true instances = tp + fn).
    supports = {label: counts[label][0] + counts[label][2] for label in classes}
    total_support = sum(supports.values())
    if total_support == 0:
        return None
    return math.fsum(per_class[label] * supports[label] for label in classes) / total_support


def _classification_value(spec: ClassificationStatisticSpec, pairs: Sequence[tuple[str, str]]) -> float | None:
    if not pairs:
        return None
    if spec.positive_label is not None:
        tp, fp, fn = _class_counts(pairs, _as_label(spec.positive_label))
        return _metric_from_counts(spec.kind, tp, fp, fn)
    assert spec.average is not None  # guaranteed by ClassificationStatisticSpec validation
    return _averaged_classification_value(spec.kind, pairs, spec.average, spec.labels)


def _confusion_matrix(
    pairs: Sequence[tuple[str, str]], specs: Sequence[ClassificationStatisticSpec]
) -> ConfusionMatrix | None:
    """The confusion matrix over the class universe: observed labels plus any pinned ``labels``."""
    if not pairs:
        return None
    universe = {label for pair in pairs for label in pair}
    for spec in specs:
        if spec.labels:
            universe.update(spec.labels)
    labels = sorted(universe)
    if len(labels) > MAX_CONFUSION_MATRIX_LABELS:
        return None
    index = {label: i for i, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    for expected, predicted in pairs:
        matrix[index[expected]][index[predicted]] += 1
    return ConfusionMatrix(labels=labels, matrix=matrix)


def _classification_statistics(
    raw_values: Sequence[JsonValue],
    specs: Sequence[ClassificationStatisticSpec],
    metadata_values: Sequence[JsonValue] | None,
) -> CategoricalStatistics:
    """Compute declared classification metrics from ``(expected, predicted)`` label pairs.

    Predicted labels are the scores; expected labels come from each score's metadata. The frequency
    distribution, ``count`` and ``excluded_count`` use the first spec's ``expected_key`` (specs on one
    evaluator share it), while each metric reads its own ``expected_key`` so a metric value stays
    correct even if keys differ.
    """
    metadata = list(metadata_values) if metadata_values is not None else [None] * len(raw_values)
    primary_key = specs[0].expected_key
    primary_pairs, excluded = _label_pairs(raw_values, metadata, primary_key)

    frequencies = Counter(predicted for _, predicted in primary_pairs)
    max_freq = max(frequencies.values(), default=0)
    mode = [label for label, freq in frequencies.items() if freq == max_freq] if frequencies else []

    pairs_by_key: dict[str, list[tuple[str, str]]] = {primary_key: primary_pairs}
    values: list[StatisticValue] = []
    for spec in specs:
        key = spec.expected_key
        if key not in pairs_by_key:
            pairs_by_key[key] = _label_pairs(raw_values, metadata, key)[0]
        value = _classification_value(spec, pairs_by_key[key])
        values.append(ScalarStatisticValue(id=spec.id, value=value))

    return CategoricalStatistics(
        frequencies=dict(frequencies),
        mode=mode,
        count=len(primary_pairs),
        values=values,
        excluded_count=excluded,
        confusion_matrix=_confusion_matrix(primary_pairs, specs),
    )


def compute_statistics(
    raw_values: Sequence[JsonValue],
    specs: Sequence[StatisticSpec] | None,
    *,
    metadata_values: Sequence[JsonValue] | None = None,
    record_keys: Sequence[str] | None = None,
    generation_keys: Sequence[str] | None = None,
) -> EvaluatorStatistics:
    """Compute an evaluator's run-level statistics from its raw successful scores.

    ``specs`` is the evaluator's *effective* statistic declaration. ``None`` means the statistics
    field was omitted: preserve the historical behavior (classify the scores and, for numeric ones,
    expose the default avg/min/max/std/count set). A list (possibly empty) is authoritative.

    ``metadata_values`` is the parallel per-score metadata (aligned with ``raw_values``); it carries
    the expected labels that classification statistics need and the weights of a weighted ``avg``.
    ``record_keys`` (aligned with ``raw_values``) carries each score's record id, which the pass
    statistics group by; when it is missing, each score is treated as its own record.
    ``generation_keys`` (aligned too) carries the id of each score's generation: a pass statistic
    counts generations, averaging the scores of one generation.
    """
    if specs is None:
        if not raw_values:
            return UnsupportedStatistics(count=0)
        numeric_values = _all_numeric(raw_values)
        if numeric_values is not None:
            return _numeric_statistics(numeric_values, default_numeric_statistics(), record_keys=record_keys)
        categorical_values = _all_categorical(raw_values)
        if categorical_values is not None:
            return _compute_categorical_statistics(categorical_values)
        return UnsupportedStatistics(count=len(raw_values))

    # Classification statistics reduce (expected, predicted) label pairs, so they route to the
    # categorical path (their predicted labels are non-numeric). One classification spec makes the
    # evaluator a classification evaluator.
    classification_specs = [spec for spec in specs if isinstance(spec, ClassificationStatisticSpec)]
    if classification_specs:
        return _classification_statistics(raw_values, classification_specs, metadata_values)

    # Numeric declarations are authoritative reductions: non-numeric scores are unevaluable — we never
    # silently fall back to categorical defaults. Pass statistics are numeric too.
    numeric_values = _all_numeric(raw_values)
    if numeric_values is None:
        return UnsupportedStatistics(count=len(raw_values))
    return _numeric_statistics(numeric_values, specs, metadata_values, record_keys, generation_keys)


def classify_and_compute(raw_values: Sequence[JsonValue]) -> EvaluatorStatistics:
    """Historical entry point: compute statistics with the omitted-field (default) behavior."""
    return compute_statistics(raw_values, None)


def effective_statistic_values(stat: NumericStatistics) -> list[StatisticValue]:
    """The authoritative ordered statistic values for a numeric result.

    When ``values`` was persisted (new shape) it is authoritative. For an old-shape payload
    (``values is None``) synthesize the canonical list from the legacy projection in the historical
    default order (avg, min, max, std, count).
    """
    if stat.values is not None:
        return stat.values
    legacy: dict[str, float | None] = {
        "avg": stat.avg,
        "min": stat.min,
        "max": stat.max,
        "std": stat.std,
        "count": float(stat.count),
    }
    return [ScalarStatisticValue(id=kind, value=legacy[kind]) for kind in DEFAULT_NUMERIC_STATISTIC_KINDS]
