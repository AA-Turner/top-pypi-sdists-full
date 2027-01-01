from __future__ import annotations

import logging
import threading
import time
from collections import deque
from contextlib import AbstractContextManager as ContextManager
from contextlib import contextmanager
from dataclasses import dataclass
from queue import Empty as QueueEmpty
from queue import SimpleQueue
from typing import Generator, Iterable, Literal, overload

import grpc
from google.protobuf.duration_pb2 import Duration
from google.protobuf.empty_pb2 import Empty
from google.protobuf.struct_pb2 import Struct
from google.protobuf.timestamp_pb2 import Timestamp

from . import beaker_pb2 as pb2
from ._service_client import (
    RpcBidirectionalStreamingMethod,
    RpcMethod,
    RpcStreamingMethod,
    ServiceClient,
)
from .exceptions import *
from .types import *
from .utils import pb2_to_dict


class _PendingRequests:
    """
    The requests waiting to be sent on a worker channel, shared by every stream attempt.

    ``tx`` is what :class:`BeakerEntrySender` puts requests into. ``carry`` holds requests
    that an attempt took after it was canceled; they go out first, in order, on the next attempt.
    """

    POLL_INTERVAL = 0.5

    def __init__(self, tx: SimpleQueue[pb2.ProcessQueueEntriesRequest | None]):
        self.tx = tx
        self.carry: deque[pb2.ProcessQueueEntriesRequest | None] = deque()
        self.lock = threading.Lock()

    def take(self, canceled: threading.Event) -> tuple[bool, pb2.ProcessQueueEntriesRequest | None]:
        """
        Take the next request for the attempt that owns ``canceled``.

        Returns ``(False, None)`` when the attempt should stop, because it was canceled or the
        channel is closing, and ``(True, None)`` when nothing arrived within the poll interval.
        Taking a request and checking for cancellation happen under one lock, so a request that
        an attempt takes after it was canceled is carried over to the next attempt. There is
        still a short window after gRPC has ended the call and before the attempt is canceled.
        A request taken in that window is lost, like any request in flight when a stream dies.

        The blocking ``get`` happens under the lock on purpose. It makes the next attempt wait,
        rather than take a later request ahead of one that an outgoing attempt is about to carry
        over. The hold is bounded by ``POLL_INTERVAL``.
        """
        with self.lock:
            if canceled.is_set():
                return False, None
            request: pb2.ProcessQueueEntriesRequest | None
            if self.carry:
                request = self.carry.popleft()
            else:
                try:
                    request = self.tx.get(block=True, timeout=self.POLL_INTERVAL)
                except QueueEmpty:
                    return True, None
            if canceled.is_set() or request is None:
                # Keep it for the next attempt. The `None` sentinel is kept too, so that any
                # attempt started while the channel is closing ends at once.
                self.carry.appendleft(request)
                return False, None
            return True, request


def _entry_requests(
    worker: pb2.QueueWorker,
    pending: _PendingRequests,
    canceled: threading.Event,
    logger: logging.Logger,
) -> Generator[pb2.ProcessQueueEntriesRequest, None, None]:
    yield pb2.ProcessQueueEntriesRequest(
        init=pb2.ProcessQueueEntriesRequest.Init(worker_id=worker.id)
    )
    logger.debug("Waiting for new entry process requests from thread")
    while True:
        more, request = pending.take(canceled)
        if not more:
            break
        if request is not None:
            logger.debug("Sending new entry process request from thread")
            yield request
    logger.debug("Exhausted entry process requests from thread")


