"""`dlthub.dbt.dbt`: a dbt project as a pipeline job, declared or with a function."""

import inspect
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Generic, Optional, Sequence, Union, cast, overload

from typing_extensions import TypeVar

import dlt
from dlt.common.pipeline import TRefreshMode
from dlt.common.typing import AnyFun, Concatenate, ParamSpec
from dlt.common.utils import get_callable_name, get_module_name, without_none
from dlt._workspace.deployment import JobFactory, make_job_factory, normalize_retry
from dlt._workspace.deployment.job_result import JobRun
from dlt._workspace.deployment.typing import (
    RUN_CONTEXT_INPUT,
    TDeliverSpec,
    TExecuteSpec,
    TExposeSpec,
    TFrameworkSetting,
    TFrameworkSpec,
    TFreshnessConstraint,
    TIntervalSpec,
    TJobExposeSpec,
    TJobRunContext,
    TRefreshPolicy,
    TRequireSpec,
    TRetryPolicy,
    TRetrySpec,
    TTrigger,
    TWorkspaceAccess,
)

from dlthub.dbt.dbt_job import (
    DbtJob,
    check_selection,
    normalize_nodes,
    normalize_run_params,
    normalize_selector,
)

TFunParams = ParamSpec("TFunParams")
TFunResult = TypeVar("TFunResult", default=Any)
TDecoratedParams = ParamSpec("TDecoratedParams")
TDecoratedResult = TypeVar("TDecoratedResult")


def _run_project(dbt: DbtJob) -> None:
    """The function of a declared dbt job."""
    dbt.run()


