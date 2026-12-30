"""`DbtJob`: runs the dbt project inside a dbt job."""

from contextlib import nullcontext
from typing import List, Optional, Sequence, Union

import dlt
from dlt.common import logger
from dlt.common.exceptions import MissingDependencyException, TerminalException
from dlt.common.runtime import signals
from dlt.common.time import ensure_datetime_in_tz
from dlt.common.utils import custom_environ
from dlt.extract.incremental.context import TAnyTimeInterval
from dlt.helpers.dbt.exceptions import IncrementalSchemaOutOfSyncError
from dlt._workspace.deployment._retry_helpers import compute_retry_delay
from dlt._workspace.deployment.typing import TRetrySpec

from dlthub.dbt.exceptions import DbtRunReportFailed, DbtRunResultsMissing
from dlthub.dbt.job import DbtRunOutcome, run

FULL_REFRESH_ENV = "DBT_FULL_REFRESH"
"""dbt reads it in every command. `--full-refresh` in `run_params` reaches `dbt run` only,
so seeds would not be rebuilt."""

NOT_RETRIED = (
    # ie. `DbtJobConfigurationError`, wrong credentials
    TerminalException,
    MissingDependencyException,
    # the table is not rebuilt, so the model fails again
    IncrementalSchemaOutOfSyncError,
    # dbt built the models: another run would append to incremental models again
    DbtRunReportFailed,
    DbtRunResultsMissing,
)
"""Errors of `dlthub.dbt.run` that `dbt_retry` does not retry."""

SELECTION_FLAGS = {
    "select": ("--select", "-s", "--models", "--model", "-m"),
    "exclude": ("--exclude",),
    "selector": ("--selector",),
}
_SELECTION_NOUNS = {
    "select": "the selection",
    "exclude": "the exclusion",
    "selector": "the selector",
}
EVENT_TIME_FLAGS = ("--event-time-start", "--event-time-end")
FULL_REFRESH_FLAGS = ("--full-refresh", "-f")
PARTIAL_SUCCESS_STATUS = "partial success"
"""dbt's status of a microbatch model with a failed batch."""


def normalize_nodes(nodes: Union[None, str, Sequence[str]], argument: str) -> Optional[List[str]]:
    if nodes is None:
        return None
    listed = [nodes] if isinstance(nodes, str) else list(nodes)
    if not listed or any(not isinstance(entry, str) or not entry.strip() for entry in listed):
        whole = " to run the whole project" if argument == "select" else ""
        raise ValueError(
            f"`{argument}` is empty or has an empty entry: {nodes!r}. Pass at least one"
            f" `--{argument}` argument, or leave `{argument}` out{whole}."
        )
    return listed


def normalize_selector(selector: Optional[str]) -> Optional[str]:
    if selector is not None and (not isinstance(selector, str) or not selector.strip()):
        raise ValueError(
            f"`selector` is the name of a selector in `selectors.yml`. Got {selector!r}."
        )
    return selector


def normalize_run_params(run_params: Optional[Sequence[str]]) -> Optional[List[str]]:
    if run_params is None:
        return None
    if isinstance(run_params, str):
        raise ValueError(
            f"`run_params` is a list of parameters, ie. `['--threads', '4']`. Got {run_params!r}."
        )
    return list(run_params)


def get_flag_name(param: str) -> str:
    """`--select` of `--select=staging`."""
    return param.split("=", 1)[0]


