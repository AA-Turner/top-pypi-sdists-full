from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import AsyncGenerator, Iterator, Sequence

from flyte._initialize import ensure_client, get_client
from flyte._logging import logger
from flyte.syncify import syncify
from flyteidl2.logs.dataplane import payload_pb2 as logs_pb2

from flyteplugins.union.internal.support.payload_pb2 import (
    APPLICATION_UNION_OPERATOR,
    Application,
    TailSystemLogsRequest,
)
from flyteplugins.union.remote._cluster_aware_support import support_service_for


def _pod_of(log_lines: logs_pb2.LogLines, containers: Sequence[logs_pb2.ContainerIdentifier]) -> str:
    """The pod a batch of lines came from.

    Older dataplanes leave ``container`` unset and index into the sent list.
    """
    if log_lines.container.kubernetes_pod_name:
        return log_lines.container.kubernetes_pod_name
    index = log_lines.container_index
    if 0 <= index < len(containers):
        return containers[index].kubernetes_pod_name
    return ""


def _normalize(line: logs_pb2.LogLine, pod: str) -> logs_pb2.LogLine:
    """Prefix the line with its pod and end it with a newline.

    Both renderers print messages back to back, so each must end its own line.
    """
    message = f"[{pod}] {line.message}" if pod else line.message
    if not message.endswith(("\n", "\r")):
        message += "\n"
    if message == line.message:
        return line
    normalized = logs_pb2.LogLine()
    normalized.CopyFrom(line)
    normalized.message = message
    return normalized


def _lines_of(log_lines: logs_pb2.LogLines, pod: str) -> Iterator[logs_pb2.LogLine]:
    """Flatten one ``LogLines`` batch into ``LogLine`` protos.

    The deprecated raw ``lines`` duplicate them without timestamp or originator.
    """
    if log_lines.structured_lines:
        for line in log_lines.structured_lines:
            yield _normalize(line, pod)
        return
    for raw in log_lines.lines:
        yield _normalize(logs_pb2.LogLine(message=raw), pod)


@dataclass
class SystemLogs:
    """Logs of the Union system components running on a cluster's dataplane.

    Selected by Kubernetes label rather than by any Flyte object.
    """

    @staticmethod
    def _request(
        cluster_name: str,
        namespace: str,
        application: Application | None = APPLICATION_UNION_OPERATOR,
        pod_label_selector: str | None = None,
        start_time: datetime | None = None,
        node_name: str | None = None,
        source: logs_pb2.LogsSource = logs_pb2.LogsSource.LIVE_OR_PERSISTED,
    ) -> TailSystemLogsRequest:
        """Build a TailSystemLogsRequest, checking what the server checks.

        Catching it here turns an opaque RPC failure into a real error.
        """
        if not cluster_name:
            raise ValueError("cluster_name is required")
        if not namespace:
            raise ValueError("namespace is required")
        if pod_label_selector is not None and application is not None:
            raise ValueError("pass either an application or a pod_label_selector, not both")

        request = TailSystemLogsRequest(
            cluster_name=cluster_name,
            namespace=namespace,
            node_name=node_name or "",
            source=source,
        )
        if pod_label_selector is not None:
            if not pod_label_selector:
                raise ValueError("pod_label_selector cannot be empty")
            request.pod_label_selector = pod_label_selector
        else:
            if application is None or application == Application.APPLICATION_UNSPECIFIED:
                raise ValueError("an application or a pod_label_selector is required")
            request.application = application
        if start_time is not None:
            request.start_time.FromDatetime(start_time)
        return request

    @syncify
    @classmethod
    async def tail(
        cls,
        cluster_name: str,
        namespace: str,
        application: Application | None = APPLICATION_UNION_OPERATOR,
        pod_label_selector: str | None = None,
        start_time: datetime | None = None,
        node_name: str | None = None,
        source: logs_pb2.LogsSource = logs_pb2.LogsSource.LIVE_OR_PERSISTED,
    ) -> AsyncGenerator[logs_pb2.LogLine, None]:
        """Stream the system logs of a cluster's dataplane components.

        Ends when the dataplane closes the stream; there is no reconnect. Lines
        are prefixed with their pod once more than one pod is in the stream.

        Args:
            cluster_name: Name of the cluster whose dataplane to read from.
            namespace: Kubernetes namespace the components run in.
            application: Which component to tail. Mutually exclusive with
                ``pod_label_selector``; pass ``None`` when using one.
            pod_label_selector: Kubernetes label selector to pick pods with, for
                components the ``Application`` enum does not name.
            start_time: Earliest time to read logs from. Defaults to the start of
                the retained logs.
            node_name: Only stream logs of pods running on this Kubernetes node.
            source: Whether to read live logs, persisted logs, or (the default)
                live logs falling back to persisted when no live pods match.
        """
        request = cls._request(
            cluster_name=cluster_name,
            namespace=namespace,
            application=application,
            pod_label_selector=pod_label_selector,
            start_time=start_time,
            node_name=node_name,
            source=source,
        )

        ensure_client()
        svc = support_service_for(get_client())

        containers: list[logs_pb2.ContainerIdentifier] = []
        pods: set[str] = set()
        try:
            async for response in svc.tail_system_logs(request):
                which = response.WhichOneof("resp")
                if which == "containers":
                    # Re-sent whenever the matching pods change, so never read just once.
                    containers = list(response.containers.containers)
                    pods.update(c.kubernetes_pod_name for c in containers if c.kubernetes_pod_name)
                    logger.debug(f"System log stream containers: {[c.kubernetes_pod_name for c in containers]}")
                    continue
                if which != "log_lines_batch":
                    continue
                for log_lines in response.log_lines_batch.logs:
                    pod = _pod_of(log_lines, containers)
                    if pod:
                        pods.add(pod)
                    for line in _lines_of(log_lines, pod if len(pods) > 1 else ""):
                        yield line
        except (asyncio.CancelledError, KeyboardInterrupt, StopAsyncIteration):
            return

    @classmethod
    async def create_viewer(
        cls,
        cluster_name: str,
        namespace: str,
        application: Application | None = APPLICATION_UNION_OPERATOR,
        pod_label_selector: str | None = None,
        start_time: datetime | None = None,
        node_name: str | None = None,
        source: logs_pb2.LogsSource = logs_pb2.LogsSource.LIVE_OR_PERSISTED,
        max_lines: int = 30,
        show_ts: bool = False,
        raw: bool = True,
    ):
        """Stream a cluster's system logs to the console.

        Args:
            max_lines: Lines kept in view, when not raw.
            show_ts: Whether to prefix each line with its timestamp.
            raw: Print lines as they arrive, scrolling the terminal. When False,
                they are shown in an auto-scrolling box of ``max_lines`` lines.

        The remaining arguments select the stream and are passed to :meth:`tail`.
        """
        # Deferred so importing this module doesn't pull in rich's console machinery.
        from flyte.remote._logs import AsyncLogViewer, _format_line  # noqa: PLC0415
        from rich.console import Console  # noqa: PLC0415

        stream = cls.tail.aio(
            cluster_name=cluster_name,
            namespace=namespace,
            application=application,
            pod_label_selector=pod_label_selector,
            start_time=start_time,
            node_name=node_name,
            source=source,
        )

        if raw:
            console = Console()
            async for line in stream:
                text = _format_line(line, show_ts=show_ts, filter_system=False)
                if text:
                    console.print(text, end="")
            return

        await AsyncLogViewer(
            log_source=stream,
            max_lines=max_lines,
            show_ts=show_ts,
            name=f"{cluster_name}/{namespace}",
        ).run()
