"""Raw mode for PyTorch models: tabular and time series (backend#5679).

The PyTorch half of :mod:`tracebloc.raw_mode` (RFC-0243 D9). A PyTorch model
that brings its own data preparation carries it as CODE in its model file, so
nothing fitted can be read off it as scikit-learn's ``feature_names_in_`` is.
The strongest check that runs before Start is to call that code: the module the
upload validation built, with the uploaded weights loaded (buffers included),
on a few SYNTHETIC rows built from the dataset's schema (its columns, in schema
order, a dummy value per stored type, strings for text columns, one row of
missing values), exactly as the engine will call it:

* PyTorch tabular (tracebloc/tracebloc-engine#1758): ``preprocess(frame)`` on
  the frame of every non-label column must give one input row per raw row,
  numbers; ``forward`` on that must give a score column per dataset class
  (classification; a single logit for two classes) or one value per row
  (regression);
* time-series classification (#1756): ``model(sequences)``, a list of one frame
  per ``sequence_id`` (every non-label column, ``sequence_id`` and
  ``timestamp`` included), must give ``(len(sequences), n_classes)`` scores;
* time-series forecasting (#1756): ``model(history, forecast_horizon=H)``, a
  frame of ``sequence_length`` rows (the target's past, ``label``, included),
  must give ``H`` values.

A ``classes_`` the model declares must be EXACTLY the dataset's classes, each
once (a score column per platform class). Refused by name: no ``preprocess``;
a column the dataset lacks, read by name; the wrong row count, width or
number of values; an output that is not numbers.

What a synthetic row cannot prove is not claimed: when the model's code raises
anything else on the dummy values (a category lookup that has never seen
them, say), the call is reported "not exercised" with the error, and the
platform's own run is the judge. The label never reaches a classifier's input
here: it is not in the frame built.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import TYPE_CHECKING, Any, NoReturn

import numpy as np
from numpy.typing import NDArray

from ..exceptions import RawModeCheckError
from ..utils.constants import (
    TABULAR_CLASSIFICATION,
    TIME_SERIES_CLASSIFICATION,
    TIME_SERIES_FORECASTING,
    TS_DEFAULT_FORECAST_HORIZON,
    TS_DEFAULT_SEQUENCE_LENGTH,
)

from ..utils.errors import format_exception
from .classes import check_exact_classes, link_dataset_classes
from .declaration import CONTRACT_HEADER
from .fitted_model import LinkUser
from .frame_recording import record_escaped
from .frame_recording import recording_frame_type as _recording_frame_type
from .schema import LABEL_COLUMN, dataset_schema
from .seed_prefixes import seed_excluded_prefixes

# pandas ships no type stubs, and pandas-stubs is no dependency.
if TYPE_CHECKING:
    import pandas as pd  # pyright: ignore[reportMissingTypeStubs]

#: The user's ``torch.nn.Module``, with the methods its model file adds
#: (``preprocess``, ``classes_``): typed only by that file.
UserModule = Any

#: The dataset's stored type per column, in schema order.
Schema = Mapping[str, Any]

#: The fixed physical columns of the time-series tables (engine loaders).
SEQUENCE_ID_COLUMN = "sequence_id"
TIMESTAMP_COLUMN = "timestamp"

#: Synthetic rows for a tabular check; the last one is all missing values.
TABULAR_ROWS = 4

#: The two synthetic sequences of a time-series classification check.
SEQUENCE_LENGTHS = (3, 5)

_KINDS = (
    ("integer", ("INT", "INTEGER", "BIGINT", "SMALLINT", "TINYINT", "MEDIUMINT", "SERIAL")),
    ("float", ("FLOAT", "DOUBLE", "DECIMAL", "NUMERIC", "REAL", "NUMBER")),
    ("bool", ("BOOL", "BOOLEAN", "BIT")),
    ("time", ("TIMESTAMP", "DATETIME", "DATE", "TIMESTAMPTZ")),
    ("text", ("VARCHAR", "CHAR", "TEXT", "STRING", "ENUM", "NVARCHAR", "LONGTEXT",
              "MEDIUMTEXT", "TINYTEXT", "UUID")),
)


class _UntypedError(Exception):
    """The schema names no type a dummy value can be built for."""


def _kind(sql_type: object) -> str | None:
    """``integer`` / ``float`` / ``bool`` / ``time`` / ``text``, or ``None``."""
    if not isinstance(sql_type, str) or not sql_type.strip():
        return None
    base = re.split(r"[\s(]", sql_type.strip().upper(), maxsplit=1)[0]
    for kind, names in _KINDS:
        if base in names:
            return kind
    return None


def _column(kind: str | None, rows: int, missing: Collection[int], start: int = 0) -> Any:
    """Dummy values of ``kind`` for ``rows`` rows; the rows in ``missing`` hold
    a missing value, as a stored NULL reads (NaN, NaT, None)."""
    import pandas as pd  # pyright: ignore[reportMissingTypeStubs]

    present = [i for i in range(rows) if i not in missing]
    if kind == "time":
        values = [pd.Timestamp("2026-01-01") + pd.Timedelta(hours=start + i) for i in range(rows)]
        return pd.to_datetime([None if i in missing else values[i] for i in range(rows)])  # pyright: ignore[reportUnknownMemberType]
    if kind == "text":
        return [None if i in missing else f"value_{start + i}" for i in range(rows)]
    if kind == "bool":
        return [None if i in missing else (start + i) % 2 == 0 for i in range(rows)]
    numbers = {i: (start + i + 1) if kind == "integer" else start + i + 0.5 for i in present}
    if missing:
        return np.array([numbers.get(i, np.nan) for i in range(rows)], dtype=float)
    return np.array([numbers[i] for i in range(rows)])


def _frame(frame_type: type[pd.DataFrame], schema: Schema, columns: Sequence[str], rows: int,
           missing_rows: Collection[int], fixed: Mapping[str, Any] | None = None, start: int = 0,
           nullable: Collection[str] | None = None) -> pd.DataFrame:
    """A synthetic frame of ``columns`` (schema order) from their stored types;
    the ``missing_rows`` hold missing values in the ``nullable`` columns (all of
    them by default)."""
    fixed = fixed or {}
    untyped = [c for c in columns if c not in fixed and _kind(schema[c]) is None]
    if untyped:
        raise _UntypedError(untyped)
    data: dict[str, Any] = {}
    for column in columns:
        if column in fixed:
            data[column] = fixed[column]
        else:
            gaps = missing_rows if nullable is None or column in nullable else set[int]()
            data[column] = _column(_kind(schema[column]), rows, gaps, start)
    # pandas' SequenceNotStr disagrees with typeshed's list.index on a list of names.
    return frame_type(data, columns=list(columns))  # pyright: ignore[reportArgumentType]


def _refuse_missing(
    what: str, missing: Sequence[str], columns: Sequence[str], error: BaseException | None = None
) -> NoReturn:
    raise RawModeCheckError(
        f"The model's {what} reads column(s) this dataset does not have: "
        f"{list(missing)}. A model that brings its own data preparation receives "
        f"the dataset's columns by name: {list(columns)}."
    ) from error


def _call(
    what: str, function: Callable[[], Any], missing: list[str], columns: Sequence[str]
) -> tuple[Any, str | None]:
    """``(result, None)``, or ``(None, why)`` when the model's code raised on the
    synthetic rows. A lookup of a column the dataset lacks is a refusal, also
    when the model's code swallowed the ``KeyError`` (``frame.get``, a
    ``try``): ``missing`` holds every such name asked for during the call, and
    ``frame.<name>`` counts when its error escapes the call."""
    before = len(missing)
    try:
        result = function()
    except Exception as error:  # noqa: BLE001 - the user's model code, on dummy values
        record_escaped(error, missing)
        if len(missing) > before:
            _refuse_missing(what, missing[before:], columns, error)
        return None, f"{what} raised {format_exception(error)}"
    if len(missing) > before:
        _refuse_missing(what, missing[before:], columns)
    return result, None


def _numbers(values: Any, what: str) -> NDArray[np.float64]:
    """The model's output as a float64 array (tensor, ndarray or lists)."""
    if hasattr(values, "detach"):
        values = values.detach().cpu().float().numpy()
    try:
        return np.asarray(values, dtype=np.float64)
    except (TypeError, ValueError) as error:
        raise RawModeCheckError(
            f"The model's {what} returned {type(values).__name__}, which is not "
            "numbers; a model that brings its own data preparation returns numbers."
        ) from error


