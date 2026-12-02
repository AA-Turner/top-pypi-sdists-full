"""The frame a raw-mode PyTorch model's code is called on at link time
(:mod:`tracebloc.raw_mode.torch_checks`): a DataFrame that records every column the
code read by name and the dataset does not have, so that read is refused by
name rather than reported as a failure on the dummy values."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any, Protocol, cast

# pandas ships no type stubs, and pandas-stubs is no dependency: its frame
# methods read as partially unknown, hence the pandas ignores below.
if TYPE_CHECKING:
    import pandas as pd  # pyright: ignore[reportMissingTypeStubs]


class TrainingTask(Protocol):
    """The upload ``Model`` whose training step :func:`raw_upload_failure` runs."""

    def run_training_step(self) -> tuple[str, BaseException] | None: ...


class _ColumnAttributeError(AttributeError):
    """``frame.<column>`` on a column the frame does not have. Counted only when
    it escapes the model's code (``record_escaped``), so a ``hasattr`` probe is
    not a read."""

    def __init__(self, column: str) -> None:
        super().__init__(f"the frame has no column or attribute {column!r}")
        self.column = column


def record_escaped(error: BaseException | None, missing: list[str]) -> None:
    """Add to ``missing`` the column of every ``frame.<column>`` read in the
    ``__cause__`` / ``__context__`` chain of ``error``."""
    seen: set[int] = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        if isinstance(error, _ColumnAttributeError) and error.column not in missing:
            missing.append(error.column)
        error = error.__cause__ or error.__context__


def recording_frame_type(missing: list[str]) -> type[pd.DataFrame]:
    """A DataFrame type that records, in ``missing``, every column a lookup by
    name (``[]``, ``.loc``, ``.at``) asked for and the frame does not have."""
    import numpy as np
    import pandas as pd  # pyright: ignore[reportMissingTypeStubs]

    def record(frame: pd.DataFrame, key: Any) -> None:
        listed = (list, tuple, set, pd.Index, pd.Series, np.ndarray)
        for name in list(cast("Iterable[Any]", key)) if isinstance(key, listed) else [key]:
            if isinstance(name, str) and name not in frame.columns and name not in missing:
                missing.append(name)

    class _Labels:
        """``.loc`` / ``.at``: the column part of a ``[rows, columns]`` key is
        recorded when the lookup fails."""

        def __init__(self, frame: pd.DataFrame, indexer: Any) -> None:
            self._frame = frame
            self._indexer = indexer

        def __getitem__(self, key: Any) -> Any:
            try:
                return self._indexer[key]
            except KeyError:
                parts = cast("tuple[Any, ...]", key) if isinstance(key, tuple) else ()
                if len(parts) == 2:
                    record(self._frame, parts[1])
                raise

        def __setitem__(self, key: Any, value: Any) -> None:
            self._indexer[key] = value

        def __call__(self, *args: Any, **kwargs: Any) -> _Labels:
            return _Labels(self._frame, self._indexer(*args, **kwargs))

        def __getattr__(self, name: str) -> Any:
            return getattr(self._indexer, name)

    class _RecordingFrame(pd.DataFrame):
        # Derived frames (``copy()``, a column subset, ``assign``) record too,
        # or a lookup on them would not be seen.
        @property
        def _constructor(self) -> type[_RecordingFrame]:
            return _RecordingFrame

        # A recording wrapper around the frame's own indexer, not the indexer.
        @property
        def loc(self) -> _Labels:  # pyright: ignore[reportIncompatibleMethodOverride]
            return _Labels(self, super().loc)

        @property
        def at(self) -> _Labels:  # pyright: ignore[reportIncompatibleMethodOverride]
            return _Labels(self, super().at)

        def __getitem__(self, key: Any) -> Any:
            try:
                return super().__getitem__(key)  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            except KeyError:
                record(self, key)
                raise

        # pandas marks it final; this one only renames the AttributeError it raises.
        def __getattr__(self, name: str) -> Any:  # pyright: ignore[reportIncompatibleMethodOverride]
            try:
                return super().__getattr__(name)  # pyright: ignore[reportUnknownVariableType]
            except AttributeError as error:
                if name.startswith("_") or name in self.columns:
                    raise
                raise _ColumnAttributeError(name) from error

    return _RecordingFrame


def reads_frames(model_file_path: str | None, category: str | None, framework: str | None) -> bool:
    """True for a raw-mode model the upload's smoke training step cannot run:
    time series, called on pandas frames (``model(sequences)``,
    ``model(history, forecast_horizon=H)``) that tracebloc's training loop
    never feeds, and time-to-event, an already fitted survival model on its own
    covariates, which the step would refit on ``num_feature_points`` dummy
    columns (the platform's count includes ``time``) and average with it. Raw
    mode is inference only (RFC-0243 D9), so the upload skips the step; the
    link checks the model instead (``check_series_*``, the fitted covariates)."""
    from .declaration import declares_raw_mode
    from .pairs import SURVIVAL, TORCH_SERIES

    pairs = TORCH_SERIES | SURVIVAL
    return (category, framework) in pairs and declares_raw_mode(model_file_path)


def raw_upload_failure(task: TrainingTask) -> tuple[str, BaseException] | None:
    """The upload's training-step result for ``task`` (a ``Model``):
    ``task.run_training_step()``, or ``None`` for a model :func:`reads_frames`
    skips. A zip whose files disagree on the declaration fails as
    ``("model", error)``, named as the link names it, never raised. The upload
    (``model_func_checks``) and the Run tab's Trains check
    (``tracebloc.checks.trains``) both call this, so they cannot disagree."""
    from ..exceptions import RawModeCheckError

    path = getattr(task, "_Model__model_path", None)
    try:
        skip = reads_frames(path, getattr(task, "category", None), getattr(task, "framework", None))
    except RawModeCheckError as error:
        return "model", error
    return None if skip else task.run_training_step()
