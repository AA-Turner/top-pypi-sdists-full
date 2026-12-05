from __future__ import annotations

import collections
import random
import sys
import time
import uuid
from contextlib import nullcontext
from datetime import datetime, timedelta
from functools import cached_property
from typing import TYPE_CHECKING, Callable, Dict, Iterable, List, Optional, Tuple

from rich import box
from rich.console import Group
from rich.padding import Padding
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    Task,
    TaskID,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
)
from rich.style import Style
from rich.table import Table
from rich.text import Text

import chalk
from chalk import EnvironmentId
from chalk._reporting.models import BatchOpKind, BatchOpStatus, BatchReport
from chalk._reporting.rich.color import PASTELY_CYAN, SHADOWY_LAVENDER, UNDERLYING_CYAN
from chalk._reporting.rich.live import ChalkLive
from chalk.client import ChalkError
from chalk.client.exc import CHALK_TRACE_ID_KEY
from chalk.utils.log_with_context import get_logger
from chalk.utils.retry import retry_call, retry_if_exception_message, wait_exponential_jitter

if TYPE_CHECKING:
    from chalk.client.client_impl import ChalkAPIClientImpl

_logger = get_logger(__name__)


_MAX_ERRORS_TO_DISPLAY = 10
_SHARD_COUNT_REFRESH_INTERVAL_SECONDS = 2.0
# First attempt where 0.5 * 1.5^(n-1) exceeds the 5s cap; bounding it also prevents float overflow.
_POLL_BACKOFF_CAP_ATTEMPT = 7
_TTableRow = Tuple[str, str]
_FailureRenderKey = tuple[int | None, bool, str | None, tuple[tuple[str, str, str | None, str | None], ...]]


class MofOptionalNCompleteColumn(MofNCompleteColumn):
    """
    Just like MofNCompleteColumn but renders just the completed count,
    instead of `completed / ?` if there is no total
    """

    def render(self, task: Task) -> Text:
        """Show completed/total."""
        completed = int(task.completed)
        if task.total:
            total = int(task.total)
            total_width = len(str(total))
            fmt = f"{completed:{total_width}d}{self.separator}{total}"
        else:
            fmt = f"{completed}"
        return Text(fmt, style="progress.download")


OFFLINE_QUERY = "Offline Query"