def fitted_module(
    module: UserModule, weights_path: str | None, model_file_path: str | None = None
) -> UserModule:
    """A copy of the uploaded module with its uploaded weights loaded as
    ``Model.check_weights`` loads them, declared head prefixes included; the
    module as built when there are none (the platform then scores it as built)."""
    if module is None or not callable(module):
        raise RawModeCheckError(
            "The uploaded PyTorch model could not be built from its model file, "
            "so a model that brings its own data preparation cannot be checked."
        )
    try:
        model: UserModule = copy.deepcopy(module)
    except Exception:  # noqa: BLE001 - the user's module's own copy code: checked in place instead
        model = module
    if weights_path:
        from ..utils.weight_loaders import load_seed_state_dict, load_torch_state_dict
        from ..utils.safetensors_io import FORMAT_SAFETENSORS, detect_format, load_torch_safetensors

        try:
            with open(weights_path, "rb") as file:
                safetensors = detect_format(file.read(9)) == FORMAT_SAFETENSORS
            state: Mapping[str, Any]
            if safetensors:
                state = load_torch_safetensors(weights_path)  # bf16 kept
            else:
                state = load_torch_state_dict(
                    weights_path, reference_keys=model.state_dict().keys()
                )
            load_seed_state_dict(model, state, seed_excluded_prefixes(model_file_path))
        except Exception as error:
            raise RawModeCheckError(
                f"Could not load the model's weights: {format_exception(error)}"
            ) from error
    if hasattr(model, "eval"):
        model.eval()
    return model


