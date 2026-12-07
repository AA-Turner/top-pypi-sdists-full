from __future__ import annotations

import inspect
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Collection

from chalk.queries._schedule_entity_name import validate_schedule_entity_name
from chalk.utils.duration import CronTab, Duration

if TYPE_CHECKING:
    from chalk.client.models import FeatureReference, ResourceRequests, UnloadResolvers
    from chalk.integrations import IcebergWriteTo
    from chalk.queries.data_quality import CompiledCheck, DataQualityCheck, DataQualityStage


class ScheduledQuery:
    def __init__(
        self,
        name: str,
        schedule: CronTab | Duration,
        output: Collection[FeatureReference],
        recompute_features: bool | Collection[FeatureReference] = True,
        max_samples: int | None = None,
        lower_bound: datetime | timedelta | None = None,
        upper_bound: datetime | timedelta | None = None,
        tags: Collection[str] | None = None,
        dataset_name: str | None = None,
        required_resolver_tags: Collection[str] | None = None,
        store_online: bool = True,
        store_offline: bool = True,
        incremental_resolvers: Collection[str] | None = None,
        planner_options: dict[str, str] | None = None,
        env_overrides: dict[str, str] | None = None,
        resource_group: str | None = None,
        completion_deadline: timedelta | None = None,
        num_shards: int | None = None,
        num_workers: int | None = None,
        input_sql: str | None = None,
        unload_resolvers: UnloadResolvers = None,
        max_retries: int | None = None,
        resources: ResourceRequests | None = None,
        environment: str | None = None,
        use_metaplanner: bool | None = None,
        write_to: str | IcebergWriteTo | None = None,
    ):
        """Create an offline query which runs on a schedule.

        Scheduled queries do not produce datasets, but persist their results in the
        online and/or offline feature stores.

        By default, scheduled queries use incrementalization to only ingest data that
        has been updated since the last run.

        Parameters
        ----------
        name
            A unique name for the scheduled query. The name of the scheduled query
            will show up in the dashboard and will be uset to set the incremetalization
            metadata.
        schedule
            A cron schedule or a `Duration` object representing the interval at which
            the query should run.
        output
            The features that this query will compute. Namespaces are exploded into all
            features in the namespace.
        recompute_features
            Whether to recompute all features or load from the feature store.
            If `True`, all features will be recomputed.
            If `False`, all features will be loaded from the feature store.
            If a list of features, only those features will be recomputed, and the rest
            will be loaded from the feature store.
        max_samples
            The maximum number of samples to compute.
        lower_bound
            A lower bound for the query. If set, the query will not use incrementalization.
            A `datetime` is a fixed bound; a `timedelta` is resolved relative to each run
            (e.g. `-timedelta(days=7)` is the last 7 days as of the run).
        upper_bound
            An upper bound for the query. If set, the query will not use incrementalization.
            A `datetime` is a fixed bound; a `timedelta` is resolved relative to each run.
        tags
            Allows selecting resolvers with these tags.
        dataset_name
            Associated dataset name for the scheduled query. If set, each run's output is
            persisted as a revision of this dataset, independently of `store_online` and
            `store_offline`.
        required_resolver_tags
            Requires that resolvers have these tags.
        store_online
            Whether to store the results of this query in the online store.
        store_offline
            Whether to store the results of this query in the offline store.
        incremental_resolvers
            If set to None, Chalk will incrementalize resolvers in the query's root namespaces.
            If set to a list of resolvers, this set will be used for incrementalization.
            Incremental resolvers must return a feature time in its output, and must return a `DataFrame`.
            Most commonly, this will be the name of a SQL file resolver. Chalk will ingest all new data
            from these resolvers and propagate changes to values in the root namespace.
        planner_options
            A dictionary of options to pass to the planner. These are typically provided by Chalk Support
            for specific use cases.
        env_overrides
            Environment variables to apply to each scheduled query run. These are typically provided by
            Chalk Support for specific use cases.
        resource_group
            The resource group to use for the query. If not set, the default resource group will be used.
        use_metaplanner
            Whether to route scheduled query runs through the metaplanner. If unset, the server chooses
            based on deployment configuration and other query settings.
        write_to
            A storage URI (e.g. `s3://bucket/path/`) or an `IcebergWriteTo` destination
            to which each run's output rows are written directly, in addition to
            online/offline store persistence.

        Returns
        -------
        ScheduledQuery
            A scheduled query object.

        Examples
        --------
        >>> from chalk.queries import ScheduledQuery
        >>> # this scheduled query will automatically run every 5 minutes after `chalk apply`
        >>> ScheduledQuery(
        ...     name="ingest_users",
        ...     schedule="*/5 * * * *",
        ...     output=[User],
        ...     store_online=True,
        ...     store_offline=True,
        ... )
        """
        super().__init__()
        self.errors = []

        name_err = validate_schedule_entity_name(name, entity_noun="Scheduled query")
        if name_err is not None:
            self.errors.append(name_err)

        if name in CRON_QUERY_REGISTRY:
            self.errors.append(
                f"A scheduled query with name '{name}' already exists. Scheduled query names must be unique."
            )

        if len(output) == 0:
            self.errors.append(
                f"Scheduled query '{name}' was instantiated with an empty set of outputs. At least one output is required."
            )

        if isinstance(lower_bound, datetime):
            lower_bound = lower_bound.astimezone(tz=timezone.utc)
        if isinstance(upper_bound, datetime):
            upper_bound = upper_bound.astimezone(tz=timezone.utc)

        caller_filename = None
        frame = inspect.currentframe()
        assert frame is not None, "Failed to get current frame"
        caller_frame = frame.f_back
        assert caller_frame is not None, "Failed to get caller frame"
        caller_filename = caller_frame.f_code.co_filename
        del frame

        # Capture the call-site AST so that, during `chalk apply` / `chalk lint`, we
        # can surface lint diagnostics that point directly at this `ScheduledQuery(...)`
        # call (e.g. an `incremental_resolvers` entry that isn't actually incremental).
        from chalk._lsp.error_builder import FunctionCallErrorBuilder, get_function_caller_info

        self._error_builder = FunctionCallErrorBuilder(get_function_caller_info(frame_offset=1))

        # A `write_to` destination or a `dataset_name` makes a run meaningful even without
        # online/offline store persistence: the output rows are written to the destination
        # directly, or persisted as a revision of the named dataset.
        if not store_offline and not store_online and write_to is None and dataset_name is None:
            self.errors.append(
                f"Scheduled query '{name}' was instantiated with `store_offline=False` and `store_online=False`, and no `write_to` destination or `dataset_name`. Running it will have no effect, as it does not store any data."
            )

        self.input_sql = input_sql
        self.name = name
        self.cron = schedule
        self.output = [str(f) for f in output]
        self.max_samples = max_samples
        self.recompute_features = (
            recompute_features
            if recompute_features is True or recompute_features is False
            else [str(f) for f in recompute_features]
        )
        self.lower_bound = lower_bound
        self.upper_bound = upper_bound
        self.tags = tags
        self.dataset_name = dataset_name
        self.required_resolver_tags = required_resolver_tags
        self.filename = caller_filename
        self.store_online = store_online
        self.store_offline = store_offline
        if incremental_resolvers is not None and isinstance(incremental_resolvers, str):
            self.errors.append(
                f"Scheduled query '{name}' was instantiated with `incremental_resolvers={incremental_resolvers}`, but `{incremental_resolvers}` must be a list of resolver names."
            )
        self.incremental_resolvers = incremental_resolvers
        self.planner_options = {k: str(v) for k, v in planner_options.items()} if planner_options else None
        self.env_overrides = {k: str(v) for k, v in env_overrides.items()} if env_overrides else None
        self.resource_group = resource_group

        self.completion_deadline = completion_deadline
        self.max_retries = max_retries
        self.resources = resources
        self.environment = environment
        self.use_metaplanner = use_metaplanner

        self.num_shards = num_shards
        self.num_workers = num_workers
        from chalk.client.client_impl import encode_unload_resolvers
        from chalk.integrations import IcebergWriteTo

        self.write_to = write_to.to_write_to_uri() if isinstance(write_to, IcebergWriteTo) else write_to
        self.unload_resolvers = encode_unload_resolvers(unload_resolvers)

        self.input_checks: tuple[CompiledCheck, ...] = ()
        self.output_checks: tuple[CompiledCheck, ...] = ()

        CRON_QUERY_REGISTRY[name] = self

    def checks_for_stage(self, stage: DataQualityStage) -> tuple[CompiledCheck, ...]:
        """The checks attached at one stage."""
        from chalk.queries.data_quality import DataQualityStage

        return self.input_checks if stage is DataQualityStage.INPUT else self.output_checks

    def with_checks(
        self,
        *,
        input: Collection[str | DataQualityCheck] = (),  # noqa: A002 - the keyword names the stage
        output: Collection[str | DataQualityCheck] = (),
    ) -> ScheduledQuery:
        """Attach data quality checks to this query, and return it so the call chains.

        A check is SQL over the table being checked, built with one of the `Check`
        constructors. The kind you pick decides what is reported as well as what can fail:

        - `Check.sql_bool(expression, name=...)` asserts that a boolean holds.
        - `Check.sql_bad_rows(where, name=...)` takes a predicate matching the rows that
          should not exist. It fails when there are any, and reports how many there were.
        - `Check.sql_metric(expression, name=..., min=..., max=...)` reports a number and
          optionally bounds it. The number is recorded whether or not it is thresholded, so
          it can be plotted and a bound chosen from the history.
        - `Check.sql_distribution(expression, name=...)` reports an array as bucket counts.
        - `Check.sql_raw(sql)` runs a query exactly as written, naming its own `_check` /
          `_metric` / `_distribution` columns. A bare string is shorthand for this.

        Every kind but `sql_raw` takes a fragment is formatted with the `SELECT` around it,
        reading the stage's own table. Pass `from_sql=` to any of them to work over a
        derived table instead -- a group-by, a join, or a query that finds the bad rows
        itself.

        Chalk sequences the checks between the step that produces the table and the step
        that consumes it, which is what makes them gating: a failing `input` check stops the
        query before it shards, and a failing `output` check stops the computed rows from
        being written to the online and offline stores.

        Parameters
        ----------
        input
            Checks over the query's input -- its spine, however it was produced.
        output
            Checks over the query's computed output, before it is written to the stores.

        Returns
        -------
        ScheduledQuery
            This query, so `with_checks` can wrap the declaration in place.

        Examples
        --------
        >>> from chalk.queries import Check, ScheduledQuery
        >>> ScheduledQuery(
        ...     name="ingest_users",
        ...     schedule="@daily",
        ...     output=[User],
        ... ).with_checks(
        ...     input=[
        ...         Check.sql_metric("count(*)", min=1000, name="spine_rows"),
        ...     ],
        ...     output=[
        ...         Check.sql_bad_rows('"user.email" IS NULL', name="missing_email"),
        ...         Check.sql_metric(
        ...             'count("user.email") * 1.0 / count(*)',
        ...             min=0.9,
        ...             name="email_coverage",
        ...         ),
        ...         Check.sql_bool(
        ...             'max("user.age") < 120',
        ...             name="ages_plausible",
        ...             terminate_on_failure=False,
        ...         ),
        ...     ],
        ... )

        Notes
        -----
        Feature columns are dotted, so they must be quoted: `"user.email"`, not
        `user.email`. Because Chalk supplies the table, an `input` check cannot accidentally
        read `dqm.output`. `sql_raw` is the exception -- it writes its own `SELECT`, so it
        must name `dqm.input` or `dqm.output` itself, with the `dqm.` qualifier, and it is
        the only kind that can be attached to the wrong stage.

        A check that evaluates to null counts as a failure, so a check that never really ran
        cannot pass silently. Checks are gating by default: pass
        `terminate_on_failure=False` to make one advisory while it is being rolled out, and
        failures are still logged and reported while the run proceeds. Gating is per check,
        so one advisory check does not make its neighbors advisory.
        """
        from chalk.queries.data_quality import attach_checks

        return attach_checks(self, input=input, output=output)


