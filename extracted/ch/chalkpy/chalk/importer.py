# pyright: reportPrivateUsage=false
from __future__ import annotations

import importlib
import importlib.util
import linecache
import os
import sys
import time
import traceback
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import TracebackType
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Tuple, Type, Union, get_args, get_origin

import pyarrow as pa

import chalk.functions as F
from chalk._lsp.error_builder import DiagnosticBuilder, LSPErrorBuilder
from chalk.features import Feature, Features, FeatureSetBase, Filter, Vector, unwrap_feature
from chalk.features.feature_field import WindowConfigResolved
from chalk.features.pseudofeatures import Now

if TYPE_CHECKING:
    from chalk.features.feature_set import FeaturesProtocol

from chalk.features.resolver import RESOLVER_REGISTRY, Resolver
from chalk.features.underscore import (
    DoubleUnderscore,
    Underscore,
    UnderscoreAttr,
    UnderscoreCall,
    UnderscoreCast,
    UnderscoreFunction,
    UnderscoreItem,
    UnderscoreRoot,
    is_history_fold_expression,
)
from chalk.gitignore.helper import IgnoreConfig, get_default_combined_ignore_config
from chalk.parsed.ast_context import set_project_ast_context
from chalk.parsed.duplicate_input_gql import (
    DiagnosticGQL,
    DiagnosticSeverityGQL,
    FailedImport,
    PositionGQL,
    PublishDiagnosticsParams,
    RangeGQL,
)
from chalk.sql import SQLSourceGroup
from chalk.sql._internal.sql_file_resolver import get_sql_file_resolvers, get_sql_file_resolvers_from_paths
from chalk.sql._internal.sql_source import BaseSQLSource
from chalk.streams._windows import MaterializationWindowConfig
from chalk.utils.collections import FrozenOrderedSet, ensure_tuple
from chalk.utils.duration import (
    CHALK_MAX_TIMEDELTA,
    parse_chalk_duration,
    parse_chalk_duration_s,
    timedelta_to_duration,
)
from chalk.utils.import_utils import py_path_to_module
from chalk.utils.log_with_context import get_logger
from chalk.utils.paths import get_directory_root

try:
    from types import UnionType
except ImportError:
    UnionType = Union

_logger = get_logger(__name__)
_import_logger = get_logger("chalk.import_logger")


has_imported_all_files = False


def import_all_files_once(
    file_allowlist: Optional[List[str]] = None,
    project_root: Optional[Path] = None,
    only_sql_files: bool = False,
    override: bool = False,
) -> List[FailedImport]:
    global has_imported_all_files
    if has_imported_all_files:
        return []
    failed = import_all_files(
        file_allowlist=file_allowlist,
        project_root=project_root,
        only_sql_files=only_sql_files,
        override=override,
    )
    has_imported_all_files = True
    return failed


supported_aggs = (
    "approx_count_distinct",
    "approx_percentile",
    "approx_top_k",
    "array_agg",
    "count",
    "cpc_sketch",
    "history_fold",
    "kurtosis",
    "min_by_n",
    "max_by_n",
    "max",
    "mean",
    "min",
    "set_agg",
    "set_union",
    "skewness",
    "std",
    "std_pop",
    "std_sample",
    "stddev",
    "stddev_pop",
    "stddev_sample",
    "sum",
    "var",
    "var_pop",
    "var_sample",
    "vector_sum",
    "vector_mean",
)


class ChalkParseError(ValueError):
    pass


class _BucketOnParseError(ChalkParseError):
    """A malformed `materialize_bucket_on` chain, carrying the expression node the error is about.

    Diagnostics underline `at` -- the offending filter, bound, column, or call -- instead of the
    feature's whole `expression=` value.
    """

    def __init__(self, message: str, at: Any):
        super().__init__(message)
        self.at = at


def _try_parse_datetime(
    name: str,
    dt: datetime | str | None,
) -> datetime | None:
    if dt is None:
        return None
    if isinstance(dt, datetime):
        return dt
    if isinstance(dt, str):  # pyright: ignore[reportUnnecessaryIsInstance]
        try:
            return datetime.fromisoformat(dt)
        except ValueError as e:
            raise ChalkParseError(f"parsing {name}: {str(e)}")
    raise ChalkParseError(f"{name} must be a string or a datetime object. Found: {dt}")


def _try_parse_duration(
    name: str,
    d: timedelta | str | int | None,
) -> int | None:
    if d is None:
        return None
    try:
        return parse_chalk_duration_s(d)
    except ValueError as e:
        raise ChalkParseError(f"parsing {name}: {str(e)}")


def _try_parse_resolver_fqn(name: str, resolver: Any) -> str | None:
    if resolver is None:
        return None
    if isinstance(resolver, Resolver):
        return resolver.fqn
    if isinstance(resolver, str):
        return resolver
    raise ChalkParseError(
        f"{name} must be a string or a Resolver object. Found: {resolver}",
    )


def _check_types(
    feature_name: str,
    aggregation: str,
    joined_feature: Feature | None,
    this_annotation: Any,
) -> None:
    if joined_feature is None:
        if aggregation != "count":
            raise ChalkParseError(
                f"feature '{feature_name}' does not aggregate a child feature; expected 'count' aggregation"
            )
        _validate_types(
            annotation=this_annotation,
            permitted_types=(int, float),
            aggregation_name=aggregation,
            joined=False,
            feature_name=feature_name,
        )
        return

    joined_annotation = joined_feature.typ.parsed_annotation
    if aggregation not in {
        "count",
        "approx_count_distinct",
        "approx_top_k",
        "cpc_sketch",
        "min_by_n",
        "max_by_n",
        "array_agg",
        "set_agg",
        "set_union",
        "vector_sum",
        "vector_mean",
        # The fold step is an arbitrary user expression, so the only thing that constrains the
        # aggregated column's type is the lambda itself -- checked where the lambda is typed,
        # not here.
        "history_fold",
    }:
        _validate_types(
            annotation=joined_annotation,
            permitted_types=(int, float),
            aggregation_name=aggregation,
            joined=True,
            feature_name=joined_feature.name,
        )

    if aggregation in (
        "approx_percentile",
        "kurtosis",
        "mean",
        "skewness",
        "std",
        "std_pop",
        "std_sample",
        "stddev",
        "stddev_pop",
        "stddev_sample",
        "var",
        "var_pop",
        "var_sample",
    ):
        _validate_types(
            annotation=this_annotation,
            permitted_types=(float,),
            aggregation_name=aggregation,
            joined=False,
            feature_name=feature_name,
        )
    elif aggregation == "min" or aggregation == "max":
        if _get_underlying_type(this_annotation, feature_name) != _get_underlying_type(
            joined_annotation, joined_feature.name
        ):
            raise ChalkParseError(
                (
                    f"feature '{feature_name}' of type '{_get_printable_name(this_annotation)}' should match "
                    f"joined feature '{joined_feature.name}' of type '{_get_printable_name(joined_annotation)}' "
                    f"for '{aggregation}' aggregation"
                )
            )

    elif aggregation == "count":
        _validate_types(
            annotation=this_annotation,
            permitted_types=(int, float),
            aggregation_name=aggregation,
            joined=False,
            feature_name=feature_name,
        )

    elif aggregation == "sum":
        _validate_types(
            annotation=this_annotation,
            permitted_types=(int, float),
            aggregation_name=aggregation,
            joined=False,
            feature_name=feature_name,
        )
        if (
            _get_underlying_type(joined_annotation, feature_name) is float
            and _get_underlying_type(this_annotation, feature_name) is int
        ):
            raise ChalkParseError(
                f"feature '{feature_name}' should be a 'float' for 'sum' aggregation with joined feature '{joined_feature.name}'; found 'int'"
            )


def _validate_types(
    annotation: type, permitted_types: tuple[type, ...], aggregation_name: str, joined: bool, feature_name: str
):
    error_message = (
        f"feature '{feature_name}' should be of type {' or '.join(p.__name__ for p in permitted_types)} "
        + f"for aggregation '{aggregation_name}'; found '{_get_printable_name(annotation)}'"
    )
    if joined:
        error_message = "joined " + error_message
    t = _get_underlying_type(annotation, feature_name)
    if t not in permitted_types:
        raise ChalkParseError(error_message)


def _get_underlying_type(t: type, feature_name: str) -> type:
    if get_origin(t) in (Union, UnionType):
        args = get_args(t)
        return_type = None
        for arg in args:
            if arg == type(None):
                continue
            if return_type is not None:
                raise ChalkParseError(
                    f"feature {feature_name} is a Union over types {(str(s) for s in args)}, which includes "
                    + f"contradictory types '{str(return_type)}' and '{str(arg)}'"
                )
            return_type = arg
        return return_type if return_type is not None else t
    return t


@dataclass(frozen=True, kw_only=True)
class AggregationColumnRef:
    """Reference to a column used as an aggregation input — the `aggregate_on`
    column, or an additional column like `by` in `approx_top_k(by=...)` /
    `max_by_n(by, k)` / `min_by_n(by, k)`. Captures the version pin from
    `_.x @ N` so downstream lookups can resolve to the `_v{N}`-suffixed Python
    attribute on the child feature class.
    """

    name: str
    version: int | None


def _parse_simple_feature_ref(arg_name: str, arg_val: Any) -> AggregationColumnRef:
    """
    Turns a simple underscore feature reference such as `_.a` or `_.a @ 2`
    into an AggregationColumnRef (capturing the version pin if present) while
    validating. This is temporary as we should move this parsing to engine.
    """
    if isinstance(arg_val, UnderscoreAttr):
        if isinstance(arg_val._chalk__parent, UnderscoreRoot):
            return AggregationColumnRef(name=arg_val._chalk__attr, version=arg_val._chalk__version)
    raise ChalkParseError(f"expected a feature for '{arg_name}', like `_.amount`, but got {arg_val}")


@dataclass(frozen=True, kw_only=True)
class _ParsedAggCall:
    aggregation: str  # the aggregation name, e.g. "sum", "approx_top_k"
    operand: Underscore  # the expression the aggregation is being called on (parent of the `.sum()` attr)
    aggregation_kwargs: FrozenOrderedSet[
        Tuple[str, Any]
    ]  # kwargs that survive round-tripping through the proto (typically just `k`)
    additional_features: list[
        AggregationColumnRef
    ]  # child-namespace feature refs lifted out of kwargs/positional args (e.g. `by` for approx_top_k, comparator for max_by_n)