def _check_tabular_output(
    outputs: object, *, classification: bool, n_classes: int, has_classes: bool
) -> tuple[int, ...]:
    """Refuse a forward output the engine cannot score; return its shape."""
    import torch

    if not isinstance(outputs, torch.Tensor):
        raise RawModeCheckError(
            f"The model's forward returned {type(outputs).__name__}; it must return "
            "a tensor, as for any PyTorch tabular model."
        )
    out = outputs.float()
    if out.dim() == 3:  # the engine reads the last step
        out = out[:, -1, :]
    if classification:
        out = out.unsqueeze(-1) if out.dim() == 1 else out
        single_logit = n_classes == 2 and not has_classes and out.shape[-1] == 1
        if out.dim() != 2 or out.shape[0] != TABULAR_ROWS or (
            out.shape[1] != n_classes and not single_logit
        ):
            raise RawModeCheckError(
                f"The model's forward returned shape {tuple(outputs.shape)} for "
                f"{TABULAR_ROWS} row(s); it must return a score per row for each "
                f"of this dataset's {n_classes} class(es), shape "
                f"({TABULAR_ROWS}, {n_classes})."
            )
    else:
        out = out.squeeze(-1) if out.dim() > 1 and out.shape[-1] == 1 else out
        if out.dim() != 1 or out.shape[0] != TABULAR_ROWS:
            raise RawModeCheckError(
                f"The model's forward returned shape {tuple(outputs.shape)} for "
                f"{TABULAR_ROWS} row(s); a regressor returns one value per row, "
                f"shape ({TABULAR_ROWS},) or ({TABULAR_ROWS}, 1)."
            )
    return tuple(outputs.shape)