CRON_QUERY_REGISTRY: dict[str, ScheduledQuery] = {}


def lint_incremental_resolvers(cron: ScheduledQuery, resolver_registry: object) -> None:
    """Warn when a scheduled query lists `incremental_resolvers` that aren't actually
    incremental.
    """
    incremental_resolvers = cron.incremental_resolvers
    if not incremental_resolvers:
        return
    builder = getattr(cron, "_error_builder", None)
    get_resolver = getattr(resolver_registry, "get_resolver", None)
    if builder is None or get_resolver is None:
        return

    from chalk.features.resolver import resolver_is_incremental
    from chalk.parsed.duplicate_input_gql import DiagnosticSeverityGQL, PositionGQL, RangeGQL

    base_range = builder.function_arg_range_by_name("incremental_resolvers")
    if base_range is None:
        line = max((builder.caller_info.lineno or 1) - 1, 0)
        base_range = RangeGQL(
            start=PositionGQL(line=line, character=0),
            end=PositionGQL(line=line, character=1),
        )

    # Need to offset by 1 to match the CLI renderer convention
    diagnostic_range = RangeGQL(
        start=PositionGQL(line=base_range.start.line + 1, character=base_range.start.character),
        end=PositionGQL(line=base_range.end.line + 1, character=base_range.end.character),
    )

    for resolver_name in incremental_resolvers:
        resolver = get_resolver(resolver_name)
        if resolver is None:
            builder.add_diagnostic(
                message=(
                    f"Scheduled query '{cron.name}' lists '{resolver_name}' in `incremental_resolvers`, "
                    f"but no resolver named '{resolver_name}' could be found. The scheduled query cannot "
                    f"incrementalize through a resolver that does not exist."
                ),
                label="unknown incremental resolver",
                code="214",
                range=diagnostic_range,
                severity=DiagnosticSeverityGQL.Warning,
            )
        elif not resolver_is_incremental(resolver):
            builder.add_diagnostic(
                message=(
                    f"Scheduled query '{cron.name}' lists '{resolver_name}' in `incremental_resolvers`, "
                    f"but '{resolver_name}' is not configured to be incremental, so it will not be "
                    f"incrementalized. Chalk can only incrementalize a scheduled query through resolvers "
                    f"that are themselves incremental. Add incremental settings to the resolver (an "
                    f"`incremental:` block for a SQL file resolver, or `incremental=...` for a Python resolver)."
                ),
                label="non-incremental incremental resolver",
                code="213",
                range=diagnostic_range,
                severity=DiagnosticSeverityGQL.Warning,
            )
