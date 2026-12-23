from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Sequence
from copy import copy
from typing import List

from ...client import Client
from ..dbt.manifest import read_dbt_manifest
from ..dbt.report import difference_summary
from .api import APIDriver
from .convert import convert
from .errors import (
    ConflictingTableFilters,
    DbtManifestNotConverted,
    StateMachineError,
    UnsatisfiableDependencies,
    handle_state_errors,
)
from .file import FileDriver
from .filters import TableFilters
from .models import (
    Action,
    AnomaloViewAction,
    Check,
    CheckAction,
    LabelAction,
    NotificationChannelAction,
    State,
    Table,
    TableConfigAction,
    is_anomalo_view_ref,
)
from .plan import Plan, ResourceKey, build_plan, describe_resource


# Tables loaded between checkpoint writes during `pull`. Rewriting the whole file per
# table is quadratic in dump cost, so batch it: an interrupted pull loses at most this
# many tables of progress instead of all of them.
CHECKPOINT_EVERY_N_TABLES = 25

# Once any field of a system check is written, the server stores an override whose
# unset fields read back at these values. A missing param means the same at run
# time, so the planner treats the two as equal.
SYSTEM_CHECK_PARAM_DEFAULTS = {
    "alert_default_notif_channel": True,
    "keep_alerting_on_stale_data": False,
}


def _without_default_params(check: Check | None) -> Check | None:
    if check is None:
        return None
    stripped = copy(check)
    stripped.params = {
        name: value
        for name, value in check.params.items()
        if name not in SYSTEM_CHECK_PARAM_DEFAULTS
        or SYSTEM_CHECK_PARAM_DEFAULTS[name] != value
    }
    return stripped


def _with_default_params(check: Check | None) -> Check | None:
    """The check as the write and the preview see it: params plus omitted defaults.

    An update applies the params it carries and leaves the rest of the override
    alone, so a param the write omits cannot move the server off the value it
    holds. The comparison already reads an omitted param as its default, and
    naming that default in the write is what makes the file and the server agree
    after one apply instead of on every apply. Both sides of the action are
    completed, so the preview shows the defaults only where the write moves them.
    """
    if check is None:
        return None
    completed = copy(check)
    completed.params = {**SYSTEM_CHECK_PARAM_DEFAULTS, **check.params}
    return completed


def _anomalo_view_action(
    table_ref: str, from_table: Table, to_table: Table, permit_destroy: bool
) -> AnomaloViewAction | None:
    """Create an Anomalo View the file names and the server lacks, or delete one.

    A view that exists always reads back with its SQL in its configuration, so a
    view ref with no SQL on the server side is a view that doesn't exist yet. A
    view whose SQL changes is a configuration change, not this action.
    """
    if not is_anomalo_view_ref(table_ref):
        return None
    actual_sql = from_table.config.get("anomalo_view_sql")
    desired_sql = to_table.config.get("anomalo_view_sql")
    if actual_sql is None and desired_sql:
        return AnomaloViewAction(prev=None, new=desired_sql, table_ref=table_ref)
    if permit_destroy and actual_sql is not None and not to_table.config:
        return AnomaloViewAction(prev=actual_sql, new=None, table_ref=table_ref)
    return None


def _exclude_labeled_checks(table: Table, exclude_labels: set[str]) -> None:
    """Drop every check on `table` carrying one of `exclude_labels`, in place."""
    table.checks = {
        ref: check
        for ref, check in table.checks.items()
        if not check.labels or not exclude_labels.intersection(check.labels)
    }
    table.system_checks = {
        ref: check
        for ref, check in table.system_checks.items()
        if not check.labels or not exclude_labels.intersection(check.labels)
    }