def check_torch_tabular(
    model: UserModule, *, schema: Schema, category: str, dataset_classes: Sequence[object]
) -> str:
    """PyTorch tabular: ``preprocess`` then ``forward`` on synthetic rows.
    Returns the input contract; raises :class:`RawModeCheckError`."""
    import torch

    columns = [c for c in schema if c != LABEL_COLUMN]
    classification = category == TABULAR_CLASSIFICATION
    preprocess = getattr(model, "preprocess", None)
    if not callable(preprocess):
        raise RawModeCheckError(
            f"{type(model).__name__} brings its own data preparation but declares "
            "no preprocess method: a PyTorch tabular model scored on raw columns "
            "must define preprocess(self, frame) in its model file, taking the raw "
            "pandas DataFrame and returning the tensor its forward takes."
        )
    classes = getattr(model, "classes_", None) if classification else None
    if classes is not None:
        check_exact_classes(classes, dataset_classes)
    missing: list[str] = []
    checked, note = None, None
    try:
        frame = _frame(_recording_frame_type(missing), schema, columns,
                       TABULAR_ROWS, {TABULAR_ROWS - 1})
    except _UntypedError as untyped:
        frame, note = None, f"the schema gives no type for column(s) {untyped.args[0]}"
    if frame is not None:
        with torch.no_grad():
            inputs, note = _call("preprocess", lambda: preprocess(frame), missing, columns)
            if note is None:
                if not isinstance(inputs, torch.Tensor):
                    inputs = torch.as_tensor(_numbers(inputs, "preprocess"))
                if inputs.dim() == 0 or inputs.shape[0] != TABULAR_ROWS:
                    raise RawModeCheckError(
                        f"{type(model).__name__}.preprocess returned shape "
                        f"{tuple(inputs.shape)} for {TABULAR_ROWS} raw row(s); it "
                        "must return one input row per raw row."
                    )
                if inputs.is_floating_point():
                    inputs = inputs.float()
                outputs, note = _call("forward", lambda: model(inputs), missing, columns)
                if note is None:
                    shape = _check_tabular_output(
                        outputs,
                        classification=classification,
                        n_classes=len(dataset_classes),
                        has_classes=classes is not None,
                    )
                    checked = (
                        f"preprocess gave {tuple(inputs.shape)}, forward gave {shape}"
                    )
    if classification:
        output = (
            f"scores over the dataset's {len(dataset_classes)} classes, columns in "
            + ("the model's classes_ order" if classes is not None else "the class order above")
        )
    else:
        output = "one value per row, the target in its original units"
    return _contract(
        [
            f"  input : preprocess(frame), frame a pandas DataFrame of the dataset's "
            f"{len(columns)} non-label column(s), by name, in this order: {columns}",
            "          raw dtypes, categoricals as strings, missing values as NaN, "
            "in batch_size-row slices; the label is never in it",
            "          preprocess returns one input row per raw row; forward runs on it",
            f"  output: {output}",
        ],
        checked,
        note,
        TABULAR_ROWS,
    )


def check_series_classification(
    model: UserModule, *, schema: Schema, dataset_classes: Sequence[object]
) -> str:
    """Time-series classification: ``model(sequences)`` on two synthetic
    sequences. Returns the input contract; raises :class:`RawModeCheckError`."""
    import torch

    columns = [c for c in schema if c != LABEL_COLUMN]
    classes = getattr(model, "classes_", None)
    if classes is not None:  # refused before the model is called, as the engine does
        check_exact_classes(classes, dataset_classes)
    n_classes = len(dataset_classes)
    missing: list[str] = []
    checked, note = None, None
    absent = [c for c in (SEQUENCE_ID_COLUMN, TIMESTAMP_COLUMN) if c not in columns]
    sequences: list[pd.DataFrame] | None = None
    if absent:
        note = f"the dataset's schema names no {absent} column"
    else:
        frame_type = _recording_frame_type(missing)
        try:
            sequences, start = [], 0
            for number, rows in enumerate(SEQUENCE_LENGTHS):
                sequence_id = _column(_kind(schema[SEQUENCE_ID_COLUMN]) or "text", 1, set(), number)[0]
                sequences.append(
                    _frame(frame_type, schema, columns, rows, {1} if number else set(),
                           fixed={SEQUENCE_ID_COLUMN: [sequence_id] * rows}, start=start,
                           nullable=set(columns) - {TIMESTAMP_COLUMN})
                )
                start += rows
        except _UntypedError as untyped:
            sequences, note = None, f"the schema gives no type for column(s) {untyped.args[0]}"
    if sequences is not None:
        with torch.no_grad():
            scores, note = _call("forward", lambda: model(sequences), missing, columns)
        if note is None:
            scores = _numbers(scores, "forward")
            if scores.ndim != 2 or scores.shape != (len(sequences), n_classes):
                raise RawModeCheckError(
                    f"The model returned shape {tuple(scores.shape)} for "
                    f"{len(sequences)} sequence(s); a model that brings its own "
                    f"preparation returns class scores, shape (sequences, {n_classes}): "
                    "a score column per dataset class (class labels alone cannot be "
                    "scored)."
                )
            checked = f"model(sequences) gave {tuple(scores.shape)}"
    order = "the model's classes_ order" if classes is not None else "the class order above"
    return _contract(
        [
            "  input : model(sequences), a list of pandas DataFrames, one per "
            f"sequence_id, up to batch_size per call, each with the dataset's "
            f"{len(columns)} non-label column(s) in this order: {columns}",
            "          the whole sequence as stored (no padding, no truncation), raw "
            "dtypes, missing values as NaN; the label is never in it",
            f"  output: class scores (logits), shape (sequences, {n_classes}), "
            f"columns in {order}",
        ],
        checked,
        note,
        f"{len(SEQUENCE_LENGTHS)} sequences of {' and '.join(map(str, SEQUENCE_LENGTHS))}",
    )