class QueueClient(ServiceClient):
    """
    Methods for interacting with Beaker `Queues <https://beaker-docs.apps.allenai.org/concept/queues.html>`_.
    Accessed via the :data:`Beaker.queue <beaker.Beaker.queue>` property.

    .. warning::
        Do not instantiate this class directly! The :class:`~beaker.Beaker` client will create
        one automatically which you can access through the corresponding property.
    """

    def get(self, queue: str) -> pb2.Queue:
        """
        :examples:

        >>> with Beaker.from_env() as beaker:
        ...     queue = beaker.queue.get(queue_id)

        :returns: A :class:`~beaker.types.BeakerQueue` protobuf object.

        :raises ~beaker.exceptions.BeakerQueueNotFound: If the queue doesn't exist.
        """
        return self.rpc_request(
            RpcMethod[pb2.GetQueueResponse](self.service.GetQueue),
            pb2.GetQueueRequest(queue_id=self.resolve_queue_id(queue)),
            exceptions_for_status={grpc.StatusCode.NOT_FOUND: BeakerQueueNotFound(queue)},
        ).queue

    def create(
        self,
        name: str | None = None,
        workspace: pb2.Workspace | None = None,
        input_schema: dict | None = {},
        output_schema: dict | None = {},
        batch_size: int | None = 1,
        max_claimed_entries: int | None = None,
        wait_timeout_ms: int | None = 0,
    ) -> pb2.Queue:
        """
        Create a new queue.

        :returns: A new :class:`~beaker.types.BeakerQueue` object.
        """
        wait_timeout = None
        if wait_timeout_ms is not None:
            wait_timeout = Duration()
            wait_timeout.FromMilliseconds(wait_timeout_ms)
        input_schema_struct = Struct()
        if input_schema is not None:
            input_schema_struct.update(input_schema)
        output_schema_struct = Struct()
        if output_schema is not None:
            output_schema_struct.update(output_schema)
        return self.rpc_request(
            RpcMethod[pb2.CreateQueueResponse](self.service.CreateQueue),
            pb2.CreateQueueRequest(
                workspace_id=self.resolve_workspace_id(workspace),
                name=name,
                input_schema=input_schema_struct,
                output_schema=output_schema_struct,
                batch_size=batch_size,
                max_claimed_entries=max_claimed_entries
                if max_claimed_entries is not None
                else batch_size,
                wait_timeout=wait_timeout,
            ),
        ).queue

    def delete(
        self,
        *queues: pb2.Queue,
    ):
        """
        Delete queues.
        """
        self.rpc_request(
            RpcMethod[pb2.DeleteQueuesResponse](self.service.DeleteQueues),
            pb2.DeleteQueuesRequest(queue_ids=[self.resolve_queue_id(q) for q in queues]),
        )

    def create_worker(self, queue: pb2.Queue) -> pb2.QueueWorker:
        """
        Create a new queue worker.

        :returns: A new :class:`~beaker.types.BeakerQueueWorker` object.
        """
        return self.rpc_request(
            RpcMethod[pb2.CreateQueueWorkerResponse](self.service.CreateQueueWorker),
            pb2.CreateQueueWorkerRequest(queue_id=queue.id),
            exceptions_for_status={grpc.StatusCode.NOT_FOUND: BeakerQueueNotFound(queue.id)},
        ).queue_worker

    def list_workers(self, queue: pb2.Queue, limit: int | None = None) -> Iterable[pb2.QueueWorker]:
        """
        List queue workers.

        :returns: An iterator over :class:`~beaker.types.BeakerQueueWorker` objects.
        """
        if limit is not None and limit <= 0:
            raise ValueError("'limit' must be a positive integer")

        count = 0
        for response in self.rpc_paged_request(
            RpcMethod[pb2.ListQueueWorkersResponse](self.service.ListQueueWorkers),
            pb2.ListQueueWorkersRequest(
                options=pb2.ListQueueWorkersRequest.Opts(
                    queue_id=queue.id,
                    page_size=self.MAX_PAGE_SIZE
                    if limit is None
                    else min(self.MAX_PAGE_SIZE, limit),
                )
            ),
            exceptions_for_status={grpc.StatusCode.NOT_FOUND: BeakerQueueNotFound(queue.id)},
        ):
            for worker in response.queue_workers:
                count += 1
                yield worker
                if limit is not None and count >= limit:
                    return

    def get_entry(self, entry_id: str) -> pb2.QueueEntry:
        """
        Get a queue entry object.

        :returns: A :class:`~beaker.types.BeakerQueueEntry` object.

        :raises ~beaker.exceptions.BeakerQueueEntryNotFound: If the entry doesn't exist or has expired.
        """
        return self.rpc_request(
            RpcMethod[pb2.GetQueueEntryResponse](self.service.GetQueueEntry),
            pb2.GetQueueEntryRequest(queue_entry_id=entry_id),
            exceptions_for_status={
                grpc.StatusCode.NOT_FOUND: BeakerQueueEntryNotFound(
                    f"queue entry '{entry_id}' not found or expired"
                )
            },
        ).queue_entry

    def create_entry(
        self,
        queue: pb2.Queue,
        *,
        input: dict | None = {},
        expires_in_sec: int = 3600 * 24,
        block: bool = True,
    ) -> Iterable[pb2.CreateQueueEntryResponse]:
        """
        Submit an entry to a queue and stream response events as they happen.

        .. important::
            This method will block until the entry has been finalized. If you expect the entry
            will take a while to process, you should use :meth:`create_entry_async()` instead
            and periodically poll the entry status with :meth:`get_entry()`.

        :param input: The input data.
        :param expires_in_sec: Time until the entry expires (in seconds). Defaults to 24 hours.
        :param block: If ``True`` (the default), this method will block until new responses become
            available and continue streaming until the entry is finalized. If ``False`` this
            method will only yield the ``pending_entry`` response and then return.
        """
        expiry = Timestamp()
        expiry.GetCurrentTime()
        expiry.FromSeconds(expiry.seconds + expires_in_sec)

        input_struct = Struct()
        if input is not None:
            input_struct.update(input)

        request = pb2.CreateQueueEntryRequest(
            queue_id=self.resolve_queue_id(queue),
            input=input_struct,
            expiry=expiry,
            # NOTE: 'async' is a reserved keyword in Python so we have to do this.
            **({} if block else {"async": True}),
        )

        yield from self.rpc_streaming_request(
            RpcStreamingMethod[pb2.CreateQueueEntryResponse](self.service.CreateQueueEntry),
            request,
            exceptions_for_status={grpc.StatusCode.NOT_FOUND: BeakerQueueNotFound(queue.id)},
        )

    def create_entry_async(
        self,
        queue: pb2.Queue,
        *,
        input: dict | None = {},
        expires_in_sec: int = 3600 * 24,
    ) -> pb2.QueueEntry:
        """
        A convenience wrapper for :meth:`create_entry()` with ``block=False``. Returns the created
        entry right away.

        :returns: A new :class:`~beaker.types.BeakerQueueEntry` object.
        """
        status_count = 0
        for status in self.create_entry(
            queue, input=input, expires_in_sec=expires_in_sec, block=False
        ):
            status_count += 1
            if status.HasField("pending_entry"):
                return status.pending_entry
        raise BeakerCreateQueueEntryFailedError(
            f"Failed to create queue entry (no 'pending_entry' status was produced out of {status_count} statuses)"
        )

    def list_entries(self, queue: pb2.Queue, limit: int | None = None) -> Iterable[pb2.QueueEntry]:
        """
        List entries within a queue.

        :returns: An iterator over :class:`~beaker.types.BeakerQueueEntry` objects.
        """
        if limit is not None and limit <= 0:
            raise ValueError("'limit' must be a positive integer")

        count = 0
        Opts = pb2.ListQueueEntriesRequest.Opts
        for response in self.rpc_paged_request(
            RpcMethod[pb2.ListQueueEntriesResponse](self.service.ListQueueEntries),
            pb2.ListQueueEntriesRequest(
                options=Opts(
                    queue_id=queue.id,
                    page_size=self.MAX_PAGE_SIZE
                    if limit is None
                    else min(self.MAX_PAGE_SIZE, limit),
                )
            ),
            exceptions_for_status={grpc.StatusCode.NOT_FOUND: BeakerQueueNotFound(queue.id)},
        ):
            for entry in response.entries:
                count += 1
                yield entry
                if limit is not None and count >= limit:
                    return

    def worker_channel(
        self,
        queue: pb2.Queue,
        worker: pb2.QueueWorker,
    ) -> ContextManager[tuple[BeakerEntrySender, BeakerEntryReceiver]]:
        """
        A context manager for opening a bidirectional worker channel for consuming and responding to entries.
        The channel returned is a tuple of a :class:`BeakerEntrySender` and a :class:`BeakerEntryReceiver`,
        respectively.

        Example:

        >>> with beaker.queue.worker_channel(queue, worker) as (tx, rx):
        ...     for batch in rx.recv(max_batches=2, time_limit=10.0):
        ...         for entry_id, entry_input in batch:
        ...             tx.send(entry_id, output=entry_input)
        ...             tx.send(entry_id, done=True)

        """
        # NOTE: the extra indirection here is just to make the type hints on the public method
        # more concrete/clear.
        return self._worker_channel(queue, worker)

    @contextmanager
    def _worker_channel(
        self,
        queue: pb2.Queue,
        worker: pb2.QueueWorker,
    ) -> Generator[tuple[BeakerEntrySender, BeakerEntryReceiver], None, None]:
        tx: SimpleQueue[pb2.ProcessQueueEntriesRequest | None] = SimpleQueue()
        rx: SimpleQueue[list[pb2.QueueWorkerInput] | None] = SimpleQueue()
        done_event = threading.Event()
        error_event = threading.Event()
        thread = threading.Thread(
            target=self._process_queue_entries,
            args=(worker, _PendingRequests(tx), rx, done_event, error_event),
            name=f"beaker-queue-worker-{worker.id}",
        )
        thread.start()

        try:
            yield BeakerEntrySender(
                queue=queue,
                worker=worker,
                tx=tx,
            ), BeakerEntryReceiver(
                queue=queue,
                worker=worker,
                rx=rx,
                error=error_event,
                logger=self.logger,
            )
            if error_event.is_set():
                raise BeakerWorkerThreadError("channel thread died unexpectedly")
        finally:
            self.logger.debug(
                f"Closing down {self.__class__.__name__} queues and worker threads..."
            )
            # Set `done` before sending the sentinel so that the loop does not open a new
            # stream during shutdown.
            done_event.set()
            tx.put(None)
            thread.join()

    def _process_queue_entries(
        self,
        worker: pb2.QueueWorker,
        pending: _PendingRequests,
        rx: SimpleQueue[list[pb2.QueueWorkerInput] | None],
        done: threading.Event,
        error: threading.Event,
    ):
        # The server resets these streams routinely, so each reset is retried with a new stream.
        #
        # Each attempt gets its own `canceled` event, which is set as soon as its stream ends.
        # gRPC consumes the request iterator on its own thread and stops calling `next()` on it
        # once the call has ended. So an attempt's request iterator may never run again: if the
        # stream died just after the iterator yielded a request (which is the usual case for a
        # busy worker), it stays suspended at that `yield` forever. We therefore never wait for
        # an old iterator to exit before starting the next attempt. Waiting for it previously
        # left the worker disconnected and the context manager hanging on exit
        # (https://github.com/allenai/beaker/issues/10030).
        #
        # An old iterator that gRPC is still inside of when its call ends can still take one more
        # request. `_PendingRequests` hands such a request to the next attempt ahead of anything
        # sent after it, so an entry's output is never sent after its "done" message.
        #
        # If the channel closes right after a reset, the loop exits without starting another
        # attempt, so a carried-over request and anything still queued behind it are dropped.
        # That is the same loss as for any request in flight when a stream dies.
        retries = 0
        while not done.is_set():
            canceled = threading.Event()
            try:
                for response in self.rpc_bidirectional_streaming_request(
                    RpcBidirectionalStreamingMethod[pb2.ProcessQueueEntriesResponse](
                        self.service.ProcessQueueEntries
                    ),
                    _entry_requests(worker, pending, canceled, self.logger),
                    exceptions_for_status={
                        grpc.StatusCode.NOT_FOUND: BeakerQueueWorkerNotFound(worker.id)
                    },
                ):
                    batch_inputs = list(response.batch.worker_input)
                    self.logger.debug("Received new entry batch from thread")
                    rx.put(batch_inputs)

                    if done.is_set():
                        break

                rx.put(None)
                return
            except (BeakerStreamConnectionClosedError, BeakerServerUnavailableError) as err:
                # These errors are expected, see https://github.com/allenai/beaker/issues/6532
                # Cancel here rather than in `finally` so the old iterator stops before the wait.
                canceled.set()
                self._log_and_wait(1, err, log_level=logging.DEBUG)
            except BeakerServerError as err:
                # Cancel here rather than in `finally` so the old iterator stops before the wait.
                canceled.set()
                if retries < self.beaker.MAX_RETRIES:
                    self._log_and_wait(retries, err)
                    retries += 1
                else:
                    error.set()
                    rx.put(None)
                    raise
            except BaseException:
                error.set()
                rx.put(None)
                raise
            finally:
                canceled.set()

    def list(
        self,
        *,
        org: pb2.Organization | None = None,
        workspace: pb2.Workspace | None = None,
        sort_order: BeakerSortOrder | None = BeakerSortOrder.descending,
        sort_field: Literal["created"] = "created",
        limit: int | None = None,
    ) -> Iterable[pb2.Queue]:
        """
        List queues.

        :returns: An iterator over :class:`~beaker.types.BeakerQueue` objects.
        """
        if limit is not None and limit <= 0:
            raise ValueError("'limit' must be a positive integer")

        count = 0
        for response in self.rpc_paged_request(
            RpcMethod[pb2.ListQueuesResponse](self.service.ListQueues),
            pb2.ListQueuesRequest(
                options=pb2.ListQueuesRequest.Opts(
                    sort_clause=pb2.ListQueuesRequest.Opts.SortClause(
                        sort_order=None if sort_order is None else sort_order.as_pb2(),
                        created={} if sort_field == "created" else None,
                    ),
                    organization_id=self.resolve_org_id(org),
                    workspace_id=None
                    if workspace is None
                    else self.resolve_workspace_id(workspace),
                    page_size=self.MAX_PAGE_SIZE
                    if limit is None
                    else min(self.MAX_PAGE_SIZE, limit),
                ),
            ),
        ):
            for queue in response.queues:
                count += 1
                yield queue
                if limit is not None and count >= limit:
                    return