def check_selection(
    select: Optional[Sequence[str]],
    exclude: Optional[Sequence[str]],
    selector: Optional[str],
    run_params: Optional[Sequence[str]],
) -> None:
    """Raises `ValueError` when `run_params` has an option that is also set as an argument, or
    when a selector is set with `select` or `exclude`, as arguments or in `run_params`."""
    arguments = {"select": select, "exclude": exclude, "selector": selector}
    given = {argument: f"`{argument}`" for argument, value in arguments.items() if value}
    for param in run_params or ():
        flag = get_flag_name(param)
        for argument, flags in SELECTION_FLAGS.items():
            if flag not in flags:
                continue
            if arguments[argument]:
                raise ValueError(
                    f"`{argument}` is {arguments[argument]!r} and `run_params` also has"
                    f" `{param}`. Set {_SELECTION_NOUNS[argument]} in `{argument}` or in"
                    " `run_params`, not both."
                )
            given.setdefault(argument, f"`{flag}` in `run_params`")
    if "selector" in given and ("select" in given or "exclude" in given):
        *first, last = given.values()
        raise ValueError(
            f"{', '.join(first)} and {last} are set together. dbt would run the selector and"
            " ignore `select` and `exclude`: set the selector or the selection, not both."
        )


def has_full_refresh(run_params: Optional[Sequence[str]]) -> bool:
    return any(get_flag_name(param) in FULL_REFRESH_FLAGS for param in run_params or ())


def event_time_interval(
    interval: Optional[TAnyTimeInterval],
    run_params: Optional[Sequence[str]],
    full_refresh: bool = False,
) -> Optional[TAnyTimeInterval]:
    """The event time of a dbt run: `interval`, or else the interval of the job run. A full
    refresh does not get the interval of the job run."""
    written = [param for param in run_params or () if get_flag_name(param) in EVENT_TIME_FLAGS]
    given = interval is not None
    if given and written:
        raise ValueError(
            f"`interval` is set and `run_params` also has `{written[0]}`. Set the event time in"
            " `interval` or in `run_params`, not both."
        )
    if not given:
        # under an event time a full refresh drops the table and builds that interval only
        full_refresh = full_refresh or has_full_refresh(run_params)
        interval = None if written or full_refresh else dlt.current.interval()
    if interval is None:
        return None
    start, end = (ensure_datetime_in_tz(bound) for bound in interval)
    if given and start > end:
        raise ValueError(
            f"`interval` starts at {start.isoformat()}, after its end at {end.isoformat()}."
        )
    # a run of a job without a schedule has equal bounds, which dbt refuses
    return interval if start < end else None


def leaves_out_failed_batches(error: Exception, full_refresh: bool) -> bool:
    """True when another dbt run without an event time does not build the failed batches of a
    microbatch model: its table is there, so dbt builds the `lookback` batches only."""
    failed = {
        result.model_name
        for result in getattr(error, "run_results", None) or ()
        if result.status == PARTIAL_SUCCESS_STATUS
    }
    if failed and full_refresh:
        # a full refresh builds a model from its `begin` again, unless it has `full_refresh: false`
        dbt_results = getattr(getattr(error, "dbt_results", None), "results", None) or ()
        failed -= {
            result.node.name
            for result in dbt_results
            if result.node.config.full_refresh is not False
        }
    return bool(failed)