class ProgressService:
    def __init__(
        self,
        operation_id: uuid.UUID,
        client: "ChalkAPIClientImpl",
        environment_id: EnvironmentId,
        num_shards: int,
        show_progress: bool,
        caller_method: Optional[str],
        is_operation_finished: Callable[[], bool],
        get_num_shards: Callable[[], int | None] | None = None,
        did_operation_succeed: Callable[[], bool] | None = None,
    ):
        """
        Parameters
        ----------
        operation_id
            The ID of the operation that the ProgressService is polling for. This is commonly a
            `DatasetRevision` ID.
        client
            A ChalkClient instance.
        caller_method
            Passed only if the caller is a Dataset method. When we call Dataset methods, the
            ProgressService is implicitly called, so we want to explain to the user that their method
            will be executed once the ProgressService finishes polling for the operation to complete.
        is_operation_finished
            Checks the parent operation's authoritative status. ``num_shards`` may be a preliminary
            value that a metaplanner later replaces, so it is only used to render progress.
        get_num_shards
            Best-effort refresh of the shard count stored on the dataset revision. This count is
            display and error-reporting metadata; it is never a completion condition.
        did_operation_succeed
            Reports whether the terminal parent status was successful. If omitted, a terminal
            parent is treated as successful for backwards compatibility with direct callers.
        """
        super().__init__()
        self.operation_id = operation_id
        self.client = client
        self.caller_method = caller_method
        self._environment_id = environment_id
        self._operation_kind: Optional[BatchOpKind] = None
        self._num_shards = num_shards
        self._shard_id = 0
        self._is_operation_finished = is_operation_finished
        self._get_num_shards = get_num_shards
        self._did_operation_succeed = did_operation_succeed or (lambda: True)
        self._reports_by_shard: dict[int, BatchReport] = {}
        self._shard_task_id: TaskID | None = None
        self._next_num_shards_refresh_at = 0.0
        self._rendered_failure_reports: set[_FailureRenderKey] = set()

        try:
            from IPython import get_ipython  # noqa  # pyright: ignore

            # n.b. sometimes this is the `ipython` shell, not a notebook.
            _running_in_jupyter_notebook = get_ipython() is not None
        except ImportError:
            _running_in_jupyter_notebook = False
        if show_progress and not (_running_in_jupyter_notebook or sys.stdout.isatty()):
            _logger.warning("Progress display is not supported in dumb terminals. Progress will not be shown.")
            show_progress = False
        if show_progress:
            self.resolver_progress = Progress(
                TextColumn("  "),
                TimeElapsedColumn(),
                BarColumn(
                    finished_style=Style(color=PASTELY_CYAN),
                    style=Style(color=SHADOWY_LAVENDER),
                    complete_style=Style(color=UNDERLYING_CYAN),
                ),
                MofOptionalNCompleteColumn(),
                TextColumn("runs", style=Style(color=PASTELY_CYAN)),
                TextColumn("{task.description}"),
            )
            self.main_progress = Progress(
                TextColumn("{task.description}"),
                SpinnerColumn(style=Style(color=SHADOWY_LAVENDER)),
                TimeElapsedColumn(),
            )
            self.explainer_text = (
                Text(
                    f"The `DatasetRevision` is still being computed. {caller_method}() will execute once computation is complete.",
                    style=Style(color=PASTELY_CYAN),
                )
                if caller_method
                else None
            )
            if self._num_shards > 1 or self._get_num_shards is not None:
                self.shard_progress = Progress(
                    TextColumn("{task.description}"),
                    MofNCompleteColumn(),
                    BarColumn(
                        finished_style=Style(color=PASTELY_CYAN),
                        style=Style(color=SHADOWY_LAVENDER),
                        complete_style=Style(color=UNDERLYING_CYAN),
                    ),
                    TaskProgressColumn(),
                )
            else:
                self.shard_progress = None
        else:
            self.resolver_progress = None
            self.main_progress = None
            self.explainer_text = None
            self.shard_progress = None
        self.show_progress = show_progress

    @cached_property
    def enclosure_panel(self) -> Panel | None:
        if self.main_progress is None or self.resolver_progress is None:
            return None
        if self.shard_progress is None:
            progress_bar_group = Group(self.main_progress, self.resolver_progress)
        else:
            blank_line = Padding(Text(""), pad=(0, 0, 0, 0))
            progress_bar_group = Group(self.shard_progress, blank_line, self.main_progress, self.resolver_progress)
        panel_content_table = Table.grid()
        if self.explainer_text is not None:
            panel_content_table.add_row(Padding(self.explainer_text, (0, 0, 1, 0)))
        panel_content_table.add_row(progress_bar_group)

        enclosure_panel = Panel.fit(
            panel_content_table, title="chalk", border_style=Style(color=PASTELY_CYAN), box=box.ROUNDED, padding=(1, 2)
        )

        return enclosure_panel

    def handle_resolver_update(self, batch_report: BatchReport, fqn_to_task_id: dict[str, TaskID]) -> None:
        if self.resolver_progress is None:
            return None
        for resolver_report in batch_report.resolvers:
            fqn = resolver_report.resolver_fqn
            if fqn not in fqn_to_task_id:
                short_name = fqn.split(".")[-1]
                fqn_to_task_id[fqn] = self.resolver_progress.add_task(
                    description=f"[ {short_name} ]",
                    total=resolver_report.progress.total or None,
                )

        for resolver_report in batch_report.resolvers:
            fqn = resolver_report.resolver_fqn
            resolver_task_id = fqn_to_task_id[fqn]

            rows_done_new = resolver_report.progress.computed + resolver_report.progress.failed
            self.resolver_progress.update(
                resolver_task_id,
                completed=rows_done_new,
                # total might change as the same resolver gets invoked in a separate node
                total=resolver_report.progress.total or None,
            )

    def handle_shard_success(
        self,
        fqn_to_task_id: dict[str, TaskID],
        shard_task_id: TaskID | None,
    ):
        if shard_task_id is not None and self.shard_progress is not None:
            self.shard_progress.update(shard_task_id, advance=1)
        if self.resolver_progress is not None:
            for task_id in fqn_to_task_id.values():
                self.resolver_progress.reset(task_id)

    def handle_operation_success(self, main_task_id: TaskID, operation_display_type: str) -> None:
        if self.enclosure_panel is not None:
            self.enclosure_panel.title = "chalk ■"
        if self.main_progress is not None:
            self.main_progress.update(main_task_id, description=f"{operation_display_type} completed", completed=1)

    def refresh_num_shards(self, *, force: bool = False) -> None:
        if self._get_num_shards is None:
            return
        now = time.monotonic()
        if not force and now < self._next_num_shards_refresh_at:
            return
        self._next_num_shards_refresh_at = now + _SHARD_COUNT_REFRESH_INTERVAL_SECONDS
        try:
            num_shards = self._get_num_shards()
        except Exception as exc:
            _logger.debug("Unable to refresh offline query shard count: %s", exc)
            return
        if num_shards is None or num_shards <= 0:
            return
        self._num_shards = num_shards
        if self.shard_progress is not None and self._shard_task_id is not None:
            self.shard_progress.update(self._shard_task_id, total=num_shards)

    def _get_failing_resolver(self, batch_report: BatchReport) -> Optional[str]:
        """
        Returns
        -------
        Optional[str]
            The name of the resolver that failed, or None if no resolver failed.
        """
        for resolver in batch_report.resolvers:
            if resolver.status == BatchOpStatus.FAILED:
                return resolver.resolver_fqn

    @staticmethod
    def _get_pkey_display_value(error: ChalkError) -> Optional[str]:
        if error.display_primary_key is None:
            return None

        value = ""
        if error.display_primary_key_fqn:
            value += error.display_primary_key_fqn + ": "

        value += error.display_primary_key

        return value

    def _get_error_details(self, errors: List[ChalkError]) -> List[_TTableRow]:
        if not errors:
            return [
                (
                    "Error Message",
                    "Unfortunately the cause of this error is unknown. Please contact Chalk for support and provide the Revision ID or the Trace ID above.",
                )
            ]

        truncated_from = None
        if len(errors) > _MAX_ERRORS_TO_DISPLAY:
            truncated_from = len(errors)
            errors = errors[:_MAX_ERRORS_TO_DISPLAY]

        grouped_details: Dict[int, List[_TTableRow]] = collections.defaultdict(list)
        for i, e in enumerate(errors):
            grouped_details[i].append((f"Error {i + 1}", e.message) if len(errors) > 1 else ("Error", e.message))
            if e.exception and e.exception.message:
                grouped_details[i].append(("Exception", e.exception.message))
            if e.exception and e.exception.stacktrace:
                grouped_details[i].append(("Stacktrace", e.exception.stacktrace))
            if val := self._get_pkey_display_value(e):
                grouped_details[i].append(("Pkey", val))

        flattened_details = sum(list(grouped_details.values()), [])
        if truncated_from:
            flattened_details.append(
                ("Errors Truncated", f"Displaying only {_MAX_ERRORS_TO_DISPLAY} out of {truncated_from}")
            )

        return flattened_details

    def handle_and_raise_error(
        self,
        batch_report: BatchReport,
        main_task_id: TaskID,
        operation_display_type: str,
        is_fatal: bool = True,
    ) -> None:
        panel = self.enclosure_panel
        main_progress = self.main_progress
        if panel is None or main_progress is None:
            return

        all_errors = batch_report.all_errors or []
        if not all_errors and batch_report.error:
            # `all_errors` is added long after `error`.
            # We might be hitting old server code here,
            # make sure we can still talk to old server.
            all_errors.append(batch_report.error)

        render_key = self._failure_render_key(batch_report=batch_report, is_fatal=is_fatal, errors=all_errors)
        if render_key in self._rendered_failure_reports:
            return
        self._rendered_failure_reports.add(render_key)

        progress_table = panel.renderable

        if is_fatal:
            self.handle_explainer_text_if_erring()
        else:
            self.handle_explainer_text_if_resolver_runtime_error()
        panel.border_style = Style(color="red" if is_fatal else "yellow")
        main_progress.update(
            main_task_id,
            description=f"Error occurred while executing {operation_display_type}",
        )

        key_to_display_key = {
            CHALK_TRACE_ID_KEY: "Trace ID",
        }

        metadata = batch_report.operation_metadata or {}
        metadata_tuples = [(key_to_display_key.get(k, k), v) for k, v in metadata.items()]
        failing_resolver = self._get_failing_resolver(batch_report)

        table_contents: List[_TTableRow] = [
            ("Revision ID", str(self.operation_id)),
            *metadata_tuples,
            *([("Failing Resolver", failing_resolver)] if failing_resolver else []),
            *self._get_error_details(all_errors),
        ]
        error_box = Table(
            box=box.SQUARE,
            show_lines=True,
            show_header=False,
            style=Style(color="red" if is_fatal else "yellow"),
            row_styles=[Style(color="red" if is_fatal else "yellow")] * len(table_contents),
        )

        for row in table_contents:
            error_box.add_row(*row)

        assert isinstance(progress_table, Table)
        progress_table.add_row(Padding(Text(""), (0, 0, 1, 0)))
        progress_table.add_row(error_box)

    def _failure_render_key(
        self,
        *,
        batch_report: BatchReport,
        is_fatal: bool,
        errors: list[ChalkError],
    ) -> _FailureRenderKey:
        error_key = tuple(
            (
                str(error.code),
                error.message,
                error.resolver,
                error.feature,
            )
            for error in errors
        )
        trace_id = (batch_report.operation_metadata or {}).get(CHALK_TRACE_ID_KEY)
        return batch_report.computer_id, is_fatal, trace_id, error_key

    def handle_explainer_text_if_erring(self):
        if self.explainer_text:
            self.explainer_text.plain = "The computation for this `DatasetRevision` failed. Results are unavailable."
            self.explainer_text.style = Style(color="red")

    def handle_explainer_text_if_resolver_runtime_error(self):
        if self.explainer_text:
            self.explainer_text.plain = (
                "The computation for this `DatasetRevision` failed due to a resolver runtime error. "
                "Partial results may still be available."
            )
            self.explainer_text.style = Style(color="yellow")

    def poll_report(
        self,
        timeout: float | timedelta | None,
        completion_timeout: float | timedelta | None,
    ) -> Iterable[BatchReport]:
        if completion_timeout is None:
            completion_deadline = datetime.max
        else:
            if not isinstance(completion_timeout, timedelta):
                completion_timeout = timedelta(seconds=completion_timeout)
            completion_deadline = datetime.now() + completion_timeout

        if timeout is None:
            must_receive_next_report_by = datetime.max
        else:
            if not isinstance(timeout, timedelta):
                timeout = timedelta(seconds=timeout)
            must_receive_next_report_by = datetime.now() + timeout

        wait_between_polls = wait_exponential_jitter(initial=0.5, exp_base=1.5, max_seconds=5, jitter=0)
        poll_count = 0
        while datetime.now() < must_receive_next_report_by and datetime.now() < completion_deadline:
            if self._is_operation_finished():
                self.refresh_num_shards(force=True)
                return

            self.refresh_num_shards()

            poll_count += 1
            now = datetime.now()
            sleep_seconds = min(
                # Apply jitter after the helper; helper jitter caps at exactly 5s and makes clients poll in lockstep.
                wait_between_polls(min(poll_count, _POLL_BACKOFF_CAP_ATTEMPT)) + random.uniform(0, 0.25),
                (must_receive_next_report_by - now).total_seconds(),
                (completion_deadline - now).total_seconds(),
            )
            if sleep_seconds > 0:
                time.sleep(sleep_seconds)

            batch_report = retry_call(
                lambda: self.client.get_batch_report(self.operation_id, self._environment_id, self._shard_id),
                attempts=5,
                retry_if=retry_if_exception_message("504|dialing"),
                wait=wait_exponential_jitter(),
            )
            if batch_report is not None:
                self._reports_by_shard[self._shard_id] = batch_report
                if timeout is not None:
                    must_receive_next_report_by = datetime.now() + timeout
                self._operation_kind = batch_report.operation_kind
                yield batch_report
        # The operation may have finished while the last sleep ran into the deadline.
        try:
            is_operation_finished = self._is_operation_finished()
        except Exception as exc:
            _logger.debug("Unable to confirm offline query completion at deadline: %s", exc)
            is_operation_finished = False
        if is_operation_finished:
            self.refresh_num_shards(force=True)
            return
        if datetime.now() >= completion_deadline:
            raise TimeoutError(
                f"Timed out waiting ({completion_timeout}) for completion of operation with id '{self.operation_id}' (chalkpy=={chalk.__version__})"
            )
        else:
            raise TimeoutError(
                f"Timed out waiting ({timeout}) for next status report for operation with id '{self.operation_id}' (chalkpy=={chalk.__version__})"
            )

    def await_operation(
        self, must_fail_on_resolver_error: bool, timeout: float | timedelta | None
    ) -> dict[int, BatchReport]:
        fqn_to_task_id: dict[str, TaskID] = {}
        initial_description = "Starting query execution"
        if self.main_progress is not None:
            main_task_id = self.main_progress.add_task(description=initial_description, total=1)
            if self.shard_progress is not None:
                shard_task_id = self.shard_progress.add_task(description="Processing Shards", total=self._num_shards)
            else:
                shard_task_id = None
        else:
            main_task_id = None
            shard_task_id = None
        self._shard_task_id = shard_task_id
        context = ChalkLive(self.enclosure_panel, auto_refresh=True) if self.show_progress else nullcontext()
        with context:
            for batch_report in self.poll_report(timeout, completion_timeout=self.client.default_job_timeout):
                # Update main progress text
                if main_task_id is not None:
                    assert self.main_progress is not None
                    assert main_task_id is not None
                    if self.main_progress.tasks[main_task_id].description == initial_description:
                        description = f"Executing {OFFLINE_QUERY}: "
                        self.main_progress.update(main_task_id, description=description)
                self.handle_resolver_update(batch_report=batch_report, fqn_to_task_id=fqn_to_task_id)
                if batch_report.status == BatchOpStatus.COMPLETED:
                    self._shard_id += 1
                    if main_task_id is not None:
                        self.handle_shard_success(
                            fqn_to_task_id=fqn_to_task_id,
                            shard_task_id=shard_task_id,
                        )
                if batch_report.status == BatchOpStatus.FAILED:
                    if main_task_id is not None:
                        if all(e.is_resolver_runtime_error() for e in (batch_report.all_errors or ())):
                            # There is no chalk error, we should NOT raise an exception, but definitely warn the user
                            self.handle_and_raise_error(
                                batch_report=batch_report,
                                main_task_id=main_task_id,
                                operation_display_type=OFFLINE_QUERY,
                                is_fatal=must_fail_on_resolver_error,
                            )
                        else:
                            self.handle_and_raise_error(
                                batch_report=batch_report,
                                main_task_id=main_task_id,
                                operation_display_type=OFFLINE_QUERY,
                            )
                    # Batch reports are asynchronous snapshots. Preserve their detailed errors,
                    # but let the parent status remain the sole terminal signal.
                    self._shard_id += 1
            if main_task_id is not None and self._did_operation_succeed():
                self.handle_operation_success(main_task_id=main_task_id, operation_display_type=OFFLINE_QUERY)
        return self._reports_by_shard