@dataclass
class BeakerEntrySender:
    """
    Queue entry sender. Use this to respond to queue entries consumed by a worker.

    .. warning::
        Do not instantiated this class directly! Use :meth:`~QueueClient.worker_channel()` to create one.
    """

    queue: pb2.Queue
    worker: pb2.QueueWorker
    tx: SimpleQueue[pb2.ProcessQueueEntriesRequest | None]

    @overload
    def send(
        self,
        entry_id: str,
        *,
        output: dict,
    ):
        ...

    @overload
    def send(
        self,
        entry_id: str,
        *,
        rejection: str,
    ):
        ...

    @overload
    def send(
        self,
        entry_id: str,
        *,
        done: Literal[True],
    ):
        ...

    def send(
        self,
        entry_id: str,
        *,
        output: dict | None = None,
        rejection: str | None = None,
        done: bool = False,
    ):
        """
        Send output to an entry, reject, or mark the entry as done.

        .. important::
            Only one of ``output``, ``rejection``, or ``done`` can be specified at a time, and you
            should eventually set ``done=True`` (or ``rejection=...``) on every entry.

        :param entry_id: The ID of the entry.
        :param output: Worker response data for the entry. Mutually exclusive with the other keyword args.
        :param rejection: Marks the entry as rejected. This should be a human-readable reason for rejecting the entry.
            Mutually exclusive with the other keyword args.
        :param done: Mark the entry as done. Mutually exclusive with the other keyword args.
        """
        if sum([(done is True), (output is not None), (rejection is not None)]) != 1:
            raise ValueError("exactly one of `output`, `rejection`, or `done` can be specified")

        request = pb2.ProcessQueueEntriesRequest(
            worker_output=pb2.QueueWorkerOutput(
                metadata=pb2.QueueEntryMetadata(
                    queue_id=self.queue.id, entry_id=entry_id, worker_id=self.worker.id
                ),
                output=output,
                rejection=rejection,
                done=Empty() if done else None,
            ),
        )

        if output is not None:
            self.tx.put(request)
        elif rejection is not None:
            self.tx.put(request)
        elif done:
            self.tx.put(request)