class StateMachine:
    def __init__(self, client: Client):
        self.client = client

    def _get_file_driver(self, filename: str, state: State | None = None) -> FileDriver:
        """Get the appropriate file driver based on file extension."""
        if filename.endswith(".ttl"):
            from .shacl_file import ShaclFileDriver

            return ShaclFileDriver(state)
        return FileDriver(state)

    @handle_state_errors
    def pull(
        self,
        filename: str,
        table_refs: Sequence[str],
        exclude_labels: Sequence[str] | None = None,
        filters: TableFilters = TableFilters(),
    ) -> None:
        if table_refs and filters.applied_flags:
            raise ConflictingTableFilters(filters.applied_flags)
        api_state = APIDriver(self.client)
        if not table_refs:
            table_refs = sorted(api_state.pull_table_refs(filters))
        # The driver holds a reference to the state the loaders mutate, so every
        # write_file() below dumps the tables loaded so far.
        output_file = self._get_file_driver(filename, api_state.state)
        table_refs = self._resume_interrupted_pull(
            output_file, filename, api_state, table_refs
        )
        exclude_set = set(exclude_labels or ())
        for tables_loaded, table_ref in enumerate(table_refs, start=1):
            api_state.load_table(table_ref)
            api_state.load_non_system_checks(table_ref)
            api_state.load_system_checks(table_ref)
            if exclude_set:
                _exclude_labeled_checks(api_state.state.tables[table_ref], exclude_set)
            if tables_loaded % CHECKPOINT_EVERY_N_TABLES == 0:
                output_file.write_file(filename, in_progress=True)
            print(f"Loaded table {table_ref}")
        # Omitting in_progress is what marks the file complete, so a later pull
        # refreshes it instead of resuming it.
        output_file.write_file(filename)
        print(f'Configuration saved to "{filename}"')

    def _resume_interrupted_pull(
        self,
        output_file: FileDriver,
        filename: str,
        api_state: APIDriver,
        table_refs: Sequence[str],
    ) -> Sequence[str]:
        """Drop the table refs an interrupted pull already wrote to `filename`.

        Only a file the previous run left marked in-progress is resumed. A complete
        file means the last pull finished, and re-running `pull` on one has to refresh
        it — skipping every table already present would turn the usual "re-pull to
        refresh my config-as-code file" into a no-op.
        """
        if not self._is_unfinished_pull(output_file, filename):
            # Point the driver back at the state the loaders mutate: `load_file` may
            # have rebound it on the way to deciding not to resume.
            output_file.state = api_state.state
            return table_refs
        api_state.state = output_file.state
        already_pulled = output_file.state.tables
        remaining = [ref for ref in table_refs if ref not in already_pulled]
        print(
            f"Resuming interrupted pull: {len(already_pulled)} already pulled, "
            f"{len(remaining)} to go"
        )
        return remaining

    def _is_unfinished_pull(self, output_file: FileDriver, filename: str) -> bool:
        """Whether `filename` holds the checkpoint of a pull that never completed.

        Anything else — no file, an unrelated file, a checkpoint truncated mid-write —
        is simply not a resume point, and gets overwritten the way `pull` has always
        overwritten its output path. This deliberately does not raise: resuming is
        automatic now, so one unreadable file would otherwise block every later pull
        to that path.
        """
        if not os.path.exists(filename):
            return False
        try:
            output_file.load_file(filename)
        except StateMachineError:
            return False
        return output_file.pull_in_progress

    @handle_state_errors
    def examine(
        self, table_ref: str, check_ref: str | None = None, format: str = "yaml"
    ) -> None:
        api_state = APIDriver(self.client)
        if check_ref:
            api_state.load_single_check(table_ref, check_ref)
        else:
            api_state.load_table(table_ref)

        if format == "shacl":
            from .shacl_file import ShaclFileDriver

            output = ShaclFileDriver(api_state.state)
        else:
            output = FileDriver(api_state.state)
        print(output.to_string().strip())

    @handle_state_errors
    def convert_config(
        self,
        filename: str,
        output_filename: str,
        config_format: str | None,
        warehouse: str | None = None,
    ) -> None:
        """Write `filename`, read as `config_format`, as an Anomalo configuration file."""
        conversion = convert(
            config_format, filename, lambda: APIDriver(self.client), warehouse
        )
        for line in conversion.report:
            print(line)
        self._get_file_driver(output_filename, conversion.state).write_file(
            output_filename
        )
        tables = len(conversion.state.tables)
        print(
            f"Configuration for {tables} table{'' if tables == 1 else 's'} saved to"
            f' "{output_filename}"'
        )

    @handle_state_errors
    def compare_config(
        self,
        filename: str,
        target_filename: str,
        config_format: str | None,
        warehouse: str | None = None,
    ) -> None:
        """Show how `target_filename` differs from `filename` converted, and exit 1 if it does.

        Only the tables the source covers are compared, since applying a converted file
        changes nothing else.
        """
        conversion = convert(
            config_format, filename, lambda: APIDriver(self.client), warehouse
        )
        for line in conversion.report:
            print(line)
        target = self._get_file_driver(target_filename)
        target.load_file(target_filename)
        compared = State()
        for table_ref in conversion.state.tables:
            if table_ref in target.state.tables:
                compared.tables[table_ref] = target.state.tables[table_ref]
        uncompared = len(set(target.state.tables) - set(conversion.state.tables))
        if uncompared:
            print(
                f"{uncompared} table{' is' if uncompared == 1 else 's are'} in"
                f" {target_filename} but not in {filename}, and weren't compared"
            )
        actions = self._compute_actions(
            compared, self._as_written(conversion.state, target_filename)
        )
        if not actions:
            print(f"No differences: {target_filename} matches {filename}")
            return
        diff_format = "shacl" if target_filename.endswith(".ttl") else "yaml"
        self._display_diff(actions, diff_format)
        print(f"Differences: {difference_summary(actions)}")
        sys.exit(1)

    def _as_written(self, state: State, like_filename: str) -> State:
        """`state` as it reads back from a file in `like_filename`'s format.

        Each format drops some empty values when it loads, so a converted state is only
        comparable with a loaded file once it has made the same trip.
        """
        suffix = os.path.splitext(like_filename)[1] or ".yaml"
        with tempfile.TemporaryDirectory() as directory:
            path = os.path.join(directory, f"converted{suffix}")
            self._get_file_driver(path, state).write_file(path)
            written = self._get_file_driver(path)
            written.load_file(path)
        return written.state

    @handle_state_errors
    def apply(
        self,
        filename: str,
        dryrun: bool = False,
        noninteractive: bool = False,
        destroy: bool = False,
        strict: bool = True,
    ) -> None:
        if read_dbt_manifest(filename) is not None:
            raise DbtManifestNotConverted(filename)
        input_file = self._get_file_driver(filename)
        input_file.load_file(filename)
        api_state = APIDriver(self.client)
        api_state.load_from_state(input_file.state)

        if destroy:
            actions = self._compute_actions(
                api_state.state, State(), permit_destroy=True
            )
        else:
            actions = self._compute_actions(api_state.state, input_file.state)
        if not actions:
            print("No changes detected")
            return
        plan = build_plan(actions, is_satisfied=api_state.is_resource_present)
        diff_format = "shacl" if filename.endswith(".ttl") else "yaml"
        self._display_diff(plan.actions, diff_format)
        print(f"Total changes count: {len(plan)}")
        # Before writing anything: these changes cannot succeed, so under --strict
        # this exits without touching the server rather than failing partway.
        self._report_unsatisfiable(plan, strict)
        if dryrun:
            return
        if not noninteractive:
            self._prompt_continue()
        if self._apply_plan(plan, api_state):
            # A non-zero status is the only signal a CI gate wrapping `apply` gets.
            sys.exit(1)

    def _report_unsatisfiable(self, plan: Plan, strict: bool) -> None:
        if not plan.unsatisfiable:
            return
        for node, missing in plan.unsatisfiable:
            print(
                f"{'Error' if strict else 'Warning'}: cannot apply "
                f'"{node.action}" because {describe_resource(missing)} does not'
                " exist and this plan does not create it",
                file=sys.stderr,
            )
        if strict:
            raise UnsatisfiableDependencies(len(plan.unsatisfiable))

    def _apply_plan(self, plan: Plan, api_state: APIDriver) -> int:
        errors = 0
        skipped: dict[ResourceKey, str] = {}
        for i, node in enumerate(plan):
            print(f"({i + 1}/{len(plan)}) {node.action} ... ", end="", flush=True)
            if blocker := skipped.get(node.key):
                print(f"Skipped ({blocker})")
                continue
            try:
                api_state.apply_action(node.action)
                print("Success")
            except RuntimeError as e:
                errors += 1
                print(f"Error ({e})")
                # Everything downstream needs state this action was supposed to
                # write, so attempting it would only repeat the same failure in a
                # less recognisable form.
                blocked_by = f"{node.action} failed"
                for dependent in plan.dependents_of(node.key):
                    skipped.setdefault(dependent, blocked_by)
        if errors:
            print()
            print(f"Total errors count: {errors}")
        if skipped:
            print(f"Total skipped count: {len(skipped)}")
        return errors

    def _prompt_continue(self) -> None:
        print()
        try:
            value = input("Do you want to apply these changes? (y/N)")
            print()
            if value.lower() in {"y", "yes"}:
                return
        except (KeyboardInterrupt, EOFError) as e:  # noqa: F841
            print(os.linesep)
        print("Cancelled")
        sys.exit(0)

    def _display_diff(self, actions: List[Action], format: str = "yaml") -> None:
        for action in actions:
            diff_output = action.diff(format)
            if diff_output is None:
                continue
            print(action)
            print(diff_output)
            print()

    def _compute_actions(
        self, from_state: State, to_state: State, permit_destroy: bool = False
    ) -> List[Action]:
        # Emission order is the plan's tie-break (plan.py takes the earliest-emitted ready action),
        # so keep the sorted() calls below.
        actions: List[Action] = []
        for table_ref in sorted(from_state.tables.keys() | to_state.tables.keys()):
            # Consider table configuration
            from_table = from_state.tables[table_ref]
            to_table = to_state.tables[table_ref]

            if view_action := _anomalo_view_action(
                table_ref, from_table, to_table, permit_destroy
            ):
                actions.append(view_action)
                if view_action.is_delete:
                    # Deleting the view removes its configuration and checks with
                    # it, so there is nothing else to write to this table.
                    continue

            if from_table.config and not to_table.config:
                # On table deconfiguration, just unset check_cadence_type
                to_table.config = from_table.config | {"check_cadence_type": None}

            if (
                permit_destroy or to_table.config
            ) and from_table.config != to_table.config:
                actions.append(
                    TableConfigAction(
                        prev=from_table.config, new=to_table.config, table_ref=table_ref
                    )
                )

            if (
                to_table
                and to_table.labels is not None
                and to_table.labels != from_table.labels
            ):
                actions.append(
                    LabelAction(
                        prev=from_table.labels if from_table else None,
                        new=to_table.labels,
                        table_ref=table_ref,
                    )
                )

            if (
                to_table
                and to_table.notification_channels is not None
                and to_table.notification_channels != from_table.notification_channels
            ):
                actions.append(
                    NotificationChannelAction(
                        prev=from_table.notification_channels if from_table else None,
                        new=to_table.notification_channels,
                        table_ref=table_ref,
                    )
                )

            # Consider checks
            for check_ref in sorted(from_table.checks.keys() | to_table.checks.keys()):
                from_check = from_table.checks.get(check_ref)
                to_check = to_table.checks.get(check_ref)

                if comparison_from_check := from_check:
                    comparison_from_check = copy(from_check)
                    comparison_from_check.labels = None
                    comparison_from_check.notification_channels = None

                if comparison_to_check := to_check:
                    comparison_to_check = copy(to_check)
                    comparison_to_check.labels = None
                    comparison_to_check.notification_channels = None

                if (
                    permit_destroy or to_check
                ) and comparison_to_check != comparison_from_check:
                    actions.append(
                        CheckAction(
                            prev=from_check,
                            new=to_check,
                            table_ref=table_ref,
                            check_ref=check_ref,
                        )
                    )

                if (
                    to_check
                    and to_check.labels is not None
                    and to_check.labels != (from_check.labels if from_check else None)
                ):
                    actions.append(
                        LabelAction(
                            prev=from_check.labels if from_check else None,
                            new=to_check.labels,
                            table_ref=table_ref,
                            check_ref=check_ref,
                        )
                    )

                if (
                    to_check
                    and to_check.notification_channels is not None
                    and to_check.notification_channels
                    != (from_check.notification_channels if from_check else None)
                ):
                    actions.append(
                        NotificationChannelAction(
                            prev=from_check.notification_channels
                            if from_check
                            else None,
                            new=to_check.notification_channels,
                            table_ref=table_ref,
                            check_ref=check_ref,
                        )
                    )

            # Consider system checks
            for check_ref in sorted(
                from_table.system_checks.keys() | to_table.system_checks.keys()
            ):
                from_check = from_table.system_checks.get(check_ref)
                to_check = to_table.system_checks.get(check_ref)

                if comparison_from_check := from_check:
                    comparison_from_check = copy(from_check)
                    comparison_from_check.labels = None
                    comparison_from_check.notification_channels = None

                if comparison_to_check := to_check:
                    comparison_to_check = copy(to_check)
                    comparison_to_check.labels = None
                    comparison_to_check.notification_channels = None

                # Strip priority_level from DF/DV checks when cadence is automatic
                # (freshness-gated tables manage priority automatically)
                if check_ref in ("data_freshness", "data_volume"):
                    to_has_priority = (
                        comparison_to_check
                        and "priority_level" in comparison_to_check.params
                    )
                    if to_has_priority:
                        effective_cadence = to_table.config.get(
                            "check_cadence_type"
                        ) or from_table.config.get("check_cadence_type")
                        if effective_cadence == "automatic":
                            print(
                                f"Warning: Ignoring priority_level on {check_ref} for "
                                f"{table_ref} (priority is managed automatically for "
                                f"data-freshness-gated tables)",
                                file=sys.stderr,
                            )
                            comparison_to_check.params = {
                                k: v
                                for k, v in comparison_to_check.params.items()
                                if k != "priority_level"
                            }

                # When a system check doesn't exist on the server (from_check is
                # None), it will only come into existence if the table is being
                # configured for the first time (which creates system checks).
                table_being_configured = not from_table.config and to_table.config
                is_modified = _without_default_params(
                    comparison_to_check
                ) != _without_default_params(comparison_from_check)
                if to_check and not from_check and not table_being_configured:
                    print(f"Warning: Not creating {check_ref} on {table_ref}")
                    continue
                elif from_check and not to_check:
                    print(f"Warning: Not destroying {check_ref} on {table_ref}")
                    continue
                elif (
                    is_modified
                ):  # Destruction is not allowed for system checks, only modification
                    actions.append(
                        CheckAction(
                            prev=_with_default_params(comparison_from_check),
                            new=_with_default_params(comparison_to_check),
                            table_ref=table_ref,
                            check_ref=check_ref,
                            is_system_check=True,
                        )
                    )

                if (
                    to_check
                    and to_check.labels is not None
                    and to_check.labels != (from_check.labels if from_check else None)
                ):
                    actions.append(
                        LabelAction(
                            prev=from_check.labels if from_check else None,
                            new=to_check.labels,
                            table_ref=table_ref,
                            check_ref=check_ref,
                            is_system_check=True,
                        )
                    )

                if (
                    to_check
                    and to_check.notification_channels is not None
                    and to_check.notification_channels
                    != (from_check.notification_channels if from_check else None)
                ):
                    actions.append(
                        NotificationChannelAction(
                            prev=from_check.notification_channels
                            if from_check
                            else None,
                            new=to_check.notification_channels,
                            table_ref=table_ref,
                            check_ref=check_ref,
                            is_system_check=True,
                        )
                    )

        return actions