def _check_dbt_argument(function: AnyFun) -> None:
    """Raises `TypeError` unless the first argument of `function` can take the `DbtJob`."""
    parameters = list(inspect.signature(function).parameters.values())
    positional = (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
    if (
        not parameters
        or parameters[0].kind not in positional
        or parameters[0].name == RUN_CONTEXT_INPUT
    ):
        name = get_callable_name(function)
        raise TypeError(
            f"`{name}` takes no `DbtJob` argument. `dlthub.dbt.dbt` passes the dbt project of the"
            f" job as the first argument: `def {name}(dbt: dlthub.dbt.DbtJob)`."
        )
    if parameters[0].default is not inspect.Parameter.empty:
        # dlt would make an argument with a default an input of the job
        raise TypeError(
            f"`{get_callable_name(function)}` gives its `DbtJob` argument `{parameters[0].name}` a"
            " default. `dlthub.dbt.dbt` always passes it: remove the default."
        )


def _project_location(project_location: str) -> str:
    r"""The path of the dbt project as the job definition stores it.

    The job version is a hash of the job definition, so the path must be the same on every
    machine: a project in the workspace gets a path relative to it, with `/`.

    A project outside keeps its path.

    Example, in a workspace at `/ws`:
        >>> _project_location("./dbt/")
        'dbt'
        >>> _project_location("/ws/dbt")
        'dbt'
        >>> _project_location("dbt\\jaffle")  # on Windows
        'dbt/jaffle'
        >>> _project_location("/opt/dbt")
        '/opt/dbt'
    """
    path = Path(os.path.normpath(project_location))
    if path.is_absolute():
        run_dir = Path(os.path.normpath(dlt.current.run_context().run_dir))
        if path.is_relative_to(run_dir):
            path = path.relative_to(run_dir)
    return path.as_posix()


def _job_name(pipeline_name: str) -> str:
    """Job names must be Python identifiers, pipeline names may have dashes."""
    return pipeline_name.replace("-", "_")


@dataclass(frozen=True)
class DbtDeclaration:
    """What `dlthub.dbt.dbt` was called with. Makes the dbt jobs."""

    pipeline: dlt.Pipeline
    project_name: str
    project_location: Optional[str]
    source_dataset: Optional[str]
    select: Optional[Sequence[str]]
    exclude: Optional[Sequence[str]]
    selector: Optional[str]
    run_params: Optional[Sequence[str]]
    auto_full_refresh: bool
    dbt_retry: Optional[TRetrySpec]
    name: Optional[str]
    section: Optional[str]
    declaring_section: Optional[str]
    """Section of the module that called `dlthub.dbt.dbt`."""
    job_settings: Dict[str, Any]
    """Settings that dlt applies to the job, as in `run.pipeline`."""

    @property
    def description(self) -> str:
        description = f"Runs dbt project `{self.project_name}`"
        if self.select:
            description += f", selecting `{' '.join(self.select)}`"
        if self.exclude:
            description += f", excluding `{' '.join(self.exclude)}`"
        if self.selector:
            description += f", with selector `{self.selector}`"
        return description + "."

    @property
    def framework(self) -> TFrameworkSpec:
        settings: Dict[str, Optional[TFrameworkSetting]] = {
            "project_name": self.project_name,
            "project_location": (
                _project_location(self.project_location) if self.project_location else None
            ),
            "source_dataset": self.source_dataset,
            "select": list(self.select) if self.select is not None else None,
            "exclude": list(self.exclude) if self.exclude is not None else None,
            "selector": self.selector,
        }
        framework: TFrameworkSpec = {"name": "dbt"}
        if given := dict(without_none(settings)):
            framework["settings"] = given
        return framework

    def dbt_job(self, refresh: bool) -> DbtJob:
        return DbtJob(
            self.pipeline,
            self.project_location,
            self.source_dataset,
            select=self.select,
            exclude=self.exclude,
            selector=self.selector,
            run_params=self.run_params,
            dbt_retry=self.dbt_retry,
            full_refresh=refresh and self.auto_full_refresh,
            project_name=self.project_name,
        )

    def job(self, function: Optional[AnyFun] = None) -> "DbtJobFactory[Any, Any]":
        pipeline_name = self.pipeline.pipeline_name
        deliver: TDeliverSpec = {"pipeline_name": pipeline_name}
        full_expose: TExposeSpec = dict(self.job_settings["expose"] or {})  # type: ignore[assignment]
        full_expose.setdefault("category", "pipeline")
        # TODO: set `framework` to `self.framework` when dltHub accepts the key (#491)
        full_expose.pop("framework", None)
        if function is None:
            name, section = self.name or _job_name(pipeline_name), self.section
            section = section or self.declaring_section
        else:
            # when None, dlt takes them from the function
            name, section = self.name, self.section
        factory = cast(
            DbtJobFactory[Any, Any],
            make_job_factory(
                factory_cls=DbtJobFactory,
                name=name,
                section=section,
                job_type="batch",
                deco_name="dbt",
                deliver=deliver,  # type: ignore[arg-type]
                **{**self.job_settings, "expose": full_expose},
            ),
        )
        factory.declaration = self
        if function is None:
            factory.description = self.description
        else:
            factory.bind(function)
        return factory


class DbtJobFactory(JobFactory[TFunParams, TFunResult], Generic[TFunParams, TFunResult]):
    """A pipeline job that runs a dbt project. Create it with `dlthub.dbt.dbt`.

    The function of the job receives the dbt project as a `DbtJob`. A job declared without a
    function runs the project once.
    """

    def __init__(self) -> None:
        super().__init__()
        self.declaration: DbtDeclaration = None

    def bind(self, f: AnyFun) -> "DbtJobFactory[TFunParams, TFunResult]":
        _check_dbt_argument(f)
        super().bind(f)
        return self

    @overload
    def __call__(
        self: "DbtJobFactory[[], None]",
        function: Callable[Concatenate[DbtJob, TDecoratedParams], TDecoratedResult],
        /,
    ) -> "DbtJobFactory[TDecoratedParams, TDecoratedResult]": ...

    @overload
    def __call__(self, *args: TFunParams.args, **kwargs: TFunParams.kwargs) -> TFunResult: ...

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        """Runs the job in process. A declared job called with a function returns a new job of
        that function."""
        if not self.has_function:
            if len(args) == 1 and not kwargs and callable(args[0]):
                return self.declaration.job(args[0])
            if args or kwargs:
                raise TypeError(f"dbt job `{self.name}` takes a function to decorate or nothing.")
        run_context: Optional[TJobRunContext] = kwargs.get(RUN_CONTEXT_INPUT)
        return self._call_function(self._dbt_job(run_context), *args, **kwargs)

    def run(self, run_context: TJobRunContext) -> Any:
        kwargs: Dict[str, Any] = {}
        if self.declares_run_context:
            kwargs[RUN_CONTEXT_INPUT] = run_context
        return self._call_function(self._dbt_job(run_context), **kwargs)

    def _dbt_job(self, run_context: Optional[TJobRunContext]) -> DbtJob:
        return self.declaration.dbt_job(bool(run_context and run_context.get("refresh")))

    def _call_function(self, dbt: DbtJob, *args: Any, **kwargs: Any) -> Any:
        if self.has_function:
            # dlt injects configuration and puts the job on the stack of running jobs
            return cast(AnyFun, super().__call__)(dbt, *args, **kwargs)
        with JobRun.running(self.job_ref):
            return _run_project(dbt)


def dbt(
    pipeline: dlt.Pipeline,
    /,
    project_name: str,
    project_location: Optional[str] = None,
    source_dataset: Optional[str] = None,
    select: Union[None, str, Sequence[str]] = None,
    exclude: Union[None, str, Sequence[str]] = None,
    selector: Optional[str] = None,
    run_params: Optional[Sequence[str]] = None,
    auto_full_refresh: bool = False,
    dbt_retry: Optional[Union[int, TRetryPolicy]] = None,
    name: str = None,
    section: str = None,
    trigger: Union[str, TTrigger, Sequence[Union[str, TTrigger]]] = None,
    execute: Optional[TExecuteSpec] = None,
    retry: Optional[Union[int, TRetryPolicy]] = None,
    expose: Optional[TJobExposeSpec] = None,
    require: Optional[TRequireSpec] = None,
    access: Optional[TWorkspaceAccess] = None,
    interval: Optional[TIntervalSpec] = None,
    freshness: Union[
        None, str, TFreshnessConstraint, Sequence[Union[str, TFreshnessConstraint]]
    ] = None,
    refresh_propagation: Optional[TRefreshPolicy] = None,
    auto_refresh_pipeline_mode: Optional[TRefreshMode] = None,
) -> DbtJobFactory[[], None]:
    """Makes a job that runs a dbt project and reports it as a run of `pipeline`.

    Assign the job to a name in a deployment module, or decorate a function that decides what dbt
    runs. It is a pipeline job like one made with `run.pipeline`, and it runs the project like
    `dlthub.dbt.run`.

    Example:
        >>> marts = dlt.pipeline("marts", destination="warehouse", dataset_name="analytics")
        >>> marts_dbt = dlthub.dbt.dbt(
        ...     marts, "jaffle_shop", project_location="dbt", source_dataset="raw"
        ... )
        >>>
        >>> @dlthub.dbt.dbt(marts, "jaffle_shop", project_location="dbt", trigger=ingest.success)
        ... def marts_in_steps(dbt: dlthub.dbt.DbtJob) -> None:
        ...     dbt.run(select="staging")
        ...     dbt.run(select="marts")

    Args:
        pipeline (dlt.Pipeline): Pipeline the runs are reported as. dbt runs on its destination,
            its dataset is the target schema of dbt.
        project_name (str): Name of the dbt project, as `name` in `dbt_project.yml`. A run fails
            when the project in the folder has another name.
        project_location (Optional[str]): Folder with `dbt_project.yml`. A relative path starts
            at the workspace directory. A git URL is not supported yet. Without it, `project_dir`
            of the `dbt_job` configuration is used.
        source_dataset (Optional[str]): Name of the dataset the dbt sources are in, on the
            destination of the pipeline. Defaults to the dataset of the pipeline.
        select (Union[None, str, Sequence[str]]): Passed to `dbt run` as `--select`.
        exclude (Union[None, str, Sequence[str]]): Passed to `dbt run` as `--exclude`.
        selector (Optional[str]): Passed to `dbt run` as `--selector`: a selector of
            `selectors.yml`. Not with `select` or `exclude`.
        run_params (Optional[Sequence[str]]): Parameters of `dbt run`, ie. `["--threads", "4"]`,
            passed after the selection. May have `--select`, `--exclude` or `--selector` only
            when the argument of the same name is not set.
        auto_full_refresh (bool): On a refresh run, make dbt rebuild seeds and incremental
            models (`--full-refresh`). The first run of a job on dltHub is a refresh run too: on a
            warehouse that dbt already built, it drops rows the sources no longer hold. With
            `refresh_propagation="always"` every run is a refresh run.
        dbt_retry (Optional[Union[int, TRetryPolicy]]): Runs dbt again in the same job run when it
            fails, the whole selection and not only the failed models. Takes what `retry` takes.
            Each dbt run is reported. Not retried: `DbtJobConfigurationError`, an incremental
            model that is out of sync, and a failed batch of a microbatch model in a run without
            an event time. An error of the project is retried, ie. one that does not compile.
            `retry` does not start a new job run after a failed dbt
            run: it covers failures of dltHub and connection errors of the job itself.
        name (str): Job name. Defaults to the name of the function, and without one to the name
            of the pipeline with `-` replaced by `_`.
        section (str): Config section. Defaults to the name of the declaring module.
        trigger (Union[str, TTrigger, Sequence[Union[str, TTrigger]]]): As in `run.pipeline`.
        execute (Optional[TExecuteSpec]): As in `run.pipeline`.
        retry (Optional[Union[int, TRetryPolicy]]): As in `run.pipeline`.
        expose (Optional[TJobExposeSpec]): As in `run.pipeline`.
        require (Optional[TRequireSpec]): As in `run.pipeline`.
        access (Optional[TWorkspaceAccess]): As in `run.pipeline`.
        interval (Optional[TIntervalSpec]): As in `run.pipeline`.
        freshness (Union[None, str, TFreshnessConstraint, Sequence[Union[str,
            TFreshnessConstraint]]]): As in `run.pipeline`.
        refresh_propagation (Optional[TRefreshPolicy]): As in `run.pipeline`.
        auto_refresh_pipeline_mode (Optional[TRefreshMode]): As in `run.pipeline`.

    Returns:
        DbtJobFactory: The job. Its `success` and `fail` trigger other jobs. Called with a
            function, it returns the job of that function.

    Raises:
        InvalidJobName: `name`, or the name taken from the pipeline, is not a Python identifier.
        ValueError: `retry` or `dbt_retry` is not an integer from 0 to 10 or a valid mapping,
            `select` or `exclude` is empty, `run_params` has an option that is also set as an
            argument, or `selector` is set with `select` or `exclude`.
    """
    selected = normalize_nodes(select, "select")
    excluded = normalize_nodes(exclude, "exclude")
    selector = normalize_selector(selector)
    params = normalize_run_params(run_params)
    check_selection(selected, excluded, selector, params)
    dbt_retry_spec: Optional[TRetrySpec] = None
    if dbt_retry is not None:
        dbt_retry_spec = normalize_retry(dbt_retry)
    if project_location is not None:
        project_location = os.fspath(project_location)
    if freshness is not None and not isinstance(freshness, str):
        # an iterator would be empty for the second job made from this declaration
        freshness = list(freshness)
    # section of the declaring module, as for a decorated function
    caller = inspect.currentframe().f_back
    declaring_module = sys.modules.get(caller.f_globals.get("__name__"))

    declaration = DbtDeclaration(
        pipeline=pipeline,
        project_name=project_name,
        project_location=project_location,
        source_dataset=source_dataset,
        select=selected,
        exclude=excluded,
        selector=selector,
        run_params=params,
        auto_full_refresh=auto_full_refresh,
        dbt_retry=dbt_retry_spec,
        name=name,
        section=section,
        declaring_section=get_module_name(declaring_module) if declaring_module else None,
        job_settings={
            "trigger": trigger,
            "execute": execute,
            "retry": retry,
            "expose": expose,
            "require": require,
            "access": access,
            "interval": interval,
            "freshness": freshness,
            "refresh_propagation": refresh_propagation,
            "auto_refresh_pipeline_mode": auto_refresh_pipeline_mode,
        },
    )
    return declaration.job()