@dataclass
class BeakerEntryReceiver:
    """
    Queue entry receiver. Use this to consume queue entries as a worker.

    .. warning::
        Do not instantiated this class directly! Use :meth:`~QueueClient.worker_channel()` to create one.
    """

    queue: pb2.Queue
    worker: pb2.QueueWorker
    rx: SimpleQueue[list[pb2.QueueWorkerInput] | None]
    error: threading.Event
    logger: logging.Logger

    def recv(
        self,
        *,
        max_batches: int | None = None,
        time_limit: float | None = None,
    ) -> Generator[list[tuple[str, dict | None]], None, None]:
        """
        Receive batches of queue entries as they become available. Returns a generator of lists of
        tuples in the form ``(entry_id: str, input_data: dict | None)``.

        This will wait indefinitely on more batches unless ``max_batches`` or ``time_limit`` is set.

        :param max_batches: Stop receiving after this many batches.
        :param time_limit: Stop receiving after this many seconds.
        """
        batches_received = 0
        start_time = time.monotonic()

        def elapsed_time() -> float:
            return time.monotonic() - start_time

        def time_left() -> float | None:
            return None if time_limit is None else max(time_limit - elapsed_time(), 0.0)

        def wait_timeout() -> float:
            if (seconds_remaining := time_left()) is not None:
                return min(seconds_remaining, 1.0)
            else:
                return 1.0

        def should_wait() -> bool:
            if self.error.is_set():
                return False
            elif max_batches is not None and batches_received >= max_batches:
                self.logger.debug(
                    f"{self.__class__.__name__}.receive() finished due to max batches"
                )
                return False
            elif (seconds_remaining := time_left()) is not None and seconds_remaining <= 0:
                self.logger.debug(f"{self.__class__.__name__}.receive() finished due to time limit")
                return False
            else:
                return True

        while should_wait():
            try:
                batch = self.rx.get(
                    block=True,
                    timeout=wait_timeout(),
                )
            except QueueEmpty:
                continue

            if batch is not None:
                batches_received += 1
                entries = []
                for worker_input in batch:
                    entry_id = worker_input.metadata.entry_id
                    entry_input = (
                        None
                        if not worker_input.HasField("input")
                        else pb2_to_dict(worker_input.input)
                    )
                    entries.append((entry_id, entry_input))
                yield entries
            else:
                break

        if self.error.is_set():
            raise BeakerWorkerThreadError("channel thread died unexpectedly")