def check_series_forecasting(
    model: UserModule, *, schema: Schema, sequence_length: int | None, forecast_horizon: int | None
) -> str:
    """Time-series forecasting: ``model(history, forecast_horizon=H)`` on a
    synthetic history. Returns the input contract; raises
    :class:`RawModeCheckError`."""
    import torch

    columns = list(schema)  # the target's past (``label``) is history
    length = int(sequence_length or TS_DEFAULT_SEQUENCE_LENGTH)
    horizon = int(forecast_horizon or TS_DEFAULT_FORECAST_HORIZON)
    features = [c for c in columns if c not in (LABEL_COLUMN, TIMESTAMP_COLUMN)]
    missing: list[str] = []
    checked, note = None, None
    try:
        fixed: dict[str, Any] = {}
        if LABEL_COLUMN in schema:  # a finite past target, as an origin needs
            fixed[LABEL_COLUMN] = [float(i) for i in range(length)]
        # One missing covariate value in the last row, kept as NaN.
        history = _frame(_recording_frame_type(missing), schema, columns, length,
                         {length - 1}, fixed=fixed, nullable=set(features[:1]))
    except _UntypedError as untyped:
        history, note = None, f"the schema gives no type for column(s) {untyped.args[0]}"
    if history is not None:
        with torch.no_grad():
            values, note = _call(
                "forward",
                lambda: model(history, forecast_horizon=horizon),
                missing,
                columns,
            )
        if note is None:
            values = _numbers(values, "forward")
            if values.size != horizon:
                raise RawModeCheckError(
                    f"The model returned {values.size} value(s) for a forecast "
                    f"horizon of {horizon}; a model that brings its own preparation "
                    "returns the horizon's values, shape (forecast_horizon,)."
                )
            checked = f"model(history, forecast_horizon={horizon}) gave {values.shape}"
    return _contract(
        [
            f"  input : model(history, forecast_horizon={horizon}), one forecast "
            f"origin per call in time order; history a pandas DataFrame of the "
            f"{length} row(s) before the origin, every column in this order: {columns}",
            "          the target's past (label) and timestamp included, raw values "
            "in original units, missing values as NaN; the scored horizon is never in it",
            f"  output: the {horizon} forecast value(s) in the target's original units, "
            f"shape ({horizon},)",
        ],
        checked,
        note,
        f"a {length}-row history",
    )


def _contract(lines: list[str], checked: str | None, note: str | None, rows: object) -> str:
    """The printed contract, with what the synthetic call showed."""
    if checked:
        lines.append(f"  checked: on {rows} synthetic row(s) from the schema, {checked}")
    else:
        lines.append(
            f"  checked: not exercised before Start ({note}); the platform's run is "
            "the judge of that call"
        )
    return "\n".join([CONTRACT_HEADER, *lines])


def torch_input_contract(user: LinkUser, dataset_id: str, content: Mapping[str, Any]) -> str:
    """``raw_mode_input_contract``'s PyTorch step (tabular and time series)."""
    category = user._User__category
    weights_path = user._User__weights_file_path if user._User__weights else None
    model = fitted_module(user._User__model, weights_path, user._User__model_file_path)
    schema = dataset_schema(user._User__client, dataset_id)
    if category == TIME_SERIES_FORECASTING:
        return check_series_forecasting(
            model,
            schema=schema,
            sequence_length=user._User__sequence_length,
            forecast_horizon=user._User__forecast_horizon,
        )
    if category == TIME_SERIES_CLASSIFICATION:
        return check_series_classification(
            model, schema=schema, dataset_classes=link_dataset_classes(content)
        )
    return check_torch_tabular(
        model,
        schema=schema,
        category=category,
        dataset_classes=link_dataset_classes(content),
    )