class DbtJob:
    """The dbt project of a dbt job, passed as the first argument to the function of the job."""

    def __init__(
        self,
        pipeline: dlt.Pipeline,
        project_location: Optional[str] = None,
        source_dataset: Optional[str] = None,
        select: Optional[Sequence[str]] = None,
        exclude: Optional[Sequence[str]] = None,
        selector: Optional[str] = None,
        run_params: Optional[Sequence[str]] = None,
        dbt_retry: Optional[TRetrySpec] = None,
        full_refresh: bool = False,
        project_name: Optional[str] = None,
    ) -> None:
        self.pipeline = pipeline
        self.project_name = project_name
        self.project_location = project_location
        self.source_dataset = source_dataset
        self.select = select
        self.exclude = exclude
        self.selector = selector
        self.run_params = run_params
        self.dbt_retry = dbt_retry
        self.full_refresh = full_refresh
        """True on a refresh run of a job with `auto_full_refresh`."""

    def run(
        self,
        select: Union[None, str, Sequence[str]] = None,
        exclude: Union[None, str, Sequence[str]] = None,
        selector: Optional[str] = None,
        run_params: Optional[Sequence[str]] = None,
        interval: Optional[TAnyTimeInterval] = None,
    ) -> DbtRunOutcome:
        """Runs the dbt project like `dlthub.dbt.run` and reports it as a run of the pipeline.

        With `dbt_retry` on the job, a dbt run that fails is run again, and each one is reported.
        Not when a batch of a microbatch model failed in a run without an event time: another run
        would not build it.
        On a refresh run of a job with `auto_full_refresh`, dbt rebuilds seeds and incremental
        models.

        When any of `select`, `exclude` and `selector` is given, they override the whole
        selection of the job.

        Microbatch models get the interval of the job run as their event time when it starts
        before it ends, and `run_params` set none. Not in a full refresh, which is a refresh run
        of a job with `auto_full_refresh`, or `--full-refresh` in `run_params`: dbt rebuilds them
        from their `begin`, unless they have `full_refresh: false`.

        Args:
            select (Union[None, str, Sequence[str]]): Passed to `dbt run` as `--select`.
            exclude (Union[None, str, Sequence[str]]): Passed to `dbt run` as `--exclude`.
            selector (Optional[str]): Passed to `dbt run` as `--selector`: a selector of
                `selectors.yml`. Not with `select` or `exclude`.
            run_params (Optional[Sequence[str]]): Parameters of `dbt run`. Overrides
                `run_params` of the job when given.
            interval (Optional[TAnyTimeInterval]): `[start, end)` that replaces the interval of
                the job run in this call, also in a full refresh.

        Returns:
            DbtRunOutcome: The outcome of the dbt run that succeeded.

        Raises:
            ValueError: `select` or `exclude` is empty, `run_params` has an option that is also
                set as an argument, `selector` is set with `select` or `exclude`, or `interval`
                starts after it ends or is set with an event time in `run_params`.
            DBTRunnerException: dbt failed, also after its retries.
        """
        if select is None and exclude is None and selector is None:
            selected, excluded, selector = self.select, self.exclude, self.selector
        else:
            selected = normalize_nodes(select, "select")
            excluded = normalize_nodes(exclude, "exclude")
            selector = normalize_selector(selector)
        params = self.run_params if run_params is None else normalize_run_params(run_params)
        check_selection(selected, excluded, selector, params)
        interval = event_time_interval(interval, params, self.full_refresh)
        full_refresh = self.full_refresh or has_full_refresh(params)
        has_event_time = interval is not None or any(
            get_flag_name(param) in EVENT_TIME_FLAGS for param in params or ()
        )
        dbt_params = [
            *(["--select", *selected] if selected else []),
            *(["--exclude", *excluded] if excluded else []),
            *(["--selector", selector] if selector else []),
            *(params or []),
        ]

        source_dataset: Optional[dlt.Dataset] = None
        # without a destination let `run` fail, so it reports the failed run
        if self.source_dataset and self.pipeline.destination is not None:
            source_dataset = dlt.dataset(self.pipeline.destination, self.source_dataset)
        retries = 0
        with custom_environ({FULL_REFRESH_ENV: "true"}) if self.full_refresh else nullcontext():
            while True:
                # the function of a job may call `run` again after a signal
                signals.raise_if_signalled()
                try:
                    return run(
                        self.pipeline,
                        self.project_location,
                        source_dataset,
                        interval=interval,
                        run_params=dbt_params or None,
                        project_name=self.project_name,
                    )
                except Exception as exc:
                    retries += 1
                    if (
                        isinstance(exc, NOT_RETRIED)
                        or not self.dbt_retry
                        or retries > self.dbt_retry["max_retries"]
                        or (not has_event_time and leaves_out_failed_batches(exc, full_refresh))
                    ):
                        raise
                    wait = compute_retry_delay(self.dbt_retry, retries)
                    logger.warning(f"dbt failed, it runs again in {wait:.1f} seconds: {exc}")
                    # the job ends on a signal that came during the dbt run or the wait
                    signals.raise_if_signalled()
                    signals.sleep(wait)
                    signals.raise_if_signalled()