def _parse_agg_function_call(
    expr: Underscore | None,
) -> _ParsedAggCall:
    if not isinstance(expr, UnderscoreCall):
        raise ChalkParseError(
            "missing aggregation function call for materialized aggregate feature -- if materialization is enabled, the expression must include an aggregation function (e.g. .count())"
        )

    call_expr = expr

    function_attribute = call_expr._chalk__parent
    if not isinstance(function_attribute, UnderscoreAttr):
        raise ChalkParseError("expected an aggregation, like `.sum()`")

    aggregation = function_attribute._chalk__attr
    if aggregation not in supported_aggs:
        raise ChalkParseError(f"aggregation should be one of {', '.join(supported_aggs)}")

    opts = FrozenOrderedSet()
    additional_features = list[AggregationColumnRef]()
    if aggregation == "approx_top_k":
        # Special arg validation for approx_top_k, first_k, and last_k.
        if len(call_expr._chalk__args) > 0:
            raise ChalkParseError("should not have any positional arguments")
        allowed_kwargs = {"k", "by", "counters", "return_total_weight"}
        unexpected_kwargs = call_expr._chalk__kwargs.keys() - allowed_kwargs
        if unexpected_kwargs:
            raise ChalkParseError(
                f"unexpected keyword arguments for 'approx_top_k': {', '.join(sorted(unexpected_kwargs))}"
            )
        elif "k" not in call_expr._chalk__kwargs.keys():
            raise ChalkParseError("expecting keyword argument 'k' for 'approx_top_k'")
        elif not isinstance(call_expr._chalk__kwargs.get("k"), int):
            raise ChalkParseError(
                f"expecting 'int' type argument for 'k', but received arg of type '{type(call_expr._chalk__kwargs.get('k'))}'"
            )
        if "counters" in call_expr._chalk__kwargs.keys():
            counters = call_expr._chalk__kwargs["counters"]
            if not isinstance(counters, int) or isinstance(counters, bool):
                raise ChalkParseError(
                    f"expecting 'int' type argument for 'counters', but received arg of type '{type(counters)}'"
                )
            k_arg = call_expr._chalk__kwargs["k"]
            assert isinstance(k_arg, int)
            if counters < k_arg:
                raise ChalkParseError(
                    f"'counters' must be at least as large as 'k' for 'approx_top_k', but got counters={counters} and k={k_arg}"
                )
        if "by" in call_expr._chalk__kwargs.keys():
            additional_features.append(_parse_simple_feature_ref("by", call_expr._chalk__kwargs.get("by")))
        # `by` is lifted into `additional_features` above; `return_total_weight` is read off the
        # underscore expression. Neither survives round-tripping in the proto.
        opts = FrozenOrderedSet(
            (k, v) for k, v in call_expr._chalk__kwargs.items() if k not in ("by", "return_total_weight")
        )
    elif aggregation == "approx_percentile":
        if len(call_expr._chalk__args) > 0:
            raise ChalkParseError("should not have any positional arguments")
        elif {"quantile"} != call_expr._chalk__kwargs.keys():
            raise ChalkParseError("expecting exactly one required keyword argument 'quantile'")
        elif not isinstance(call_expr._chalk__kwargs.get("quantile"), float):
            raise ChalkParseError(
                f"expecting 'float' type argument for 'quantile', but received arg of type '{type(call_expr._chalk__kwargs.get('quantile'))}'"
            )
        # TODO: expand proto definition to accept kwargs that are not necessarily `k`
        quantile = call_expr._chalk__kwargs["quantile"]
        nano_quantile = int(round(quantile * 1_000_000_000))
        opts = FrozenOrderedSet([("k", nano_quantile)])
    elif aggregation in ("min_by_n", "max_by_n"):
        if len(call_expr._chalk__kwargs) > 0:
            raise ChalkParseError("should not have any keyword arguments")
        if len(call_expr._chalk__args) != 2:
            raise ChalkParseError("expecting exactly two positional arguments, 'by' and 'k'")
        # The first positional arg is the comparator feature (the `by` column).
        # Add it as an additional feature so downstream knows to sort by that column
        additional_features.append(_parse_simple_feature_ref("by", call_expr._chalk__args[0]))
        if not isinstance(call_expr._chalk__args[1], int):
            raise ChalkParseError(
                f"expecting 'int' type argument for 'k', but received arg of type '{type(call_expr._chalk__args[1])}'"
            )
        opts = FrozenOrderedSet([("k", call_expr._chalk__args[1])])
    elif aggregation in ("skewness", "kurtosis"):
        # Note that `bias` (and `fisher`, for kurtosis only) are kwargs only needed during extraction.
        # They are stored in the underscore expression but not the aggregation kwargs field
        if len(call_expr._chalk__args) > 0:
            raise ChalkParseError("should not have any positional arguments")
        allowed_kwargs = {"bias", "fisher"} if aggregation == "kurtosis" else {"bias"}
        unexpected_kwargs = call_expr._chalk__kwargs.keys() - allowed_kwargs
        if unexpected_kwargs:
            raise ChalkParseError(
                f"unexpected keyword arguments for '{aggregation}': {', '.join(sorted(unexpected_kwargs))}"
            )
        for kwarg_name, kwarg_value in call_expr._chalk__kwargs.items():
            # Reject integer kwarg while accepting boolean kwarg
            if not isinstance(kwarg_value, bool):
                raise ChalkParseError(
                    f"expecting 'bool' type argument for '{kwarg_name}', but received arg of type '{type(kwarg_value)}'"
                )
        # `opts` stays empty
    elif aggregation == "history_fold":
        if len(call_expr._chalk__args) > 0:
            raise ChalkParseError("should not have any positional arguments")
        allowed_kwargs = {"backfill_order", "function", "initial_value"}
        provided_kwargs = call_expr._chalk__kwargs.keys()
        missing_kwargs = allowed_kwargs - provided_kwargs
        if missing_kwargs:
            raise ChalkParseError(
                f"missing required keyword arguments for 'history_fold': {', '.join(sorted(missing_kwargs))}"
            )
        unexpected_kwargs = provided_kwargs - allowed_kwargs
        if unexpected_kwargs:
            raise ChalkParseError(
                f"unexpected keyword arguments for 'history_fold': {', '.join(sorted(unexpected_kwargs))}"
            )
        fold_function = call_expr._chalk__kwargs["function"]
        # A callable is converted to a lambda expression by `UnderscoreCall`, so anything
        # still un-converted here was never a function in the first place.
        if not isinstance(fold_function, UnderscoreFunction) or fold_function._chalk__function_name != "lambda":
            raise ChalkParseError(
                "expecting 'function' to be a two-argument callable, like `lambda event, previous: event + previous`"
            )
        # A lambda expression is (name, type) per parameter followed by the body, so an
        # odd length whose halved remainder is 2 is exactly a two-parameter lambda.
        fold_parameter_count = (len(fold_function._chalk__args) - 1) // 2
        if fold_parameter_count != 2:
            raise ChalkParseError(
                f"expecting 'function' to take exactly two arguments (event, previous), but it takes {fold_parameter_count}"
            )
        # `backfill_order` orders the fold, so it is lifted into the materialization's columns
        # the same way `by` is for min_by_n/max_by_n.
        additional_features.append(
            _parse_simple_feature_ref("backfill_order", call_expr._chalk__kwargs["backfill_order"])
        )
        # `function` and `initial_value` deliberately stay in the underscore expression rather
        # than in `aggregation_kwargs`: neither is a scalar that round-trips through the proto's
        # kwargs map, and both are needed only when the fold runs -- the same split skewness
        # uses for `bias`/`fisher`. `opts` therefore stays empty.
    elif len(call_expr._chalk__args) > 0 or len(call_expr._chalk__kwargs) > 0:
        raise ChalkParseError("should not have any arguments or keyword arguments")

    return _ParsedAggCall(
        aggregation=aggregation,
        operand=function_attribute._chalk__parent,
        aggregation_kwargs=opts,
        additional_features=additional_features,
    )


def _parse_projection(expr: Underscore | None) -> str:
    # TODO: get in here and find the filters
    if not isinstance(expr, UnderscoreAttr):
        raise ChalkParseError("expected a feature, like `_.amount`")

    attr = expr._chalk__attr
    if not isinstance(expr._chalk__parent, UnderscoreRoot):
        raise ChalkParseError("expected a single feature, like `_.amount`")

    return attr


@dataclass(frozen=True, kw_only=True)
class _HasManyResolution:
    joined_class: Type[Features]  # the child Features class the has-many points to
    group_by_features: list[
        Feature
    ]  # the foreign join keys plus any user-requested group-by features on the joined class
    aggregated_features: list[
        Feature
    ]  # the features on the joined class being aggregated (e.g. `_.amount` in `.sum(_.amount)`)


def _get_has_many_class(
    parent: Type[Features],
    has_many_feature_name: str,
    group_names: list[str],
    aggregated_feature_refs: list[AggregationColumnRef],
) -> _HasManyResolution:
    """Resolve a has-many feature into its joined class plus the group-by and aggregated Feature objects on that class.

    Each entry in `aggregated_feature_refs` may carry a version pin (from
    `_.x @ N` syntax); when set, the lookup uses the `_v{N}`-suffixed Python
    attribute on the child class so it can find non-default versioned features.
    """
    try:
        has_many_feature = getattr(parent, has_many_feature_name)
    except Exception:
        raise ChalkParseError(f"could not find feature '{has_many_feature_name}' in the child namespace")

    underlying = unwrap_feature(has_many_feature, raise_error=False)

    if not isinstance(underlying, Feature):
        raise ChalkParseError(f"the attribute '{has_many_feature_name}' is not a feature")

    if not underlying.is_has_many:
        raise ChalkParseError(f"the attribute '{has_many_feature_name}' is not a has-many feature")

    joined_class = underlying.joined_class
    if joined_class is None:
        raise ChalkParseError(f"has-many feature '{has_many_feature_name}' is not joined to a class")

    foreign_join_keys = underlying.foreign_join_keys
    if len(foreign_join_keys) == 0:
        raise ChalkParseError(f"has-many feature '{has_many_feature_name}' is missing a foreign join key")

    group_by_features: list[Feature] = foreign_join_keys
    for group_name in group_names:
        joined_feature_wrapper = getattr(joined_class, group_name, None)
        if joined_feature_wrapper is None:
            raise ChalkParseError(f"joined class '{_get_printable_name(joined_class)}' missing feature '{group_name}'")

        joined_feature = unwrap_feature(joined_feature_wrapper)
        if not joined_feature.is_scalar:
            raise ChalkParseError(
                f"group feature '{joined_feature.window_stem}' not a scalar, like a 'float' or an 'int'"
            )
        group_by_features.append(joined_feature)

    aggregated_features = list[Feature]()

    for ref in aggregated_feature_refs:
        # Version-pinned refs (via `_.x @ N`) resolve via the `_v{N}` Python
        # attribute_name convention, which every versioned feature carries
        # regardless of explicit/non-explicit versioning syntax.
        python_attr = f"{ref.name}_v{ref.version}" if ref.version is not None else ref.name
        aggregated_feature_wrapper = getattr(joined_class, python_attr, None)
        if aggregated_feature_wrapper is None and ref.name == "ts" and ref.version is None:
            # if feature's name is 'ts' and joined_class doesn't have it, assume it's '__chalk_ts__'
            aggregated_feature_wrapper = joined_class.__chalk_ts__

        if aggregated_feature_wrapper is None:
            if ref.version is not None and getattr(joined_class, ref.name, None) is not None:
                raise ChalkParseError(
                    f"aggregation references `_.{ref.name} @ {ref.version}` but "
                    + f"'{_get_printable_name(joined_class)}.{ref.name}' is not declared at version {ref.version}. "
                    + f"To fix, add `{ref.name}: ... = feature(version={ref.version}, default_version=1)` "
                    + f"to '{_get_printable_name(joined_class)}', or remove the `@ {ref.version}` pin from the aggregation expression."
                )
            raise ChalkParseError(
                f"joined class '{_get_printable_name(joined_class)}' missing feature '{ref.name}'"
                + (f" at version {ref.version}" if ref.version is not None else "")
            )

        aggregated_feature = unwrap_feature(aggregated_feature_wrapper)
        if not aggregated_feature.is_scalar and not aggregated_feature.is_feature_time:
            raise ChalkParseError(
                f"joined feature '{aggregated_feature.window_stem}' not a scalar, like a 'float' or an 'int'"
            )
        aggregated_features.append(aggregated_feature)

    return _HasManyResolution(
        joined_class=joined_class,
        group_by_features=group_by_features,
        aggregated_features=aggregated_features,
    )


def run_post_import_fixups():
    for _, fsb in FeatureSetBase.registry.items():
        for f in fsb.__chalk_group_by_materialized_windows__:
            # Fix up group by window materializations like .group_by(...).agg(...):
            #   num_theorem_lines_by_author: DataFrame = group_by_windowed(
            #       "1m", "2m", materialization={...},
            #       expression=_.theorems.group_by(_.author).agg(_.num_lines.sum()),
            #   )
            try:
                mat = parse_grouped_window(f=f)
                gbw = f.group_by_windowed
                assert gbw is not None
                gbw._window_materialization_parsed = mat
                f.window_materialization_parsed = mat
            except ChalkParseError as e:
                error = e.args[0]
                lsp_error_builder = fsb.__chalk_error_builder__
                lsp_error_builder.add_diagnostic(
                    message=f"The materialized feature '{f.name}' is incorrectly configured.",
                    label=error,
                    range=lsp_error_builder.property_value_kwarg_range(
                        feature_name=f.attribute_name,
                        kwarg="expression",
                    )
                    or lsp_error_builder.property_range(feature_name=f.attribute_name),
                    code="42",
                )

        # `__chalk_features_raw__` rather than `.features`: the latter resolves type hints for
        # the whole class, which fails for classes whose forward references are only resolvable
        # in their defining scope. Detecting a `history_fold` needs the expression tree only.
        for f in fsb.__chalk_features_raw__:
            # `feature(expression=..., materialization=True)` reaches here as a plain scalar
            # feature rather than through `windowed(..., materialization=...)`. Register it as a
            # materialized window before the loop below parses them, so it takes exactly the same
            # path as every other materialized aggregation from here on.
            #
            # Normally the class decorator has already resolved `True` into a config, so this only
            # fires for a feature set built without it. The two have to agree, which is why both
            # spell the ever-open bucket the same way.
            if f.window_materialization is not True:
                continue
            f.window_materialization = MaterializationWindowConfig(bucket_duration=CHALK_MAX_TIMEDELTA)
            fsb.__chalk_materialized_windows__.append(f)

        for f in fsb.__chalk_materialized_windows__:
            # Fix up materialized windows without group by
            #   sum_spending: DataFrame = group_by_windowed(
            #       "1m", "2m", materialization={...},
            #       expression=_.transactions[_.amount].sum(),
            #   )

            try:
                f.window_materialization_parsed = parse_windowed_materialization(f=f)
            except ChalkParseError as e:
                error = e.args[0]
                f.lsp_error_builder.add_diagnostic(
                    message=f"The windowed materialization on feature '{f.window_stem}' is incorrectly configured.",
                    label=error,
                    range=(_underscore_source_range(e.at) if isinstance(e, _BucketOnParseError) else None)
                    or f.lsp_error_builder.property_value_kwarg_range(
                        feature_name=f.window_stem,
                        kwarg="expression",
                    )
                    or f.lsp_error_builder.property_range(feature_name=f.window_stem),
                    code="39",
                )


def parse_grouped_window(f: Feature) -> WindowConfigResolved:
    """
    _.transactions.group_by(_.mcc).agg(_.amount.sum())
    """
    assert f.features_cls is not None
    expr = f.underscore_expression
    if not isinstance(expr, UnderscoreCall):
        raise ChalkParseError("group expression should end with `.agg(...)`")
    pyarrow_dtype = f.converter.pyarrow_dtype
    kind = f.typ.parsed_annotation

    assert f.group_by_windowed is not None

    materialization = f.group_by_windowed._materialization
    bucket_duration_str = (
        materialization.get("bucket_duration", None) if isinstance(materialization, dict) else f.window_duration
    )
    assert bucket_duration_str is not None
    bucket_duration_seconds = abs(parse_chalk_duration_s(bucket_duration_str))

    bucket_start = datetime.fromtimestamp(0, tz=timezone.utc)
    if isinstance(materialization, dict):
        bucket_start = materialization.get("bucket_start", bucket_start)

    call_expr = expr
    call_exp_parent = call_expr._chalk__parent
    if not isinstance(call_exp_parent, UnderscoreAttr):
        raise ChalkParseError("expected a `.agg(...) call")

    agg_function_name = call_exp_parent._chalk__attr
    if agg_function_name != "agg":
        raise ChalkParseError(f"expected a `.agg(...) call, but found the function call `{agg_function_name}`")

    if len(call_expr._chalk__kwargs):
        raise ChalkParseError("aggregations should not be supplied as keyword arguments")

    if len(call_expr._chalk__args) != 1:
        raise ChalkParseError("expected a single aggregation function")

    aggregation_expr = call_expr._chalk__args[0]

    parsed_agg = _parse_agg_function_call(aggregation_expr)
    aggregation = parsed_agg.aggregation
    par = parsed_agg.operand
    aggregation_kwargs = parsed_agg.aggregation_kwargs
    additional_features = parsed_agg.additional_features

    # If it's an error, we'll tolerate `.count()`, so leave it be for now.
    try:
        child_feature_name = _parse_projection(par)
        child_feature_version = par._chalk__version if isinstance(par, UnderscoreAttr) else None
    except ChalkParseError:
        child_feature_name = None
        child_feature_version = None
    if not isinstance(par, UnderscoreAttr) and not isinstance(par, UnderscoreRoot):
        raise ChalkParseError("expected a feature, like `_.amount`")

    group_by_call = call_exp_parent._chalk__parent
    if not isinstance(group_by_call, UnderscoreCall):
        raise ChalkParseError("expected a group_by expression")

    group_by_call_parent = group_by_call._chalk__parent
    if not isinstance(group_by_call_parent, UnderscoreAttr):
        raise ChalkParseError("expected a group_by expression")

    group_by_call_attr = group_by_call_parent._chalk__attr
    if group_by_call_attr != "group_by":
        raise ChalkParseError("expected a group_by expression")

    group_key_exprs = group_by_call._chalk__args

    if len(group_by_call._chalk__kwargs) > 0:
        raise ChalkParseError("group_by should not have any keyword arguments, only arguments")

    group_keys: list[str] = []
    for group_key_expr in group_key_exprs:
        group_key = _parse_projection(group_key_expr)
        group_keys.append(group_key)

    # _.transactions.group_by(_.mcc).agg(_.amount.sum())

    has_many_parent = group_by_call_parent._chalk__parent

    # this one has filters in it
    filters: list[UnderscoreFunction] = []
    if isinstance(has_many_parent, UnderscoreItem):
        extracted = extract_filters_and_projections(has_many_parent)
        projections = extracted.projections
        filters = extracted.filters

        if len(projections) != 0:
            raise ChalkParseError(
                "projections for the group_by should appear in the `.agg` call, like `.agg(_.amount.sum())`"
            )

        has_many_parent = has_many_parent._chalk__parent

    has_many_name = _parse_projection(has_many_parent)

    aggregate_on_refs: list[AggregationColumnRef] = (
        []
        if child_feature_name is None
        else [AggregationColumnRef(name=child_feature_name, version=child_feature_version)]
    ) + additional_features

    resolution = _get_has_many_class(
        parent=f.features_cls,
        has_many_feature_name=has_many_name,
        group_names=group_keys,
        aggregated_feature_refs=aggregate_on_refs,
    )
    joined_class = resolution.joined_class
    group_key_features = resolution.group_by_features
    aggregated_features = resolution.aggregated_features
    _check_types(
        feature_name=f.name,
        aggregation=aggregation,
        joined_feature=aggregated_features[0] if aggregated_features else None,
        this_annotation=kind,
    )

    parsed_filters = clean_filters(joined_class, filters)

    if isinstance(f.window_materialization, dict) and "visibility_feature" in f.window_materialization:
        raise ChalkParseError(f"'{f.fqn}': group_by_windowed does not support visibility_feature")

    if isinstance(f.window_materialization, dict) and f.window_materialization.get("cached_values_only", False):
        raise ChalkParseError(
            f"The feature '{f.fqn}' sets `cached_values_only`, which applies only to windowed scalar "
            + "aggregations, not to `group_by_windowed`."
        )

    if bucket_start.tzinfo is None:
        bucket_start = bucket_start.replace(tzinfo=timezone.utc)
    bucket_start = bucket_start.astimezone(tz=timezone.utc)

    cfg = WindowConfigResolved(
        namespace=joined_class.namespace,
        group_by=group_key_features,
        bucket_duration_seconds=bucket_duration_seconds,
        bucket_start=bucket_start,
        aggregation=aggregation,
        aggregate_on=aggregated_features,
        aggregation_kwargs=aggregation_kwargs,
        pyarrow_dtype=pyarrow_dtype,
        filters=parsed_filters,
        backfill_resolver=(
            _try_parse_resolver_fqn(
                "backfill_resolver",
                f.window_materialization.get("backfill_resolver", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        backfill_schedule=(
            f.window_materialization.get("backfill_schedule", None)
            if isinstance(f.window_materialization, dict)
            else None
        ),
        backfill_tags=(
            f.window_materialization.get("backfill_tags", None) if isinstance(f.window_materialization, dict) else None
        ),
        backfill_lookback_duration_seconds=(
            _try_parse_duration(
                "backfill_lookback_duration",
                f.window_materialization.get("backfill_lookback_duration", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        backfill_start_time=(
            _try_parse_datetime(
                "backfill_start_time",
                f.window_materialization.get("backfill_start_time", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        continuous_resolver=(
            _try_parse_resolver_fqn(
                "continuous_resolver",
                f.window_materialization.get("continuous_resolver", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        continuous_buffer_duration_seconds=(
            _try_parse_duration(
                "continuous_buffer_duration",
                f.window_materialization.get("continuous_buffer_duration", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        offline_continuous_buffer_duration_seconds=(
            _try_parse_duration(
                "offline_continuous_buffer_duration",
                f.window_materialization.get("offline_continuous_buffer_duration", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        cache_aggregated_values=(
            f.window_materialization.get("cache_aggregated_values", False)
            if isinstance(f.window_materialization, dict)
            else False
        ),
        # A group-by aggregation resolves to a DataFrame rather than a cached scalar, so there is
        # no cached value for `cached_values_only` to restrict online queries to.
        cached_values_only=False,
        allow_filter_migration=(
            f.window_materialization.get("allow_filter_migration", False)
            if isinstance(f.window_materialization, dict)
            else False
        ),
    )

    return cfg


@dataclass(frozen=True, kw_only=True)
class _FiltersAndProjections:
    projections: list[
        UnderscoreAttr
    ]  # feature references inside the `[...]`, e.g. the `_.amount` in `_.children[_.amount]`
    filters: list[
        UnderscoreFunction
    ]  # boolean filter expressions inside the `[...]`, e.g. the `_.x > 0` in `_.children[_.x > 0]`


def extract_filters_and_projections(
    expr: Underscore,
) -> _FiltersAndProjections:
    projections: list[UnderscoreAttr] = []
    filters: list[UnderscoreFunction] = []
    if not isinstance(expr, UnderscoreItem):
        raise ChalkParseError("expected a feature, like `_.amount`, or a filter, like `_.amount > 0`")

    keys = expr._chalk__key
    if not isinstance(keys, tuple):  # pyright: ignore[reportUnnecessaryIsInstance]
        keys = (keys,)

    for k in keys:
        if isinstance(k, UnderscoreFunction):
            filters.append(k)
        elif isinstance(k, UnderscoreAttr):
            projections.append(k)
        else:
            raise ChalkParseError("expected a feature, like `_.amount`, or a filter, like `_.amount > 0`")

    return _FiltersAndProjections(projections=projections, filters=filters)


def clean_filters(
    joined_class: Type[Features], filters: list[UnderscoreFunction], *, keep_query_row_operands: bool = False
) -> List[Filter]:
    """Resolve each filter's `_.<attr>` operands against `joined_class`.

    With `keep_query_row_operands`, a `__.<attr>` operand names a feature of the query row rather
    than of `joined_class`, so it is left as an underscore for the engine to resolve.
    """
    parsed_filters: List[Filter] = []
    for filt in filters:
        op = filt._chalk__function_name

        # Translate F.is_null(x) -> x == None and F.is_not_null(x) -> x != None so unary
        # null-check functions can be used as filters.
        if op == "is_null" and len(filt._chalk__args) == 1:
            op = "=="
            left = filt._chalk__args[0]
            right = None
        elif (
            op == "~"
            and len(filt._chalk__args) == 1
            and isinstance(filt._chalk__args[0], UnderscoreFunction)
            and filt._chalk__args[0]._chalk__function_name == "is_null"
            and len(filt._chalk__args[0]._chalk__args) == 1
        ):
            op = "!="
            left = filt._chalk__args[0]._chalk__args[0]
            right = None
        else:
            if len(filt._chalk__args) < 2:
                raise ChalkParseError(
                    f"expected a boolean operation for the filter, like `_.amount > 0`, but found `{op}`"
                )
            left = filt._chalk__args[0]
            right = filt._chalk__args[1]

        if op not in ("==", "!=", ">", "<", ">=", "<=", "in"):
            raise ChalkParseError(f"expected a boolean operation for the filter, like `_.amount > 0`, but found `{op}`")

        if isinstance(left, UnderscoreAttr) and not (keep_query_row_operands and _is_query_row_feature(left)):
            left_attr = left._chalk__attr
            if left_attr not in ("chalk_window", "chalk_now"):
                try:
                    left = getattr(joined_class, left_attr)
                except Exception:
                    raise ChalkParseError(f"could not find feature '{left_attr}' in the joined class")
            if left_attr == "chalk_now":
                left = Now

        if isinstance(right, UnderscoreAttr) and not (keep_query_row_operands and _is_query_row_feature(right)):
            right_attr = right._chalk__attr
            if right_attr not in ("chalk_window", "chalk_now"):
                try:
                    right = getattr(joined_class, right_attr)
                except Exception:
                    raise ChalkParseError(f"could not find feature '{right_attr}' in the joined class")
            if right_attr == "chalk_now":
                right = Now

        parsed_filter = Filter(lhs=left, operation=op, rhs=right)
        parsed_filters.append(parsed_filter)

    return parsed_filters


_WINDOW_BOUND_COMPARISONS = ("<", "<=", ">", ">=")


def _is_query_row_feature(expr: UnderscoreAttr) -> bool:
    """Whether `expr` is `__.<feature>`, other than the query time `__.chalk_now`."""
    return isinstance(expr._chalk__parent, DoubleUnderscore) and expr._chalk__attr != "chalk_now"


_NOW_ATTRS = ("chalk_now", "chalk_window")


@dataclass(frozen=True)
class _BucketOnChain:
    """A materialized aggregation written as `<source>.where(...).materialize_bucket_on(...).where(...)`.

    The filters before `materialize_bucket_on` select rows and form the series identity; the filters after
    it bound the window over the bucket column. Both lower into the same flat filter list that
    `<source>[..., <row filter>, <bound>]` produces, so the explicit spelling keeps the series
    key of the bracket spelling it replaces. The engine reads the bucket column off the
    expression itself rather than guessing it from the bounds.
    """

    source: Underscore
    row_filters: list[UnderscoreFunction]
    bucket_call: UnderscoreCall
    bucket_column: UnderscoreAttr
    resolution: timedelta | None
    window_bounds: list[UnderscoreFunction]
    full_expr: Underscore | None
    """The whole expression the chain was read from, for error messages."""


def _as_method_call(expr: Any, method: str) -> UnderscoreCall | None:
    if (
        isinstance(expr, UnderscoreCall)
        and isinstance(expr._chalk__parent, UnderscoreAttr)
        and expr._chalk__parent._chalk__attr == method
    ):
        return expr
    return None


def _peel_where_calls(expr: Any, full_expr: Underscore | None) -> tuple[Any, list[UnderscoreFunction]]:
    """Strip trailing `.where(...)` calls, returning the receiver and the filters in source order."""
    calls: list[UnderscoreCall] = []
    while (call := _as_method_call(expr, "where")) is not None:
        calls.append(call)
        expr = call._chalk__parent._chalk__parent
    filters: list[UnderscoreFunction] = []
    for call in reversed(calls):
        if len(call._chalk__kwargs) != 0:
            raise _BucketOnParseError(f"`.where(...)` does not accept keyword arguments in `{full_expr}`", call)
        if len(call._chalk__args) == 0:
            raise _BucketOnParseError(f"`.where(...)` requires at least one filter in `{full_expr}`", call)
        for arg in call._chalk__args:
            if not isinstance(arg, UnderscoreFunction):
                raise _BucketOnParseError(
                    f"expected a filter, like `_.amount > 0`, but found `{arg}` in `{full_expr}`",
                    arg if isinstance(arg, Underscore) else call,
                )
            filters.append(arg)
    return expr, filters


def _mentions_now_or_outer(expr: Any) -> bool:
    """Whether `expr` refers to `__`, `_.chalk_now`, or `_.chalk_window`.

    `_.chalk_now` is spelled on `_` but is a property of the query row, not of the aggregated
    child row -- morally it is `__.chalk_now` -- and `_.chalk_window` is an offset from it.
    """
    if isinstance(expr, DoubleUnderscore):
        return True
    if isinstance(expr, UnderscoreAttr):
        if isinstance(expr._chalk__parent, UnderscoreRoot) and expr._chalk__attr in _NOW_ATTRS:
            return True
        return _mentions_now_or_outer(expr._chalk__parent)
    if isinstance(expr, UnderscoreItem):
        return _mentions_now_or_outer(expr._chalk__parent) or any(_mentions_now_or_outer(k) for k in expr._chalk__key)
    if isinstance(expr, UnderscoreCall):
        return (
            _mentions_now_or_outer(expr._chalk__parent)
            or any(_mentions_now_or_outer(a) for a in expr._chalk__args)
            or any(_mentions_now_or_outer(v) for v in expr._chalk__kwargs.values())
        )
    if isinstance(expr, UnderscoreFunction):
        return any(_mentions_now_or_outer(a) for a in expr._chalk__args) or any(
            _mentions_now_or_outer(v) for v in expr._chalk__kwargs.values()
        )
    if isinstance(expr, UnderscoreCast):
        return _mentions_now_or_outer(expr._chalk__value)
    if isinstance(expr, (list, tuple)):
        return any(_mentions_now_or_outer(e) for e in expr)
    return False


def _is_now(expr: Any) -> bool:
    """Whether `expr` is `_.chalk_now` or `__.chalk_now`, which both mean the query row's time."""
    return (
        isinstance(expr, UnderscoreAttr)
        and isinstance(expr._chalk__parent, (UnderscoreRoot, DoubleUnderscore))
        and expr._chalk__attr == "chalk_now"
    )


def _now_as_chalk_now(expr: Any) -> Any:
    """`expr` with every `__.chalk_now` spelled `_.chalk_now`, for checks that only know the latter.

    Unchanged nodes are returned as they are, and rebuilt ones keep their source location, so a
    diagnostic about the result still points at what the user wrote.
    """
    rebuilt: Any
    if _is_now(expr) and isinstance(expr._chalk__parent, DoubleUnderscore):
        rebuilt = UnderscoreAttr(UnderscoreRoot(), "chalk_now", expr_id=expr._chalk__expr_id)
    elif isinstance(expr, UnderscoreFunction):
        args = [_now_as_chalk_now(a) for a in expr._chalk__args]
        kwargs = {k: _now_as_chalk_now(v) for k, v in expr._chalk__kwargs.items()}
        if all(new is old for new, old in zip(args, expr._chalk__args)) and all(
            kwargs[k] is v for k, v in expr._chalk__kwargs.items()
        ):
            return expr
        rebuilt = UnderscoreFunction(expr._chalk__function_name, *args, _chalk__expr_id=expr._chalk__expr_id, **kwargs)
    elif isinstance(expr, UnderscoreCast):
        value = _now_as_chalk_now(expr._chalk__value)
        if value is expr._chalk__value:
            return expr
        rebuilt = UnderscoreCast(value, expr._chalk__to_type, expr_id=expr._chalk__expr_id)
    else:
        return expr
    rebuilt._chalk_definition_location = expr._chalk_definition_location
    return rebuilt


def _is_root_attr(expr: Any, attr: str) -> bool:
    return (
        isinstance(expr, UnderscoreAttr)
        and isinstance(expr._chalk__parent, UnderscoreRoot)
        and expr._chalk__attr == attr
    )


def _is_window_far_edge(expr: Any) -> bool:
    """Whether `expr` is literally `_.chalk_now - _.chalk_window`, or its shorthand `_.chalk_window`."""
    if _is_root_attr(expr, "chalk_window"):
        return True
    return (
        isinstance(expr, UnderscoreFunction)
        and expr._chalk__function_name == "-"
        and len(expr._chalk__args) == 2
        and len(expr._chalk__kwargs) == 0
        and _is_root_attr(expr._chalk__args[0], "chalk_now")
        and _is_root_attr(expr._chalk__args[1], "chalk_window")
    )


def _is_constant_offset_from_now(expr: Any) -> bool:
    """Whether `expr` is `_.chalk_now` or `_.chalk_window`, optionally `+`/`-` constant timedeltas.

    These bounds are a fixed offset from the query time, so every row reads the same window.
    """
    if _is_now(expr) or _is_window_far_edge(expr):
        return True
    if isinstance(expr, UnderscoreAttr):
        return isinstance(expr._chalk__parent, UnderscoreRoot) and expr._chalk__attr in _NOW_ATTRS
    if isinstance(expr, UnderscoreFunction) and expr._chalk__function_name in ("+", "-"):
        args = expr._chalk__args
        return (
            len(args) == 2
            and len(expr._chalk__kwargs) == 0
            and isinstance(args[1], timedelta)
            and _is_constant_offset_from_now(args[0])
        )
    return False


def _query_row_bound_problem(expr: Any) -> Optional[Any]:
    """The part of a per-row bound the engine cannot evaluate for the query row, or `None`.

    A bound that is not a fixed offset from now is evaluated once per query row, before any
    aggregated row is read, so it may refer only to the query row: its features, `__.<feature>`,
    and its time, `_.chalk_now` or `__.chalk_now`, combined with constants and functions. A column
    of the aggregated rows, like `_.amount`, would need a filter after bucketing, which a
    materialized aggregation cannot apply.
    """
    if _is_now(expr):
        return None
    if isinstance(expr, UnderscoreAttr):
        if isinstance(expr._chalk__parent, DoubleUnderscore) and expr._chalk__attr != "chalk_window":
            return None
        return expr
    if isinstance(expr, UnderscoreFunction):
        for arg in (*expr._chalk__args, *expr._chalk__kwargs.values()):
            if (problem := _query_row_bound_problem(arg)) is not None:
                return problem
        return None
    if isinstance(expr, UnderscoreCast):
        return _query_row_bound_problem(expr._chalk__value)
    if isinstance(expr, Underscore):
        return expr
    return None


def _query_row_bound_features(expr: Any) -> list[UnderscoreAttr]:
    """Every `__.<feature>` a per-row bound reads, in source order."""
    if isinstance(expr, UnderscoreAttr):
        if isinstance(expr._chalk__parent, DoubleUnderscore) and not _is_now(expr):
            return [expr]
        return []
    if isinstance(expr, UnderscoreFunction):
        return [
            f for arg in (*expr._chalk__args, *expr._chalk__kwargs.values()) for f in _query_row_bound_features(arg)
        ]
    if isinstance(expr, UnderscoreCast):
        return _query_row_bound_features(expr._chalk__value)
    return []


def _window_bound_edge(bound: UnderscoreFunction, bucket_column: UnderscoreAttr) -> Any:
    """The side of a validated window bound that is not the bucket column."""
    lhs, rhs = bound._chalk__args
    return rhs if _is_bare_column(lhs, bucket_column) else lhs


def _is_bare_column(expr: Any, column: UnderscoreAttr) -> bool:
    return (
        isinstance(expr, UnderscoreAttr)
        and isinstance(expr._chalk__parent, UnderscoreRoot)
        and expr._chalk__attr == column._chalk__attr
        and expr._chalk__version == column._chalk__version
    )


def _is_mandatory_lower_window_bound(bound: UnderscoreFunction, bucket_column: UnderscoreAttr) -> bool:
    """Whether `bound` is literally `<column> > _.chalk_now - _.chalk_window` (or `>=`, or the `_.chalk_window` shorthand)."""
    return (
        bound._chalk__function_name in (">", ">=")
        and len(bound._chalk__args) == 2
        and _is_bare_column(bound._chalk__args[0], bucket_column)
        and _is_window_far_edge(bound._chalk__args[1])
    )


def _is_upper_window_bound(bound: UnderscoreFunction, bucket_column: UnderscoreAttr) -> bool:
    """Whether a validated bound caps the bucket column from above, written in either operand order."""
    op = bound._chalk__function_name
    column_on_left = _is_bare_column(bound._chalk__args[0], bucket_column)
    return op in ("<", "<=") if column_on_left else op in (">", ">=")


def _validate_window_bound(
    bound: UnderscoreFunction, bucket_column: UnderscoreAttr, full_expr: Underscore | None
) -> None:
    """A filter after `.materialize_bucket_on(...)` must be `<bucket column> <cmp> <edge>`, in either order.

    How a bucket that only partly matches a bound is treated depends on how the aggregation is read:

    - Online lookups read whole buckets, so a bucket straddling either bound counts in full. They
      also count a bucket that starts exactly on the upper bound, as if it were written `<=`.
    - Offline queries recomputed from raw rows filter every row against the bound itself, so the
      same feature can differ between online and offline by up to one bucket of rows at each edge.
    - A continuous buffer recomputes `[upper bound - buffer, upper bound)` from raw rows, so with
      one configured the upper edge is exact on both paths.
    - Tile-backed offline queries count a bucket straddling the lower bound in full but drop one
      straddling the upper bound.

    No bound is implied: the window is exactly the bounds written. The lower bound
    `_.ts > _.chalk_now - _.chalk_window` is required, because it sets how long buckets are kept,
    and so is an upper bound that is a fixed offset from now. Further bounds on either side, fixed
    or written against the query row (`_.ts < __.cutoff`, evaluated for each row), only narrow the
    window, and each is treated at its edge as above.
    """
    op = bound._chalk__function_name
    args = bound._chalk__args
    if op not in _WINDOW_BOUND_COMPARISONS or len(args) != 2 or len(bound._chalk__kwargs) != 0:
        raise _BucketOnParseError(
            f"the filter `{bound}` after `.materialize_bucket_on({bucket_column})` must be a comparison (<, <=, >, >=) "
            + f"between `{bucket_column}` and a bound like `_.chalk_now - timedelta(days=2)` in `{full_expr}`",
            bound,
        )
    lhs, rhs = args
    if _is_bare_column(lhs, bucket_column):
        edge = rhs
    elif _is_bare_column(rhs, bucket_column):
        edge = lhs
    else:
        raise _BucketOnParseError(
            f"the filter `{bound}` after `.materialize_bucket_on({bucket_column})` must compare `{bucket_column}` itself, "
            + f"unmodified, against a window bound in `{full_expr}`. "
            + "Filters on any other column belong before `.materialize_bucket_on(...)`.",
            bound,
        )
    if not _mentions_now_or_outer(edge):
        raise _BucketOnParseError(
            f"the filter `{bound}` after `.materialize_bucket_on({bucket_column})` must bound `{bucket_column}` "
            + f"relative to `_.chalk_now` or `__`, but `{edge}` refers to neither, in `{full_expr}`. "
            + "Filters that select rows belong before `.materialize_bucket_on(...)`.",
            bound,
        )
    if _is_constant_offset_from_now(edge):
        return
    problem = _query_row_bound_problem(edge)
    if problem is not None:
        raise _BucketOnParseError(
            f"the window bound `{edge}` in `{full_expr}` refers to `{problem}`, but a bound after "
            + "`.materialize_bucket_on(...)` may only refer to features of the query row, like `__.<feature>`, "
            + "and its time, `_.chalk_now`. Filters on the aggregated rows belong before `.materialize_bucket_on(...)`.",
            bound,
        )


def _bucket_column_type_error(bucket_column: UnderscoreAttr, dtype: pa.DataType) -> str:
    """The error for a bucket column whose type is not a timestamp.

    Buckets and window bounds are timestamp arithmetic, so the column's pyarrow type -- not its
    Python annotation -- is what has to be a timestamp.
    """
    return (
        f"`.materialize_bucket_on({bucket_column})` must name a timestamp column, but `{bucket_column}` has type "
        + f"`{dtype}`; use a `datetime` or `FeatureTime` column"
    )


def _underscore_source_range(node: Any) -> RangeGQL | None:
    """The source range of an underscore node, for a diagnostic that points at it.

    The AST node of `<receiver>.method(...)` starts at the beginning of the whole receiver chain,
    so a method call's range starts at `method` instead, read off its attribute node.
    """
    if not isinstance(node, Underscore):
        return None
    location = node._chalk_definition_location
    if location is None or location.end_line is None or location.end_column is None:
        return None
    start_line, start_column = location.line, location.column
    if isinstance(node, UnderscoreCall) and isinstance(node._chalk__parent, UnderscoreAttr):
        method = node._chalk__parent
        method_location = method._chalk_definition_location
        if (
            method_location is not None
            and method_location.end_line is not None
            and method_location.end_column is not None
        ):
            start_line = method_location.end_line
            start_column = method_location.end_column - len(method._chalk__attr)
    # Definition locations are 1-based source lines; LSP lines are 0-based.
    return RangeGQL(
        start=PositionGQL(line=start_line - 1, character=start_column),
        end=PositionGQL(line=location.end_line - 1, character=location.end_column),
    )


def _find_method_call(expr: Any, method: str) -> UnderscoreCall | None:
    """The first `<receiver>.<method>(...)` call anywhere in `expr`, or `None`."""
    if (call := _as_method_call(expr, method)) is not None:
        return call
    children: list[Any]
    if isinstance(expr, UnderscoreAttr):
        children = [expr._chalk__parent]
    elif isinstance(expr, UnderscoreItem):
        children = [expr._chalk__parent, *expr._chalk__key]
    elif isinstance(expr, UnderscoreCall):
        children = [expr._chalk__parent, *expr._chalk__args, *expr._chalk__kwargs.values()]
    elif isinstance(expr, UnderscoreFunction):
        children = [*expr._chalk__args, *expr._chalk__kwargs.values()]
    elif isinstance(expr, UnderscoreCast):
        children = [expr._chalk__value]
    elif isinstance(expr, (list, tuple)):
        children = list(expr)
    else:
        return None
    for child in children:
        if (found := _find_method_call(child, method)) is not None:
            return found
    return None


def _peel_bucket_on_chain(operand: Any, full_expr: Underscore | None) -> _BucketOnChain | None:
    """Parse `<source>.where(...)*.materialize_bucket_on(...).where(...)*`, or `None` if there is no `materialize_bucket_on`.

    Without `materialize_bucket_on` nothing is checked and the operand is left to its existing parser or
    validator, which treat `.where` exactly as they did before `materialize_bucket_on` existed.
    """
    receiver = operand
    while (where_call := _as_method_call(receiver, "where")) is not None:
        receiver = where_call._chalk__parent._chalk__parent
    if _as_method_call(receiver, "materialize_bucket_on") is None:
        return None

    before_bounds, window_bounds = _peel_where_calls(operand, full_expr)
    bucket_call = _as_method_call(before_bounds, "materialize_bucket_on")
    if bucket_call is None:
        return None

    if len(bucket_call._chalk__args) != 1:
        raise _BucketOnParseError(
            f"`.materialize_bucket_on(...)` takes exactly one positional argument, the column to bucket on, in `{full_expr}`",
            bucket_call,
        )
    bucket_column = bucket_call._chalk__args[0]
    if (
        isinstance(bucket_column, UnderscoreAttr)
        and isinstance(bucket_column._chalk__parent, UnderscoreRoot)
        and bucket_column._chalk__attr in _NOW_ATTRS
    ):
        raise _BucketOnParseError(
            f"`.materialize_bucket_on({bucket_column})` must name a timestamp column of the aggregated rows, like "
            + f"`_.ts`, but `{bucket_column}` is relative to the time of the query, not a column of the rows. "
            + f"Compare against it in a `.where(...)` after `.materialize_bucket_on(...)` instead, in `{full_expr}`",
            bucket_column,
        )
    if not isinstance(bucket_column, UnderscoreAttr) or not isinstance(bucket_column._chalk__parent, UnderscoreRoot):
        raise _BucketOnParseError(
            "`.materialize_bucket_on(...)` must name a column of the aggregated namespace, like `_.ts`, "
            + f"but got `{bucket_column}` in `{full_expr}`",
            bucket_column if isinstance(bucket_column, Underscore) else bucket_call,
        )
    unexpected_kwargs = [k for k in bucket_call._chalk__kwargs if k != "resolution"]
    if unexpected_kwargs:
        raise _BucketOnParseError(
            f"unexpected keyword arguments for `.materialize_bucket_on(...)`: {', '.join(sorted(unexpected_kwargs))}",
            bucket_call,
        )
    resolution: timedelta | None = None
    if "resolution" in bucket_call._chalk__kwargs:
        raw_resolution = bucket_call._chalk__kwargs["resolution"]
        if not isinstance(raw_resolution, (str, timedelta)):
            raise _BucketOnParseError(
                "`.materialize_bucket_on(resolution=...)` must be a duration, like `timedelta(days=1)` or '1d', "
                + f"but got `{raw_resolution!r}`",
                bucket_call,
            )
        try:
            resolution = parse_chalk_duration(raw_resolution)
        except ValueError as e:
            raise _BucketOnParseError(
                f"invalid `.materialize_bucket_on(resolution=...)`: {e.args[0] if e.args else e}", bucket_call
            ) from e
        if resolution <= timedelta(0):
            raise _BucketOnParseError(
                f"`.materialize_bucket_on(resolution=...)` must be positive, but got `{raw_resolution!r}`", bucket_call
            )
        # Bucket widths are stored in whole seconds (`bucket_duration_seconds`), so a fractional
        # resolution would be silently truncated to a different width.
        if resolution % timedelta(seconds=1) != timedelta(0):
            raise _BucketOnParseError(
                f"`.materialize_bucket_on(resolution={raw_resolution!r})` would be truncated, because bucket widths are a "
                + "whole number of seconds; use a resolution that is a whole number of seconds",
                bucket_call,
            )

    source, row_filters = _peel_where_calls(bucket_call._chalk__parent._chalk__parent, full_expr)
    if _as_method_call(source, "materialize_bucket_on") is not None:
        raise _BucketOnParseError(
            f"`.materialize_bucket_on(...)` can only be called once, in `{full_expr}`", bucket_call
        )

    # With an explicit bucket column, filters are spelled only with `.where(...)`, so a filter's
    # position says what it is: everything before `materialize_bucket_on` selects rows, everything after
    # bounds the window. The brackets only select the aggregated column.
    if isinstance(source, UnderscoreItem):
        bracket_filters = [k for k in source._chalk__key if isinstance(k, UnderscoreFunction)]
        if bracket_filters:
            columns = [k for k in source._chalk__key if not isinstance(k, UnderscoreFunction)]
            selected = (
                f"{source._chalk__parent}[{', '.join(str(c) for c in columns)}]"
                if columns
                else str(source._chalk__parent)
            )
            filter_list = ", ".join(str(f) for f in bracket_filters)
            raise _BucketOnParseError(
                f"`.materialize_bucket_on(...)` requires filters to be written with `.where(...)`, not inside `[...]`: "
                + f"write `{selected}.where({filter_list}).materialize_bucket_on(...)` instead of `{source}.materialize_bucket_on(...)`, "
                + f"in `{full_expr}`",
                bracket_filters[0],
            )
    # Rejecting window-relative row filters keeps the engine's split of the flat filter list
    # unambiguous.
    for row_filter in row_filters:
        if _mentions_now_or_outer(row_filter):
            raise _BucketOnParseError(
                f"the filter `{row_filter}` refers to `_.chalk_now`, `_.chalk_window`, or `__`, so it must come "
                + f"after `.materialize_bucket_on(...)`, as a bound on `{bucket_column}`, in `{full_expr}`",
                row_filter,
            )

    for bound in window_bounds:
        _validate_window_bound(bound, bucket_column, full_expr)

    return _BucketOnChain(
        source=source,
        row_filters=row_filters,
        bucket_call=bucket_call,
        bucket_column=bucket_column,
        resolution=resolution,
        window_bounds=window_bounds,
        full_expr=full_expr,
    )


def _check_required_window_bounds(chain: _BucketOnChain) -> None:
    """Require the two bounds a `materialize_bucket_on` window is built from; nothing is implied.

    The lower bound `<column> > _.chalk_now - _.chalk_window` sets how long buckets are kept, and an
    upper bound that is a fixed offset from now sets where every read stops. Any other bound only
    narrows the window, so it cannot stand in for either. When a bound comes close, the error points
    at it and says why it does not count; otherwise it points at `.materialize_bucket_on(...)`.

    This runs after every other check on the chain, so a broken bucket column or filter is
    reported before a missing bound.
    """
    column = chain.bucket_column
    full_expr = chain.full_expr
    required_lower = f"{column} > _.chalk_now - _.chalk_window"
    lowers = [b for b in chain.window_bounds if not _is_upper_window_bound(b, column)]
    uppers = [b for b in chain.window_bounds if _is_upper_window_bound(b, column)]

    if not any(_is_mandatory_lower_window_bound(b, column) for b in lowers):
        reversed_required = next((b for b in lowers if _is_window_far_edge(_window_bound_edge(b, column))), None)
        if reversed_required is not None:
            raise _BucketOnParseError(
                f"write the required lower bound `{reversed_required}` with `{column}` on the left, as "
                + f"`{required_lower}`, in `{full_expr}`",
                reversed_required,
            )
        if lowers:
            narrowing = lowers[0]
            kind = (
                "is evaluated for each query row"
                if not _is_constant_offset_from_now(_window_bound_edge(narrowing, column))
                else "is not the window's own lower edge"
            )
            raise _BucketOnParseError(
                f"the lower bound `{narrowing}` {kind}, so it can only narrow the required lower bound "
                + f"`{required_lower}`, which sets how long buckets are kept. Add `{required_lower}` to the "
                + f"`.where(...)`; `{narrowing}` may stay beside it, in `{full_expr}`",
                narrowing,
            )
        raise _BucketOnParseError(
            f"`.materialize_bucket_on({column})` has no lower bound. Add `.where({required_lower})` after it: "
            + "the window's duration sets how long buckets are kept, and further lower bounds may narrow it, "
            + f"in `{full_expr}`",
            chain.bucket_call,
        )

    if not any(_is_constant_offset_from_now(_window_bound_edge(b, column)) for b in uppers):
        if uppers:
            per_row = uppers[0]
            raise _BucketOnParseError(
                f"the upper bound `{per_row}` is evaluated for each query row, so it can only narrow an upper "
                + f"bound that is a fixed offset from `_.chalk_now`. Add one, such as `{column} < _.chalk_now`, "
                + f"beside it, in `{full_expr}`",
                per_row,
            )
        raise _BucketOnParseError(
            f"`.materialize_bucket_on({column})` has no upper bound. Add one that is a fixed offset from "
            + f"`_.chalk_now`, such as `.where({column} < _.chalk_now)`; further upper bounds may narrow it, "
            + f"in `{full_expr}`",
            chain.bucket_call,
        )


def parse_windowed_materialization(f: Feature) -> WindowConfigResolved | None:
    is_history_fold = is_history_fold_expression(f.underscore_expression)
    if f.window_duration is None and not is_history_fold:
        return None
    # A `history_fold` feature is a plain scalar -- the user never writes `windowed(...)` -- but it
    # still materializes as one ever-open bucket per entity. Give it the all-time window that
    # `windowed("all", materialization=True)` would produce, so downstream sees an ordinary
    # single-bucket materialization. `f.window_duration` itself stays None on purpose: setting it
    # would make the feature claim to be a windowed *pseudofeature*, which drives FQN-suffix
    # stripping in `window_stem` and drops the feature from generated stubs.
    window_duration = f.window_duration if f.window_duration is not None else int(CHALK_MAX_TIMEDELTA.total_seconds())
    parsed_agg = _parse_agg_function_call(f.underscore_expression)
    # The fold's step and seed live in the expression rather than in `aggregation_kwargs`:
    # neither is a scalar the proto's kwargs can carry, and both matter only when the fold runs.
    # Lifting them onto the resolved config is what lets the planner build the aggregation.
    fold_kwargs = (
        f.underscore_expression._chalk__kwargs  # pyright: ignore[reportPrivateUsage]
        if is_history_fold and isinstance(f.underscore_expression, UnderscoreCall)
        else {}
    )
    aggregation = parsed_agg.aggregation
    getitem_expression = parsed_agg.operand
    aggregation_kwargs = parsed_agg.aggregation_kwargs
    additional_features = parsed_agg.additional_features

    bucket_on_chain = _peel_bucket_on_chain(getitem_expression, f.underscore_expression)
    if bucket_on_chain is not None:
        getitem_expression = bucket_on_chain.source

    filters: list[UnderscoreFunction] = []
    aggregated_value = None
    aggregated_version: int | None = None
    if isinstance(getitem_expression, UnderscoreItem):
        agg_on = None

        keys = getitem_expression._chalk__key
        if not isinstance(keys, tuple):  # pyright: ignore[reportUnnecessaryIsInstance]
            keys = (keys,)

        for k in keys:
            if isinstance(k, UnderscoreFunction):
                filters.append(k)
            elif isinstance(k, UnderscoreAttr):
                agg_on = k
            else:
                raise ChalkParseError("expected a feature, like `_.amount`, or a filter, like `_.amount > 0`")

        if isinstance(agg_on, UnderscoreAttr):
            aggregated_value = agg_on._chalk__attr
            aggregated_version = agg_on._chalk__version
            if not isinstance(agg_on._chalk__parent, UnderscoreRoot):
                raise ChalkParseError("expected a single feature from the child namespace, like `_.b`")
        elif aggregation != "count":
            raise ChalkParseError(f"missing attribute to aggregate, e.g. `_.a[_.amount].{aggregation}()`")

        child_attr_expression = getitem_expression._chalk__parent
    elif aggregation == "count":
        child_attr_expression = getitem_expression
    else:
        raise ChalkParseError(f"missing attribute to aggregate, e.g. `_.a[_.amount].{aggregation}()`")

    if bucket_on_chain is not None:
        filters = [*filters, *bucket_on_chain.row_filters, *bucket_on_chain.window_bounds]

    if not isinstance(child_attr_expression, UnderscoreAttr):
        raise ChalkParseError(f"expected reference to has-many feature, like _.children[...].{aggregation}()`")

    child_attr_name = child_attr_expression._chalk__attr

    if f.features_cls is None:
        raise ChalkParseError("feature class is None")

    # Resolve a single has-one prefix, if present: `_.user.transactions.count()`. The materialization
    # itself still lives on the foreign has-many namespace (Transaction here); the prefix just tells
    # chalkpy which class to look up the has-many on. We deliberately accept at most one hop — multi-
    # hop chains aren't supported.
    parent_class_for_has_many: Type[Features] = f.features_cls
    if not isinstance(child_attr_expression._chalk__parent, UnderscoreRoot):
        prefix_expr = child_attr_expression._chalk__parent
        if not isinstance(prefix_expr, UnderscoreAttr) or not isinstance(prefix_expr._chalk__parent, UnderscoreRoot):
            raise ChalkParseError(
                f"expected single feature of the child namespace, like `_.{child_attr_name}`, "
                + f"or a single has-one prefix like `_.<has_one>.{child_attr_name}`"
            )
        has_one_attr_name = prefix_expr._chalk__attr
        try:
            has_one_wrapper = getattr(f.features_cls, has_one_attr_name)
        except Exception:
            raise ChalkParseError(
                f"could not find feature '{has_one_attr_name}' on '{_get_printable_name(f.features_cls)}'"
            )
        has_one_candidate = unwrap_feature(has_one_wrapper, raise_error=False)
        if not isinstance(has_one_candidate, Feature):
            raise ChalkParseError(f"the attribute '{has_one_attr_name}' is not a feature")
        if not has_one_candidate.is_has_one:
            raise ChalkParseError(
                f"the attribute '{has_one_attr_name}' on '{_get_printable_name(f.features_cls)}' is not a has-one "
                + "feature; materialized aggregations only support a single has-one prefix before the has-many"
            )
        joined = has_one_candidate.joined_class
        if joined is None:
            raise ChalkParseError(f"has-one feature '{has_one_attr_name}' is not joined to a class")
        parent_class_for_has_many = joined

    aggregate_on_refs: list[AggregationColumnRef] = (
        [] if aggregated_value is None else [AggregationColumnRef(name=aggregated_value, version=aggregated_version)]
    ) + additional_features

    resolution = _get_has_many_class(
        parent=parent_class_for_has_many,
        has_many_feature_name=child_attr_name,
        group_names=[],
        aggregated_feature_refs=aggregate_on_refs,
    )

    # Join-key transitivity is validated engine-side (see
    # _convert_underscore_materialized_aggregation); no need to re-check here.
    joined_class = resolution.joined_class
    group_by_features = resolution.group_by_features
    aggregated_features = resolution.aggregated_features

    if aggregation == "sum" or aggregation == "mean":
        try:
            if issubclass(f.typ.parsed_annotation, Vector):
                aggregation = f"vector_{aggregation}"
        except TypeError:
            # Not a class so not a Vector, skip
            pass

    _check_types(
        feature_name=f.window_stem,
        aggregation=aggregation,
        joined_feature=aggregated_features[0] if aggregated_features else None,
        this_annotation=f.typ.parsed_annotation,
    )

    if f.window_materialization is None:
        raise ChalkParseError("missing 'materialization' in the windowed feature")

    if bucket_on_chain is not None:
        # The engine reads the bucket column off the expression, so it must exist here; a bound
        # names it too, but a chain need not have any bounds.
        bucket_attr = bucket_on_chain.bucket_column._chalk__attr
        try:
            bucket_feature = unwrap_feature(getattr(joined_class, bucket_attr))
        except Exception:
            raise _BucketOnParseError(
                f"`.materialize_bucket_on({bucket_on_chain.bucket_column})` names no feature of '{joined_class.namespace}'",
                bucket_on_chain.bucket_column,
            )
        if bucket_feature.is_has_one or bucket_feature.is_has_many:
            raise _BucketOnParseError(
                f"`.materialize_bucket_on({bucket_on_chain.bucket_column})` must name a scalar or feature-time feature "
                + f"of '{joined_class.namespace}', not a relationship",
                bucket_on_chain.bucket_column,
            )
        bucket_dtype = bucket_feature.converter.pyarrow_dtype
        if not pa.types.is_timestamp(bucket_dtype):
            raise _BucketOnParseError(
                _bucket_column_type_error(bucket_on_chain.bucket_column, bucket_dtype),
                bucket_on_chain.bucket_column,
            )
        for bound in bucket_on_chain.window_bounds:
            query_row_features = _query_row_bound_features(_window_bound_edge(bound, bucket_on_chain.bucket_column))
            if query_row_features and parent_class_for_has_many is not f.features_cls:
                # Through a has-one prefix, `__` would mean the has-one's class rather than the
                # query row the materialized aggregation is looked up for.
                raise _BucketOnParseError(
                    f"the window bound `{bound}` refers to `__`, which is not supported when the has-many "
                    + f"is reached through a has-one, in `{f.underscore_expression}`",
                    bound,
                )
            for attr in query_row_features:
                try:
                    query_row_feature = unwrap_feature(getattr(f.features_cls, attr._chalk__attr))
                except Exception:
                    raise _BucketOnParseError(
                        f"the window bound `{bound}` refers to `{attr}`, but '{f.namespace}' has no feature "
                        + f"'{attr._chalk__attr}'",
                        attr,
                    )
                if query_row_feature.is_has_one or query_row_feature.is_has_many:
                    raise _BucketOnParseError(
                        f"the window bound `{bound}` refers to `{attr}`, which must be a scalar feature of "
                        + f"'{f.namespace}', not a relationship",
                        attr,
                    )

    if bucket_on_chain is not None:
        # Parsed one at a time so an error points at the filter that caused it.
        parsed_filters: list[Filter] = []
        for filt in filters:
            try:
                parsed_filters.extend(clean_filters(joined_class, [filt], keep_query_row_operands=True))
            except ChalkParseError as e:
                raise _BucketOnParseError(e.args[0], filt) from e
    else:
        parsed_filters = clean_filters(joined_class, filters)
    bucket_start = datetime.fromtimestamp(0, tz=timezone.utc)
    if f.window_materialization is True:
        bucket_duration = timedelta(seconds=window_duration)
    else:
        bucket_duration = f.window_materialization.get("bucket_duration", None)
        assert bucket_duration is None or isinstance(bucket_duration, timedelta)
        found = False
        for bd, values in f.window_materialization.get("bucket_durations", {}).items():
            assert isinstance(bd, timedelta)
            for value in ensure_tuple(values):
                assert isinstance(value, timedelta)
                if int(value.total_seconds()) == window_duration:
                    if found and bucket_duration is not None:
                        raise ChalkParseError(
                            (
                                "Multiple bucket durations found for the windowed feature "
                                f"{f.fqn}['{timedelta_to_duration(window_duration)}']: "
                                f"{timedelta_to_duration(bd)} and {timedelta_to_duration(bucket_duration)}"
                            )
                        )
                    bucket_duration = bd
                    found = True

        bucket_start = f.window_materialization.get("bucket_start", bucket_start)
        found = False
        for bs, values in f.window_materialization.get("bucket_starts", {}).items():
            assert isinstance(bs, datetime)
            for value in ensure_tuple(values):
                assert isinstance(value, timedelta)
                if int(value.total_seconds()) == window_duration:
                    if found:
                        raise ChalkParseError(
                            (
                                "Multiple bucket starts found for the windowed feature "
                                f"{f.fqn}['{timedelta_to_duration(window_duration)}']: "
                                f"{bs.isoformat()} and {bucket_start.isoformat()}"
                            )
                        )
                    bucket_start = bs
                    found = True

        if bucket_on_chain is not None and (resolution := bucket_on_chain.resolution) is not None:
            # `windowed(..., materialization=True)` already sized its buckets from `resolution`
            # (see `Windowed._default_bucket_duration`), so only a width the user wrote into the
            # materialization config can disagree with it.
            if f.window_materialization.get("bucket_durations") or (
                bucket_duration is not None and bucket_duration != resolution
            ):
                raise _BucketOnParseError(
                    f"The windowed feature '{f.window_stem}' sets its bucket width twice, in "
                    + "`.materialize_bucket_on(resolution=...)` and in the materialization's `bucket_duration`/`bucket_durations`. "
                    + "Specify it in only one place.",
                    bucket_on_chain.bucket_call,
                )
            bucket_duration = resolution

        if bucket_duration is None:
            raise ChalkParseError(
                f"No bucket duration was found for the window {timedelta_to_duration(window_duration)}"
            )

    if bucket_on_chain is not None:
        _check_required_window_bounds(bucket_on_chain)

    cache_aggregated_values = (
        f.window_materialization.get("cache_aggregated_values", False)
        if isinstance(f.window_materialization, dict)
        else False
    )
    cached_values_only = (
        f.window_materialization.get("cached_values_only", False)
        if isinstance(f.window_materialization, dict)
        else False
    )
    if cached_values_only and not cache_aggregated_values:
        raise ChalkParseError(
            f"The feature '{f.fqn}' sets `cached_values_only` without `cache_aggregated_values`. "
            + "Without a cached value there is nothing left for an online query to read."
        )

    if bucket_start.tzinfo is None:
        bucket_start = bucket_start.replace(tzinfo=timezone.utc)
    bucket_start = bucket_start.astimezone(tz=timezone.utc)

    visibility_feature = None
    if isinstance(f.window_materialization, dict) and "visibility_feature" in f.window_materialization:
        reference = f.window_materialization["visibility_feature"]
        try:
            visibility_feature = unwrap_feature(reference)
        except (TypeError, ValueError) as e:
            raise ChalkParseError(f"'{f.fqn}': cannot resolve visibility_feature '{reference}'") from e
        if (
            visibility_feature.path
            or visibility_feature.namespace != joined_class.namespace
            or not (visibility_feature.is_scalar or visibility_feature.is_feature_time)
            or not pa.types.is_timestamp(visibility_feature.converter.pyarrow_dtype)
        ):
            raise ChalkParseError(
                f"'{f.fqn}': visibility_feature must name a timestamp on '{joined_class.namespace}', got '{reference}'"
            )
        if not any(
            (flt.operation == "<=" and flt.rhs is Now and flt.lhs is visibility_feature)
            or (flt.operation == ">=" and flt.lhs is Now and flt.rhs is visibility_feature)
            for flt in parsed_filters
        ):
            raise ChalkParseError(
                f"'{f.fqn}': expected the visibility predicate '_.{visibility_feature.attribute_name} <= _.chalk_now'"
            )

    return WindowConfigResolved(
        visibility_feature=visibility_feature,
        namespace=joined_class.namespace,
        group_by=group_by_features,
        bucket_duration_seconds=int(bucket_duration.total_seconds()),
        bucket_start=bucket_start,
        aggregation=aggregation,
        aggregate_on=aggregated_features,
        aggregation_kwargs=aggregation_kwargs,
        pyarrow_dtype=f.converter.pyarrow_dtype,
        filters=parsed_filters,
        backfill_resolver=(
            _try_parse_resolver_fqn(
                "backfill_resolver",
                f.window_materialization.get("backfill_resolver", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        backfill_schedule=(
            f.window_materialization.get("backfill_schedule", None)
            if isinstance(f.window_materialization, dict)
            else None
        ),
        backfill_tags=(
            f.window_materialization.get("backfill_tags", None) if isinstance(f.window_materialization, dict) else None
        ),
        fold_step=fold_kwargs.get("function"),
        fold_initial_value=fold_kwargs.get("initial_value"),
        backfill_lookback_duration_seconds=(
            _try_parse_duration(
                "backfill_lookback_duration",
                f.window_materialization.get("backfill_lookback_duration", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        backfill_start_time=(
            _try_parse_datetime(
                "backfill_start_time",
                f.window_materialization.get("backfill_start_time", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        continuous_resolver=(
            _try_parse_resolver_fqn(
                "continuous_resolver",
                f.window_materialization.get("continuous_resolver", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        continuous_buffer_duration_seconds=(
            _try_parse_duration(
                "continuous_buffer_duration",
                f.window_materialization.get("continuous_buffer_duration", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        offline_continuous_buffer_duration_seconds=(
            _try_parse_duration(
                "offline_continuous_buffer_duration",
                f.window_materialization.get("offline_continuous_buffer_duration", None),
            )
            if isinstance(f.window_materialization, dict)
            else None
        ),
        cache_aggregated_values=cache_aggregated_values,
        cached_values_only=cached_values_only,
        allow_filter_migration=(
            f.window_materialization.get("allow_filter_migration", False)
            if isinstance(f.window_materialization, dict)
            else False
        ),
    )


def import_all_files(
    file_allowlist: Optional[List[str]] = None,
    project_root: Optional[Path] = None,
    only_sql_files: bool = False,
    check_ignores: bool = True,
    override: bool = False,
) -> List[FailedImport]:
    if project_root is None:
        project_root = get_directory_root()
    if project_root is None:
        return [
            FailedImport(
                filename="",
                module="",
                traceback="Could not find chalk.yaml in this directory or any parent directory",
            )
        ]

    python_files: list[Path] | None = None
    chalk_sql_files: list[str] | None = None

    if file_allowlist is not None:
        python_files = []
        chalk_sql_files = []
        for f in file_allowlist:
            if f.endswith(".py"):
                python_files.append(Path(f))
            elif f.endswith(".chalk.sql"):
                chalk_sql_files.append(f)

    if only_sql_files:
        return import_sql_file_resolvers(project_root, chalk_sql_files, override=override)

    failed_imports: List[FailedImport] = import_all_python_files_from_dir(
        project_root=project_root,
        file_allowlist=python_files,
        check_ignores=check_ignores,
    )
    has_import_errors = len(failed_imports) > 0
    failed_imports.extend(
        import_sql_file_resolvers(
            path=project_root,
            file_allowlist=chalk_sql_files,
            has_import_errors=has_import_errors,
            override=override,
        )
    )

    run_post_import_fixups()

    return failed_imports


def import_sql_file_resolvers(
    path: Optional[Path],
    file_allowlist: Optional[List[str]] = None,
    has_import_errors: bool = False,
    override: bool = False,
):
    if file_allowlist is not None:
        sql_resolver_results = get_sql_file_resolvers_from_paths(
            sources=[*BaseSQLSource.registry, *SQLSourceGroup.registry],
            paths=file_allowlist,
            has_import_errors=has_import_errors,
            filter_generated_by_directory=path,
        )
    else:
        sql_resolver_results = get_sql_file_resolvers(
            sql_file_resolve_location=path,
            sources=[*BaseSQLSource.registry, *SQLSourceGroup.registry],
            has_import_errors=has_import_errors,
        )
    failed_imports: List[FailedImport] = []
    for result in sql_resolver_results:
        if result.resolver:
            result.resolver.add_to_registry(override=override)
        if result.errors and not has_import_errors:
            for error in result.errors:
                failed_imports.append(
                    FailedImport(
                        traceback=f"""EXCEPTION in Chalk SQL file resolver '{error.path}':
    {error.display}
""",
                        filename=error.path,
                        module=error.path,
                    )
                )
    return failed_imports


def get_resolver(
    resolver_fqn_or_name: str,
    project_root: Optional[Path] = None,
    only_sql_files: bool = False,
) -> Resolver:
    """
    Returns a resolver by name or fqn, including sql file resolvers.

    Parameters
    ----------
    resolver_fqn_or_name
        A string fqn or name of a resolver. Can also be a filename of sql file resolver
    project_root
        An optional path to import sql file resolvers from.
        If not supplied, will select the root directory of the Chalk project.
    only_sql_files
        If you have already imported all your features, sources, and resolvers, this flag
        can be used to restrict file search to sql file resolvers.

    Returns
    -------
    Resolver
    """
    failed_imports = import_all_files_once(project_root=project_root, only_sql_files=only_sql_files)
    if failed_imports:
        raise ValueError(f"File imports failed: {failed_imports}")
    if resolver_fqn_or_name.endswith(".chalk.sql"):
        resolver_fqn_or_name = resolver_fqn_or_name[: -len(".chalk.sql")]
    maybe_resolver = RESOLVER_REGISTRY.get_resolver(resolver_fqn_or_name)
    if maybe_resolver is not None:
        return maybe_resolver
    raise ValueError(f"No resolver with fqn or name {resolver_fqn_or_name} found")


CHALK_IMPORT_FLAG: ContextVar[bool] = ContextVar("CHALK_IMPORT_FLAG", default=False)
""" A env var flag to be set to a truthy value during import to catch unsafe operations like ChalkClient().query()
Methods like that should check this env var flag and raise if run inappropriately """


class _UnderscoreValidationError(ValueError):
    """
    This exception class is thrown to indicate that a user-defined underscore expression is incorrect.
    It will not propagate outside of `supplement_diagnostics`.
    """


class _LocatedUnderscoreValidationError(_UnderscoreValidationError):
    """An `_UnderscoreValidationError` about a specific node, which its diagnostic underlines."""

    def __init__(self, message: str, at: Any):
        super().__init__(message)
        self.at = at

    ...


def _has_group_by_in_parent_chain(underscore: Underscore) -> bool:
    """
    Traverse parent chain to check if .group_by() exists before .agg().

    For valid grouped aggregation: _.x.group_by(_.y).agg(_.z.sum())
    - Looks for: UnderscoreCall -> UnderscoreAttr("group_by")

    Returns True if .group_by() found, False otherwise.
    """
    current: Optional[Any] = underscore

    while current is not None:
        # Check if current is a .group_by() call
        if isinstance(current, UnderscoreCall):
            parent = current._chalk__parent
            if isinstance(parent, UnderscoreAttr) and parent._chalk__attr == "group_by":
                return True

        # Move to parent
        if hasattr(current, "_chalk__parent"):
            current = current._chalk__parent
        else:
            break

    return False


class ChalkImporter:
    def __init__(self):
        super().__init__()
        self.errors: Dict[str, FailedImport] = {}
        self.ranges: Dict[str, RangeGQL] = {}
        self.short_tracebacks: Dict[str, str] = {}
        self.repo_files = None

    def add_repo_files(self, repo_files: List[Path]):
        self.repo_files = repo_files

    def add_error(
        self,
        ex_type: Type[BaseException],
        ex_value: BaseException,
        ex_traceback: TracebackType,
        filename: Path,
        module_path: str,
    ):
        tb = traceback.extract_tb(ex_traceback)
        frame = 0
        error_file = str(filename)
        line_number = None
        for i, tb_frame in enumerate(tb):
            tb_filepath = Path(tb_frame.filename).resolve()
            if self.repo_files and tb_filepath in self.repo_files:
                line_number = tb_frame.lineno
                error_file = tb_frame.filename
            if filename == Path(tb_frame.filename).resolve():
                frame = i
        if error_file in self.errors:
            return
        error_message = f"""{(ex_type and ex_type.__name__) or "Exception"} at '{error_file}{":" + str(line_number) if line_number is not None else ""}'"""
        full_traceback = f"""{error_message}:
{os.linesep.join(traceback.format_tb(ex_traceback)[frame:])}
{ex_type and ex_type.__name__}: {str(ex_value)}
"""
        self.errors[error_file] = FailedImport(
            traceback=full_traceback,
            filename=str(filename),
            module=module_path,
        )
        if line_number is not None:
            line = linecache.getline(str(filename), line_number)
            if line != "":
                # Traceback line numbers are 1-based; LSP ranges are 0-based.
                lsp_line = line_number - 1
                self.ranges[error_file] = RangeGQL(
                    start=PositionGQL(
                        line=lsp_line,
                        character=len(line) - len(line.lstrip()),
                    ),
                    end=PositionGQL(
                        line=lsp_line,
                        character=max(len(line) - 1, 0),
                    ),
                )
                self.short_tracebacks[error_file] = error_message

    def get_failed_imports(self) -> List[FailedImport]:
        return list(self.errors.values())

    def convert_to_diagnostic(self, failed_import: FailedImport) -> Union[PublishDiagnosticsParams, None]:
        if failed_import.filename == "" or failed_import.filename not in self.ranges:
            return None

        range_ = self.ranges[failed_import.filename]
        traceback_ = self.errors[failed_import.filename].traceback
        builder = DiagnosticBuilder(
            severity=DiagnosticSeverityGQL.Error,
            message=traceback_,
            uri=failed_import.filename,
            range=range_,
            label="failed import",
            code="0",
            code_href=None,
        )
        return PublishDiagnosticsParams(
            uri=failed_import.filename,
            diagnostics=[builder.diagnostic],
        )

    def supplement_diagnostics(
        self,
        failed_imports: List[FailedImport],
        diagnostics: List[PublishDiagnosticsParams],
        additional_diagnostics: Optional[List[PublishDiagnosticsParams]] = None,
    ) -> List[PublishDiagnosticsParams]:
        """
        Parameters
        ----------
        failed_imports
            Errors encountered when importing customer code. This method converts them into LSP errors.
        diagnostics
            This list is modified in-place with additional diagnostics.

        Returns
        -------
        List[PublishDiagnosticsParams]
            The same object as the input `diagnostics`.
        """
        diagnostic_uris = {diagnostic.uri for diagnostic in diagnostics}
        for failed_import in failed_imports:
            if failed_import.filename not in diagnostic_uris:
                diagnostic_or_none = self.convert_to_diagnostic(failed_import)
                if diagnostic_or_none is not None:
                    diagnostics.append(diagnostic_or_none)

        for feature_class in FeatureSetBase.registry.values():
            # Iterate through every class, to find every underscore definition.
            for f in feature_class.features:
                if f.is_windowed_pseudofeature is True:
                    # need one LSP just for the base
                    continue
                if f.underscore_expression is not None:
                    # Validate that the underscore expression is well-formed.
                    # If it is not well-formed, then an `_UnderscoreValidationError` will
                    # be thrown.
                    try:
                        if f.is_has_many:
                            raise _UnderscoreValidationError(
                                "underscore expressions cannot be used to compute non-scalar features like has_many "
                                + "features. To compute an aggregate value, include the filter in the same expression "
                                + "as the aggregate operation, e.g. "
                                + "`positive_count: int = _.transactions[_.amount > 0].count()`"
                            )
                        bucket_on_call = _find_method_call(f.underscore_expression, "materialize_bucket_on")
                        if bucket_on_call is not None and not _is_materialized(f, feature_class):
                            raise _LocatedUnderscoreValidationError(
                                "`.materialize_bucket_on(...)` names the bucket column of a materialized aggregation, but this "
                                + "feature is not materialized; add `materialization=...` or remove `.materialize_bucket_on(...)`",
                                bucket_on_call,
                            )
                        _supplemental_validate_underscore_expression(
                            state=_SupplementalState(),
                            class_namespace=feature_class,
                            underscore=f.underscore_expression,
                        )
                    except _UnderscoreValidationError as valid_exc:
                        import inspect

                        located_range = (
                            _underscore_source_range(valid_exc.at)
                            if isinstance(valid_exc, _LocatedUnderscoreValidationError)
                            else None
                        )
                        if located_range is not None:
                            range = located_range
                        elif f.underscore_expression._chalk_definition_location is not None:
                            definition_location = f.underscore_expression._chalk_definition_location
                            if (
                                isinstance(f.underscore_expression, UnderscoreFunction)
                                and len(f.underscore_expression._chalk__args) > 0
                            ):
                                definition_location = f.underscore_expression._chalk__args[0]._chalk_definition_location
                            # Underscore expressions attempt to obtain a best-effort location.
                            # Currently, the column is always 1, because we do not have a reliable
                            # way to get the column of a caller.
                            # Definition locations are 1-based source metadata; LSP lines are 0-based.
                            underscore_position = PositionGQL(
                                line=definition_location.line - 1,
                                character=definition_location.column,
                            )
                            range = RangeGQL(
                                start=underscore_position,
                                end=underscore_position,
                            )
                        else:
                            # This is a fallback used if there is no provided location.
                            range = RangeGQL(
                                start=PositionGQL(line=0, character=1),
                                end=PositionGQL(line=0, character=1),
                            )

                        diagnostics.append(
                            PublishDiagnosticsParams(
                                uri=inspect.getfile(feature_class),
                                diagnostics=[
                                    DiagnosticGQL(
                                        range=range,
                                        message=f"The underscore expression used to define feature '{f.namespace}.{f.name}' is invalid: "
                                        + str(valid_exc),
                                        severity=DiagnosticSeverityGQL.Error,
                                        code="701",
                                        codeDescription=None,
                                        relatedInformation=None,
                                    )
                                ],
                            )
                        )

        return diagnostics + (additional_diagnostics or [])


CHALK_IMPORTER = ChalkImporter()


def _get_py_files_fast(
    project_root: Path,
    venv_path: Optional[Path],
    ignore_config: Optional[IgnoreConfig],
) -> List[Path]:
    resolved_root = project_root.resolve()
    repo_files: List[Path] = []

    for dirpath_str, dirnames, filenames in os.walk(resolved_root):
        dirpath = Path(dirpath_str).resolve()

        if (venv_path is not None and venv_path.samefile(dirpath)) or (
            ignore_config and not ignore_config.has_negation and ignore_config.ignored(os.path.join(str(dirpath), "#"))
        ):
            dirnames.clear()
            continue

        for filename in filenames:
            if filename.endswith(".py"):
                filepath = dirpath / filename
                if not ignore_config or not ignore_config.ignored(filepath):
                    repo_files.append(filepath)

    repo_files.sort()
    return repo_files


def import_all_python_files_from_dir(
    project_root: Path,
    check_ignores: bool = True,
    file_allowlist: Optional[List[Path]] = None,
) -> List[FailedImport]:
    project_root = project_root.absolute()

    cwd = os.getcwd()
    os.chdir(project_root)
    # If we don't import both of these, we get in trouble.
    repo_root = Path(project_root)
    resolved_root = repo_root.resolve()
    _logger.debug(f"REPO_ROOT: {resolved_root}")
    sys.path.insert(0, str(resolved_root))
    sys.path.insert(0, str(repo_root.parent.resolve()))
    # Due to the path modifications above, we might have already imported
    # some files under a different module name, and Python doesn't detect
    # duplicate inputs of the same filename under different module names.
    # We can manually detect this by building a set of all absolute
    # filepaths we imported, and then comparing filepaths against this
    # set before attempting to import the module again.
    already_imported_files = {
        Path(v.__file__).resolve(): k
        for (k, v) in sys.modules.copy().items()
        if hasattr(v, "__file__") and isinstance(v.__file__, str)
    }
    token = CHALK_IMPORT_FLAG.set(True)
    try:
        if file_allowlist is not None:
            repo_files = sorted(
                path.resolve() if path.is_absolute() else (resolved_root / path).resolve() for path in file_allowlist
            )
        else:
            venv = os.environ.get("VIRTUAL_ENV")
            venv_path = None if venv is None else Path(venv)
            ignore_config = get_default_combined_ignore_config(resolved_root) if check_ignores else None
            repo_files = _get_py_files_fast(resolved_root, venv_path, ignore_config)

        CHALK_IMPORTER.add_repo_files(repo_files)
        set_project_ast_context(resolved_root, repo_files)
        for filename in repo_files:
            # we want resolved_root in case repo_root contains a symlink
            if filename in already_imported_files:
                _logger.debug(
                    f"Skipping import of '{filename}' since it is already imported as module {already_imported_files[filename]}"
                )
                continue
            module_path = py_path_to_module(filename, resolved_root)
            if module_path.startswith(".eggs") or module_path.startswith("venv") or filename.name == "setup.py":
                continue
            if str(filename) in CHALK_IMPORTER.errors:
                previous_errored_file = CHALK_IMPORTER.errors[str(filename)].filename
                _logger.warning(
                    f"Skipping import of '{filename} because it already resulted in an error while importing file '{previous_errored_file}'"
                )
                continue
            try:
                start = time.perf_counter()
                importlib.import_module(module_path)
                end = time.perf_counter()
                _import_logger.debug(f"Imported '{module_path}' in {end - start} seconds")
            except Exception as e:
                if not LSPErrorBuilder.promote_exception(e):
                    ex_type, ex_value, ex_traceback = sys.exc_info()
                    assert ex_type is not None
                    assert ex_value is not None
                    assert ex_traceback is not None
                    CHALK_IMPORTER.add_error(ex_type, ex_value, ex_traceback, filename, module_path)
                    _logger.debug(f"Failed while importing {module_path}", exc_info=True)
            else:
                _logger.debug(f"Imported '{filename}' as module {module_path}")
                already_imported_files[filename] = module_path
    finally:
        CHALK_IMPORT_FLAG.reset(token)
        # Let's remove our added entries in sys.path so we don't pollute it
        sys.path.pop(0)
        sys.path.pop(0)
        # And let's go back to our original directory
        os.chdir(cwd)
    return CHALK_IMPORTER.get_failed_imports()


class _SupplementalState:
    def __init__(self):
        super().__init__()
        self._namespace_features: Dict[str, Dict[str, Feature[Any, Any]]] = {}

    def get_local_features_by_name(
        self,
        class_namespace: type[FeaturesProtocol],
    ) -> Dict[str, Feature[Any, Any]]:
        """
        Returns the features in the provided namespace.
        This function is cached by the namespace's string.
        """

        if class_namespace.namespace in self._namespace_features:
            return self._namespace_features[class_namespace.namespace]

        local_features_by_name: Dict[str, Feature[Any, Any]] = {}
        self._namespace_features[class_namespace.namespace] = local_features_by_name
        for f in class_namespace.features:
            local_features_by_name[f.name] = f

        return local_features_by_name


@dataclass(frozen=True)
class _ScalarExpr:
    dtype: pa.DataType


@dataclass(frozen=True)
class _HasOneNamespaceExpr:
    namespace: str


@dataclass(frozen=True)
class _HasManyNamespaceExpr:
    namespace: str


def _supplemental_validate_feature_in_namespace(
    state: _SupplementalState,
    *,
    class_namespace: type[FeaturesProtocol],
    feature_name: str,
    underscore: Underscore,
) -> Union[_ScalarExpr, _HasOneNamespaceExpr, _HasManyNamespaceExpr, None]:
    """
    Resolves references to features.
    """

    # This is a feature reference, in the current namespace.
    class_features = state.get_local_features_by_name(class_namespace)
    if feature_name not in class_features:
        # Complain about this definition!
        raise _UnderscoreValidationError(
            f"'{repr(underscore)}' is invalid because the feature class '{class_namespace.namespace}' does not have a feature named '{underscore._chalk__attr}'"
        )

    feature_definition = class_features[feature_name]
    if feature_definition.is_pseudofeature:
        return None
    if (
        feature_definition.is_windowed
        or feature_definition.is_group_by_windowed
        or feature_definition.has_window_materialization
    ):
        return None
    if feature_definition.is_scalar:
        # raise _UnderscoreValidationError("ok, we're here:", underscore, feature_definition.root_fqn, feature_definition.features_cls, feature_definition.is_windowed_pseudofeature)
        return _ScalarExpr(dtype=feature_definition.converter.pyarrow_dtype)
    if feature_definition.is_has_one:
        foreign_feature_namespace = feature_definition.typ.as_features_cls()
        if foreign_feature_namespace is not None:
            return _HasOneNamespaceExpr(namespace=foreign_feature_namespace.namespace)
    if feature_definition.is_has_many:
        foreign_feature_namespace = feature_definition.typ.as_dataframe()
        if foreign_feature_namespace is not None:
            return _HasManyNamespaceExpr(namespace=foreign_feature_namespace.namespace)


def _is_materialized(f: Feature, feature_class: type[FeaturesProtocol]) -> bool:
    """Whether `f` is a materialized aggregation.

    `windowed(..., materialization=True)` resolves its materialization per window, so the base
    windowed feature carries none of its own; its window pseudofeatures do.
    """
    if f.window_materialization is not None:
        return True
    return any(
        p.is_windowed_pseudofeature and p.window_stem == f.window_stem and p.window_materialization is not None
        for p in feature_class.features
    )


def _supplemental_validate_bucket_on_chain(
    state: _SupplementalState,
    *,
    class_namespace: type[FeaturesProtocol],
    chain: _BucketOnChain,
    outer_class_namespace: type[FeaturesProtocol] | None,
) -> Union[_HasManyNamespaceExpr, None]:
    """Validate `<source>.where(...)*.materialize_bucket_on(...).where(...)*` once its shape has been parsed.

    The source is a has-many, either bare (`_.events`, enough for `.count()`) or with a selected
    column (`_.events[_.amount]`). Every filter, the bucket column, and every bound is resolved
    against the has-many's namespace, with `__` referring to `class_namespace`.
    """
    source_result = _supplemental_validate_underscore_expression(
        state=state,
        class_namespace=class_namespace,
        underscore=chain.source,
        outer_class_namespace=outer_class_namespace,
    )
    if source_result is None:
        return None  # windowed and pseudo-features are not validated further
    if not isinstance(source_result, _HasManyNamespaceExpr):
        raise _UnderscoreValidationError(
            f"Cannot call `.materialize_bucket_on(...)` on non-dataframe underscore expression `{chain.source}`"
        )
    if source_result.namespace in FeatureSetBase.registry:
        _supplemental_validate_bucket_on_chain_columns(
            state,
            child_namespace=FeatureSetBase.registry[source_result.namespace],
            chain=chain,
            class_namespace=class_namespace,
        )
    try:
        _check_required_window_bounds(chain)
    except _BucketOnParseError as e:
        raise _LocatedUnderscoreValidationError(e.args[0], e.at) from e
    return source_result


def _supplemental_validate_bucket_on_chain_columns(
    state: _SupplementalState,
    *,
    child_namespace: type[FeaturesProtocol],
    chain: _BucketOnChain,
    class_namespace: type[FeaturesProtocol],
) -> None:
    """Resolve every filter, the bucket column, and every bound of a chain against the aggregated namespace."""
    # In a window bound `__.chalk_now` is the query time, as `_.chalk_now` is.
    for expr in (*chain.row_filters, chain.bucket_column, *(_now_as_chalk_now(b) for b in chain.window_bounds)):
        try:
            result = _supplemental_validate_underscore_expression(
                state=state,
                class_namespace=child_namespace,
                underscore=expr,
                outer_class_namespace=class_namespace,
            )
        except _LocatedUnderscoreValidationError:
            raise
        except _UnderscoreValidationError as e:
            # Point at the filter, bound, or bucket column that failed, not the whole expression.
            raise _LocatedUnderscoreValidationError(e.args[0], expr) from e
        if isinstance(result, _HasOneNamespaceExpr):
            raise _LocatedUnderscoreValidationError(
                f"the input '{expr!r}' is a feature namespace '{result.namespace}' which cannot be used as a scalar value",
                expr,
            )
        # A `FeatureTime` column resolves to no type here; it is always a timestamp.
        if expr is chain.bucket_column and isinstance(result, _ScalarExpr) and not pa.types.is_timestamp(result.dtype):
            raise _LocatedUnderscoreValidationError(_bucket_column_type_error(chain.bucket_column, result.dtype), expr)


def _supplemental_validate_underscore_expression(
    state: _SupplementalState,
    *,
    class_namespace: type[FeaturesProtocol],
    underscore: Underscore,
    outer_class_namespace: type[FeaturesProtocol] | None = None,
) -> Union[_ScalarExpr, _HasOneNamespaceExpr, _HasManyNamespaceExpr, None]:
    """
    Validates that the provided `underscore` definition is legal when evaluated in `class_namespace`.
    Currently, does not perform type-checking; just checks that all names are in scope.

    If the underscore expression is invalid, raises a `_UnderscoreValidationError` with a message.
    The caller is responsible for converting this exception into a diagnostic message.
    """
    if isinstance(underscore, UnderscoreAttr) and isinstance(underscore._chalk__parent, UnderscoreRoot):
        if underscore._chalk__attr in ("chalk_window", "chalk_now"):
            # This is a special case, which can be skipped in validation.
            return _ScalarExpr(dtype=pa.timestamp("us", tz="UTC"))

        return _supplemental_validate_feature_in_namespace(
            state=state,
            class_namespace=class_namespace,
            feature_name=underscore._chalk__attr,
            underscore=underscore,
        )

    if isinstance(underscore, UnderscoreAttr) and isinstance(underscore._chalk__parent, DoubleUnderscore):
        if outer_class_namespace is None:
            raise _UnderscoreValidationError(
                f"'__' can only be used inside a filter expression ('[...]' or '.where()'), but '{underscore!r}' was used outside of a filter"
            )
        feature_name = underscore._chalk__attr
        outer_features = state.get_local_features_by_name(outer_class_namespace)
        if feature_name not in outer_features:
            raise _UnderscoreValidationError(
                f"'{underscore!r}' is invalid because the outer feature class '{outer_class_namespace.namespace}' does not have a feature named '{feature_name}'"
            )
        outer_feature = outer_features[feature_name]
        if outer_feature.is_has_many:
            raise _UnderscoreValidationError(
                f"'{underscore!r}' refers to a has-many feature '{feature_name}' on the outer namespace '{outer_class_namespace.namespace}', which is not supported"
            )
        if outer_feature.is_scalar:
            return _ScalarExpr(dtype=outer_feature.converter.pyarrow_dtype)
        return None

    if isinstance(underscore, UnderscoreAttr):
        parent_result = _supplemental_validate_underscore_expression(
            state=state,
            class_namespace=class_namespace,
            underscore=underscore._chalk__parent,
            outer_class_namespace=outer_class_namespace,
        )

        if isinstance(parent_result, _ScalarExpr):
            if not pa.types.is_struct(parent_result.dtype):
                raise _UnderscoreValidationError(
                    f"the input '{underscore!r}' is a scalar value, so a feature called '{underscore._chalk__attr}' cannot be extracted from it"
                )
            assert isinstance(
                parent_result.dtype, pa.StructType
            ), f"Expected StructType after is_struct check, got {type(parent_result.dtype)}"
            st = parent_result.dtype
            field = next((field for field in st if field.name == underscore._chalk__attr), None)
            if field is not None:
                return _ScalarExpr(dtype=field.type)
            raise _UnderscoreValidationError(
                f"could not find the struct field '{underscore._chalk__attr}' among the available fields [{', '.join(f.name for f in st)}]"
            )

        if isinstance(parent_result, _HasOneNamespaceExpr):
            if parent_result.namespace not in FeatureSetBase.registry:
                return None

            parent_class_namespace = FeatureSetBase.registry[parent_result.namespace]
            return _supplemental_validate_feature_in_namespace(
                state=state,
                class_namespace=parent_class_namespace,
                feature_name=underscore._chalk__attr,
                underscore=underscore,
            )

        if isinstance(parent_result, _HasManyNamespaceExpr):
            raise _UnderscoreValidationError(
                f"the input '{underscore._chalk__parent!r}' is a has-many, so a feature called '{underscore._chalk__attr}' cannot be extracted from it; consider using indexing notation instead, e.g. '{underscore._chalk__parent}[_.{underscore._chalk__attr}]'"
            )

        return None

    if isinstance(underscore, UnderscoreFunction):
        if (underscore._chalk__function_name in ("max_by", "min_by") and len(underscore._chalk__args) == 2) or (
            underscore._chalk__function_name in ("max_by_n", "min_by_n") and len(underscore._chalk__args) == 3
        ):
            parent_result = _supplemental_validate_underscore_expression(
                state=state,
                class_namespace=class_namespace,
                underscore=underscore._chalk__args[0],
                outer_class_namespace=outer_class_namespace,
            )

            if parent_result is None:
                return None  # TODO: handle windowed expressions

            if not isinstance(parent_result, _HasManyNamespaceExpr):
                raise _UnderscoreValidationError(
                    f"the expression {underscore._chalk__args[0]} does not refer to a dataframe column on a has-many"
                )

            if parent_result.namespace not in FeatureSetBase.registry:
                return None

            parent_class_namespace = FeatureSetBase.registry[parent_result.namespace]

            for arg in underscore._chalk__args[1:]:
                _supplemental_validate_underscore_expression(
                    state=state,
                    class_namespace=parent_class_namespace,
                    underscore=arg,
                    outer_class_namespace=outer_class_namespace,
                )

            return None
        else:
            for arg in underscore._chalk__args:
                expr = _supplemental_validate_underscore_expression(
                    state=state,
                    class_namespace=class_namespace,
                    underscore=arg,
                    outer_class_namespace=outer_class_namespace,
                )
                if isinstance(expr, _HasOneNamespaceExpr):
                    raise _UnderscoreValidationError(
                        f"the input '{arg!r}' is a feature namespace '{expr.namespace}' which cannot be used as a scalar value"
                    )

        return None

    # TODO: Dominic - impl for UnderscoreCall args (we need some special casing for aggregate functions that take in UnderscoreItems)
    if isinstance(underscore, UnderscoreCall):
        if not isinstance(underscore._chalk__parent, UnderscoreAttr):
            # we only support calls on attrs, ie _.a.some_attr(*args, **kwargs)
            raise _UnderscoreValidationError(f"Cannot call non-attribute {underscore._chalk__parent}.")
        caller = underscore._chalk__parent._chalk__parent
        op_name = underscore._chalk__parent._chalk__attr

        if op_name in ("where", "materialize_bucket_on"):
            # `.materialize_bucket_on(...)` is a purely syntactic form, not a `chalk.functions` call. A chain
            # around it is validated as one unit, by the same parser `parse_windowed_materialization`
            # uses, so the two agree on which spellings are legal -- including a bare has-many
            # source like `_.events.where(...).materialize_bucket_on(_.ts).count()`, which a lone `.where`
            # does not accept.
            try:
                bucket_on_chain = _peel_bucket_on_chain(underscore, underscore)
            except _BucketOnParseError as e:
                raise _LocatedUnderscoreValidationError(e.args[0], e.at) from e
            except ChalkParseError as e:
                raise _UnderscoreValidationError(e.args[0]) from e
            if bucket_on_chain is not None:
                return _supplemental_validate_bucket_on_chain(
                    state,
                    class_namespace=class_namespace,
                    chain=bucket_on_chain,
                    outer_class_namespace=outer_class_namespace,
                )

        if (op := getattr(F, op_name, None)) is not None:
            if getattr(op, "_chalk__method_chaining_predicate", lambda _: True)(underscore):
                return _supplemental_validate_underscore_expression(
                    state,
                    class_namespace=class_namespace,
                    underscore=op(caller, *underscore._chalk__args, **underscore._chalk__kwargs),
                    outer_class_namespace=outer_class_namespace,
                )

        maybe_parent_result = _supplemental_validate_underscore_expression(
            state=state,
            class_namespace=class_namespace,
            underscore=caller,
            outer_class_namespace=outer_class_namespace,
        )
        if op_name == "where":
            if maybe_parent_result is None:
                return None
            if not isinstance(maybe_parent_result, _HasManyNamespaceExpr) or not isinstance(caller, UnderscoreItem):
                raise _UnderscoreValidationError(
                    f"Cannot call filter function `.where(...)` on non-dataframe underscore expression `{caller}` inside of underscore expression `{underscore}`"
                )
            if len(underscore._chalk__args) == 0:
                raise _UnderscoreValidationError(
                    f"Cannot call filter function `.where(...)` with no filter arguments in expression `{underscore}`"
                )
            if len(underscore._chalk__kwargs) != 0:
                raise _UnderscoreValidationError(
                    f"Cannot call filter function `.where(...)` with keyword arguments in expression `{underscore}`"
                )
            for arg in underscore._chalk__args:
                expr = _supplemental_validate_underscore_expression(
                    state=state,
                    class_namespace=FeatureSetBase.registry[maybe_parent_result.namespace],
                    underscore=arg,
                    outer_class_namespace=class_namespace,
                )
                if isinstance(expr, _HasOneNamespaceExpr):
                    raise _UnderscoreValidationError(
                        f"the input '{arg!r}' is a feature namespace '{expr.namespace}' which cannot be used as a scalar value"
                    )
            return None

        # Validate .agg() usage (addressing TODO at line 1522)
        if op_name == "agg":
            if not _has_group_by_in_parent_chain(caller):
                raise _UnderscoreValidationError(
                    "'.agg()' can only be used after '.group_by()'. "
                    + "For grouped DataFrame aggregations, use a grouped expression like "
                    + "'_.txns.group_by(_.category).agg(_.amount.sum().alias(\"total_amount\"))'. "
                    + "For scalar has-many reducers, call the aggregate method directly on the filtered DataFrame."
                )

        return None

        # TODO: check that op_name is a supported agg or .agg/.group_by/etc
        # if op_name in supported_aggs:
        #     # TODO: typechecking for agg fns
        #     return None
        #
        # raise _UnderscoreValidationError(f"unrecognized function '{op_name}' in expression '{underscore}'")

    if isinstance(underscore, UnderscoreItem):
        parent_result = _supplemental_validate_underscore_expression(
            state=state,
            class_namespace=class_namespace,
            underscore=underscore._chalk__parent,
            outer_class_namespace=outer_class_namespace,
        )

        if parent_result is None:
            return None  # TODO - handle windowed expressions

        if not isinstance(parent_result, _HasManyNamespaceExpr):
            raise _UnderscoreValidationError(
                f"the expression {underscore._chalk__parent} does not refer to a has-many feature"
            )

        if parent_result.namespace not in FeatureSetBase.registry:
            return None

        parent_class_namespace = FeatureSetBase.registry[parent_result.namespace]
        for key_arg in underscore._chalk__key:
            if isinstance(key_arg, UnderscoreAttr) and isinstance(key_arg._chalk__parent, DoubleUnderscore):
                raise _UnderscoreValidationError(
                    f"'{key_arg!r}' is not a valid column on the has-many '{parent_result.namespace}'; '__' can only appear in filter conditions inside '[...]' (e.g. '_.col == __.outer_col'), not as a bare column selector"
                )
            _supplemental_validate_underscore_expression(
                state=state,
                class_namespace=parent_class_namespace,
                underscore=key_arg,
                outer_class_namespace=class_namespace,
            )

        return parent_result

    # TODO: Dominic - this should be a fallback case once we've exhaustively covered all Underscore subclasses
    # if isinstance(underscore, Underscore):
    #     raise _UnderscoreValidationError(f" unknown type: {type(underscore)} for {underscore}"


def _get_printable_name(typ: Any) -> str:
    try:
        return typ.__name__  # Union types don't have __name__, but have good string representations
    except:
        return str(typ)
