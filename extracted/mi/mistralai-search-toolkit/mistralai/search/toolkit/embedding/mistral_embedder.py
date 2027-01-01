import asyncio
import contextlib
import copy
import enum
import functools
import math
import random
import time
from collections.abc import Coroutine
from dataclasses import dataclass, field
from typing import Any, Protocol, override

from mistral_common.tokens.tokenizers.mistral import MistralTokenizer
from mistralai.client import Mistral
from mistralai.client.errors.mistralerror import MistralError
from mistralai.client.models.apiendpoint import APIEndpoint
from mistralai.client.models.batchjob import BatchJob
from mistralai.client.models.embeddingresponse import EmbeddingResponse
from structlog import get_logger

from mistralai.search.toolkit.clients.mistral import build_mistral_client
from mistralai.search.toolkit.context import IngestContext, RetrievalContext, resolve_mistral_http_headers
from mistralai.search.toolkit.embedding.embedder import Embedder, EmbeddingResult
from mistralai.search.toolkit.embedding.errors import EmbedderException, TooManyTokensException
from mistralai.search.toolkit.embedding.instrumentation import EmbedderInstrumentation

logger = get_logger(__name__)

MODEL_1024_EMBEDDING: str = "mistral-embed"  # 1024 dim
MODEL_256_EMBEDDING: str = "mistral-embed-dim256-2510"  # 256 dim
MODEL_128_EMBEDDING: str = "mistral-embed-dim128-2510"  # 128 dim

DEFAULT_LOW_PRIORITY: float = 0.35  # default low priority to be used
DEFAULT_MAX_TOKENS_PER_REQUEST = 32768
DEFAULT_MAX_INPUTS_PER_REQUEST = 64
DEFAULT_MAX_TOKENS_PER_INPUT = 8192
DEFAULT_MAX_RETRY = 3
DEFAULT_MAX_CONCURRENCY = 10
DEFAULT_BATCH_FLUSH_DELAY = 0.05
DEFAULT_BATCH_API_POLL_INTERVAL_SECONDS = 10.0
DEFAULT_BATCH_API_FAILED_JOB_RETRIES = 5
_BATCH_API_CANCEL_TIMEOUT_SECONDS = 10.0
# Within the cancel's timeout, so a hung headers provider still leaves time to cancel with the fallback.
_BATCH_API_CANCEL_HEADERS_TIMEOUT_SECONDS = 3.0
_DEFAULT_BATCH_API_ENDPOINT: APIEndpoint = "/v1/embeddings"
_RUNNING_BATCH_JOB_STATUSES = {"QUEUED", "RUNNING", "CANCELLATION_REQUESTED"}


@functools.lru_cache(maxsize=None)
def _get_tokenizer_from_model_name(model_name: str) -> MistralTokenizer:
    # All embedding models use the same tokenizer, so we can just return the same one for all models.
    # Cached: instantiation loads the vocab and is slow, and the tokenizer is stateless for encode/decode,
    # so one instance is shared across all embedders for a given model name.
    return MistralTokenizer.v1()


def _optional_str(value: object) -> str | None:
    return value if isinstance(value, str) else None


# Retrieval embeds queries; ingestion (``process``, ``embed_chunks``) embeds documents. Either context's Mistral client
# headers go with the request.
_CallContext = IngestContext | RetrievalContext


class _FlushCallback(Protocol):
    def __call__(self, inputs: list[str], *, context: _CallContext) -> Coroutine[Any, Any, EmbeddingResult]: ...


class _EmbeddingExecutionMode(enum.Enum):
    IMMEDIATE = "immediate"
    QUEUED = "queued"


@dataclass
class _PendingEmbeddingRequest:
    """An embed() call's contribution to the accumulation buffer."""

    texts: list[str]
    token_count: int
    future: asyncio.Future[EmbeddingResult]
    context: _CallContext = field(default_factory=RetrievalContext)


@dataclass(frozen=True)
class MistralBatchEmbeddingResult:
    job_id: str
    status: str
    total_requests: int
    completed_requests: int
    succeeded_requests: int
    failed_requests: int
    output_file: str
    error_file: str | None = None


class _BatchAccumulator:
    """Accumulates ``_PendingEmbeddingRequest`` items and flushes them as a single API call.

    Flush is triggered by either reaching the token/input-count threshold
    or by a configurable deadline after the first submission into an empty
    buffer.  The actual API call is delegated to a caller-provided
    *flush_callback*.
    """

    def __init__(
        self,
        *,
        flush_delay: float,
        max_tokens: int,
        max_inputs: int,
        flush_callback: _FlushCallback,
    ) -> None:
        self._flush_delay = flush_delay
        self._max_tokens = max_tokens
        self._max_inputs = max_inputs
        self._flush_callback = flush_callback

        self._buffer: list[_PendingEmbeddingRequest] = []
        self._buffer_tokens: int = 0
        self._buffer_input_count: int = 0
        self._lock: asyncio.Lock = asyncio.Lock()
        self._flush_task: asyncio.Task | None = None
        self._active_flush_tasks: set[asyncio.Task] = set()

    async def enqueue(self, entry: _PendingEmbeddingRequest) -> None:
        """Add *entry* to the buffer, flushing first if limits would be exceeded."""
        async with self._lock:
            self._evict_cancelled()

            would_exceed_tokens = self._buffer_tokens + entry.token_count > self._max_tokens
            would_exceed_inputs = self._buffer_input_count + len(entry.texts) > self._max_inputs
            would_change_context = self._buffer and self._buffer[0].context != entry.context
            if self._buffer and (would_exceed_tokens or would_exceed_inputs or would_change_context):
                self._flush()

            self._buffer.append(entry)
            self._buffer_tokens += entry.token_count
            self._buffer_input_count += len(entry.texts)

            if self._flush_task is None:
                self._flush_task = asyncio.create_task(self._deadline_flush())

    def _evict_cancelled(self) -> None:
        """Remove entries whose future has been cancelled and adjust counters.

        Must be called while holding ``_lock``.
        """
        live: list[_PendingEmbeddingRequest] = []
        tokens = 0
        input_count = 0
        for entry in self._buffer:
            if entry.future.cancelled():
                continue
            live.append(entry)
            tokens += entry.token_count
            input_count += len(entry.texts)
        self._buffer = live
        self._buffer_tokens = tokens
        self._buffer_input_count = input_count

    def _flush(self) -> None:
        """Snapshot the buffer and spawn a task to execute the flush.

        Must be called while holding ``_lock``.
        """
        if not self._buffer:
            return

        entries = self._buffer
        self._buffer = []
        self._buffer_tokens = 0
        self._buffer_input_count = 0

        if self._flush_task is not None:
            self._flush_task.cancel()
            self._flush_task = None

        task = asyncio.create_task(self._execute_flush(entries))
        self._active_flush_tasks.add(task)
        task.add_done_callback(self._active_flush_tasks.discard)

    async def _execute_flush(self, entries: list[_PendingEmbeddingRequest]) -> None:
        """Execute a flush: call the API and resolve/reject all futures."""
        entries = [e for e in entries if not e.future.cancelled()]
        if not entries:
            return

        all_texts: list[str] = []
        for entry in entries:
            all_texts.extend(entry.texts)

        try:
            result = await self._flush_callback(all_texts, context=entries[0].context)
        except Exception as exc:
            for entry in entries:
                if not entry.future.done():
                    exc_copy = copy.copy(exc)
                    exc_copy.__traceback__ = exc.__traceback__
                    exc_copy.__cause__ = exc.__cause__
                    exc_copy.__context__ = exc.__context__
                    entry.future.set_exception(exc_copy)
            return

        offset = 0
        for entry in entries:
            count = len(entry.texts)
            entry_embeddings = result.embeddings[offset : offset + count]
            offset += count
            if not entry.future.done():
                entry.future.set_result(
                    EmbeddingResult(
                        embeddings=entry_embeddings,
                        total_tokens=entry.token_count,
                    )
                )

    async def _deadline_flush(self) -> None:
        """Sleep for the flush delay, then flush if the buffer is non-empty."""
        await asyncio.sleep(self._flush_delay)
        async with self._lock:
            self._flush_task = None
            self._flush()


class MistralEmbedder(Embedder):
    """
    Mistral embedder that generates embeddings via the Mistral API.

    Operates on plain strings. Chunk-to-string extraction and
    embedding-to-chunk assignment are caller responsibilities.

    Attributes:
        client: Mistral instance used to interact with the Mistral API.
            Default: a client built from ``MISTRAL_API_KEY`` when ``None`` is passed.

        headers: Custom HTTP headers to include in API requests.
            Default: Empty dictionary.

        model_name: Name of the Mistral embedding model to use.
            Default: MODEL_128_EMBEDDING (a 128-dimensional embedding model).

        priority: Priority level for internal mistral embedding requests.
            Default: 0.35 (low priority)

        max_tokens_per_request: Maximum number of tokens allowed in a single request.
            If the total token count of inputs exceeds this limit, the inputs
            will be split into multiple requests.
            Default: 32768.

        max_inputs_per_request: Maximum number of input strings allowed in a single request.
            If the number of inputs exceeds this limit, they will be split into
            multiple requests.
            Default: 64.

        max_tokens_per_input: Maximum number of tokens allowed in a single input.
            Any input exceeding this limit will fail fast before any API call,
            unless ``truncate_oversized_inputs`` is set. Clamped to
            ``max_tokens_per_request``.
            Default: 8192.

        truncate_oversized_inputs: Truncate inputs longer than ``max_tokens_per_input``
            instead of failing.
            Default: False.

        max_retry: Maximum number of retry attempts for failed requests.
            The embedder retries only 429 (Too Many Requests) and 503 (Service
            Unavailable) responses, using exponential backoff with jitter. Set to 0
            to disable retries.
            Default: 3 (three retry attempts).

        max_concurrency: Maximum number of in-flight embedding API requests.
            Bounds concurrent ``embeddings.create`` calls so a caller cannot
            saturate the embedding models. The limit is shared across every
            ``embed()``/``embed_query()`` call on the same instance, which is
            what makes it a per-process throttle when a workflow fans out
            concurrent documents through one embedder. Pass ``None`` to disable
            the limiter, or an ``asyncio.Semaphore`` to share a bound across
            several embedders.
            Default: 10.

        output_dimension: For codestral-embed models the number of output
            dimensions of the embedding.
            Default: None (will use the default dimension for the given model)

        batch_flush_delay: Seconds a partially filled batch waits for inputs from
            concurrent calls on the same instance before it is sent.
            Default: 0.05.
    """

    client: Mistral
    headers: dict[str, str]
    model_name: str
    priority: float
    max_tokens_per_request: int
    max_inputs_per_request: int
    max_tokens_per_input: int
    max_retry: int
    output_dimension: int | None = None

    instrumentation: EmbedderInstrumentation

    def __init__(
        self,
        client: Mistral | None = None,
        headers: dict[str, str] | None = None,
        model_name: str = MODEL_128_EMBEDDING,
        priority: float = DEFAULT_LOW_PRIORITY,
        max_tokens_per_request: int = DEFAULT_MAX_TOKENS_PER_REQUEST,
        max_inputs_per_request: int = DEFAULT_MAX_INPUTS_PER_REQUEST,
        max_tokens_per_input: int = DEFAULT_MAX_TOKENS_PER_INPUT,
        truncate_oversized_inputs: bool = False,
        max_concurrency: int | asyncio.Semaphore | None = DEFAULT_MAX_CONCURRENCY,
        max_retry: int = DEFAULT_MAX_RETRY,
        output_dimension: int | None = None,
        batch_flush_delay: float = DEFAULT_BATCH_FLUSH_DELAY,
    ):
        super().__init__(model_name)

        if max_tokens_per_input > max_tokens_per_request:
            logger.warning(
                "max_tokens_per_input exceeds max_tokens_per_request, clamping to min value",
                max_tokens_per_input=max_tokens_per_input,
                max_tokens_per_request=max_tokens_per_request,
            )
            max_tokens_per_input = max_tokens_per_request

        self.client = client or build_mistral_client()
        self.headers = headers if headers is not None else {}
        self.priority = priority
        self.max_tokens_per_request = max_tokens_per_request
        self.max_inputs_per_request = max_inputs_per_request
        self.max_tokens_per_input = max_tokens_per_input
        self.truncate_oversized_inputs = truncate_oversized_inputs
        self.max_concurrency = max_concurrency
        self.max_retry = max_retry
        self.output_dimension = output_dimension
        self._tokenizer = _get_tokenizer_from_model_name(model_name)

        self._request_semaphore: asyncio.Semaphore | None
        if isinstance(max_concurrency, asyncio.Semaphore):
            self._request_semaphore = max_concurrency
        elif max_concurrency and max_concurrency > 0:
            self._request_semaphore = asyncio.Semaphore(max_concurrency)
        else:
            self._request_semaphore = None

        self.headers["x-request-priority"] = str(self.priority)

        self.instrumentation = EmbedderInstrumentation()

        self._accumulator = _BatchAccumulator(
            flush_delay=batch_flush_delay,
            max_tokens=max_tokens_per_request,
            max_inputs=max_inputs_per_request,
            flush_callback=self._embed_batch,
        )

    def _count_tokens(self, text: str) -> int:
        return len(self._tokenizer.instruct_tokenizer.tokenizer.encode(text, bos=True, eos=True))

    def _truncate_to_max_tokens(self, text: str) -> str:
        """Truncate text so it fits within max_tokens_per_input.

        Encodes without special tokens, truncates the content token list
        (reserving 2 slots for BOS/EOS that the embedder model counts in its limit), then decodes.
        """
        tokenizer = self._tokenizer.instruct_tokenizer.tokenizer
        content_tokens = tokenizer.encode(text, bos=False, eos=False)
        # The embedder model counts BOS + EOS in its token limit,
        # so reserve 2 slots for them when truncating content.
        content_limit = self.max_tokens_per_input - 2
        if len(content_tokens) <= content_limit:
            return text
        logger.warning(
            "Truncating oversized embedder input",
            original_tokens=len(content_tokens) + 2,
            limit=self.max_tokens_per_input,
        )
        return tokenizer.decode(content_tokens[:content_limit])

    def _split_inputs(
        self,
        inputs: list[str],
    ) -> tuple[list[list[str]], list[int]]:
        """
        Split inputs into batches based on token and input-count limits.

        Args:
            inputs: List of input strings to split

        Returns:
            Tuple of (batches, token_counts) where batches is a list of lists
            of input strings, and token_counts is the total token count per batch.

        Raises:
            TooManyTokensException: If an input exceeds the token limit
                and ``truncate_oversized_inputs`` is False.
        """

        input_splits: list[list[str]] = []
        token_counts: list[int] = []
        current_batch: list[str] = []
        current_tokens = 0

        for input_text in inputs:
            input_tokens = self._count_tokens(input_text)

            if input_tokens > self.max_tokens_per_input:
                if self.truncate_oversized_inputs:
                    input_text = self._truncate_to_max_tokens(input_text)
                    input_tokens = self._count_tokens(input_text)
                else:
                    processed_count = sum(len(b) for b in input_splits) + len(current_batch)
                    raise TooManyTokensException(
                        f"Mistral embedding failed while splitting inputs: an input has {input_tokens} tokens,"
                        f" exceeding the limit of {self.max_tokens_per_input}",
                        input_index=processed_count,
                        token_count=input_tokens,
                        limit=self.max_tokens_per_input,
                    )

            would_exceed_tokens = current_tokens + input_tokens > self.max_tokens_per_request
            would_exceed_inputs = len(current_batch) + 1 > self.max_inputs_per_request
            if current_batch and (would_exceed_tokens or would_exceed_inputs):
                input_splits.append(current_batch)
                token_counts.append(current_tokens)
                current_batch = []
                current_tokens = 0

            current_batch.append(input_text)
            current_tokens += input_tokens

        if current_batch:
            input_splits.append(current_batch)
            token_counts.append(current_tokens)

        return input_splits, token_counts

    def _is_unrecoverable_error(self, exception: Exception) -> bool:
        """Check if an error should fail fast instead of being retried."""
        if not isinstance(exception, MistralError):
            return True

        # MistralError.status_code mirrors the upstream HTTP status code.
        # We retry only 429 (Too Many Requests) and 503 (Service Unavailable),
        # because both indicate temporary conditions that may succeed later.
        return exception.status_code not in (429, 503)

    async def run_batch_embedding_job(
        self,
        input_file_id: str,
        *,
        metadata: dict[str, str] | None = None,
        timeout_hours: int = 24,
        poll_interval_seconds: float = DEFAULT_BATCH_API_POLL_INTERVAL_SECONDS,
        max_failed_job_retries: int = DEFAULT_BATCH_API_FAILED_JOB_RETRIES,
        context: RetrievalContext = RetrievalContext(),
    ) -> MistralBatchEmbeddingResult:
        """Run an embeddings Batch API job for an already-uploaded input file.

        If waiting for the job times out, fails or is cancelled, the job is cancelled
        (best effort) before the error propagates.
        """
        if timeout_hours <= 0:
            raise EmbedderException("Mistral Batch API timeout_hours must be positive")

        deadline = time.monotonic() + timeout_hours * 60 * 60
        last_job: BatchJob | None = None
        for retry_count in range(max_failed_job_retries + 1):
            remaining_timeout_hours = self._remaining_timeout_hours(
                deadline=deadline,
                timeout_hours=timeout_hours,
            )
            create_headers = await resolve_mistral_http_headers(self.headers, context)
            job = await self.client.batch.jobs.create_async(
                input_files=[input_file_id],
                model=self.model_name,
                endpoint=_DEFAULT_BATCH_API_ENDPOINT,
                metadata=metadata or {},
                timeout_hours=remaining_timeout_hours,
                http_headers=create_headers,
            )
            try:
                last_job = await self._wait_for_batch_job(
                    job,
                    deadline=deadline,
                    timeout_hours=timeout_hours,
                    poll_interval_seconds=poll_interval_seconds,
                    context=context,
                )
            except (Exception, asyncio.CancelledError):
                await self._cancel_batch_job(job.id, context=context, fallback_headers=create_headers)
                raise

            if last_job.failed_requests == 0:
                break

            logger.warning(
                "Mistral Batch API job completed with failed requests",
                job_id=last_job.id,
                failed_requests=last_job.failed_requests,
                retry_count=retry_count,
                max_failed_job_retries=max_failed_job_retries,
            )

        if last_job is None:
            raise EmbedderException("Mistral Batch API job was not created")
        if last_job.failed_requests > 0:
            raise EmbedderException(
                f"Mistral Batch API job failed after retries: {last_job.failed_requests} failed requests"
            )

        output_file = _optional_str(last_job.output_file)
        if output_file is None:
            raise EmbedderException(f"Mistral Batch API job finished without output: status={last_job.status}")

        return MistralBatchEmbeddingResult(
            job_id=last_job.id,
            status=str(last_job.status),
            total_requests=last_job.total_requests,
            completed_requests=last_job.completed_requests,
            succeeded_requests=last_job.succeeded_requests,
            failed_requests=last_job.failed_requests,
            output_file=output_file,
            error_file=_optional_str(last_job.error_file),
        )

    def _remaining_timeout_hours(self, *, deadline: float, timeout_hours: int) -> int:
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            raise EmbedderException(f"Mistral Batch API job timed out after {timeout_hours} hours")

        return max(1, math.ceil(remaining_seconds / (60 * 60)))

    async def _cancel_batch_job(self, job_id: str, *, context: _CallContext, fallback_headers: dict[str, str]) -> None:
        # Bounded and never raising (except on a new cancellation), so the caller's
        # original error is what propagates.
        try:
            async with asyncio.timeout(_BATCH_API_CANCEL_TIMEOUT_SECONDS):
                try:
                    async with asyncio.timeout(_BATCH_API_CANCEL_HEADERS_TIMEOUT_SECONDS):
                        http_headers = await resolve_mistral_http_headers(self.headers, context)
                except Exception as e:
                    # The headers provider may be what failed the job, by failing or by hanging: cancel
                    # with the headers that created it rather than leave it running until its timeout.
                    logger.warning("Cancelling with the batch job's creation headers", job_id=job_id, error=repr(e))
                    http_headers = fallback_headers
                job = await self.client.batch.jobs.cancel_async(job_id=job_id, http_headers=http_headers)
        except Exception as e:
            logger.warning("Failed to cancel Mistral Batch API job", job_id=job_id, error=repr(e))
            return
        logger.info("Cancelled Mistral Batch API job", job_id=job_id, status=str(job.status))

    async def _wait_for_batch_job(
        self,
        job: BatchJob,
        *,
        deadline: float,
        timeout_hours: int,
        poll_interval_seconds: float,
        context: _CallContext,
    ) -> BatchJob:
        current_job = job

        while str(current_job.status) in _RUNNING_BATCH_JOB_STATUSES:
            remaining_seconds = deadline - time.monotonic()
            if remaining_seconds <= 0:
                raise EmbedderException(f"Mistral Batch API job timed out after {timeout_hours} hours: {job.id}")

            await asyncio.sleep(min(poll_interval_seconds, remaining_seconds))
            current_job = await self.client.batch.jobs.get_async(
                job_id=job.id,
                http_headers=await resolve_mistral_http_headers(self.headers, context),
            )

        return current_job

    async def _attempt_embeddings(
        self, api_kwargs: dict[str, Any], context: _CallContext
    ) -> EmbeddingResponse | Exception:
        """One embeddings request, in its slot of the request semaphore when there is one.

        The request's own failure is returned, for the retry loop to classify. The context's headers
        are resolved first, outside that: a failure there, such as a token exchange that cannot
        succeed, propagates unchanged. They are resolved for each attempt, once it may send, since a
        token resolved before a retry's backoff or the semaphore's queue could expire first.
        """
        async with self._request_semaphore or contextlib.nullcontext():
            http_headers = await resolve_mistral_http_headers(self.headers, context)
            try:
                with self.instrumentation.single_call_latency_histogram.measure():
                    return await self.client.embeddings.create_async(**api_kwargs, http_headers=http_headers)
            except Exception as exc:
                return exc

    async def _embed_batch(
        self,
        inputs: list[str],
        context: _CallContext = RetrievalContext(),
    ) -> EmbeddingResult:
        """Embed a single batch of inputs with retry logic.

        Args:
            inputs: List of input strings (already split to fit within limits).
            context: Optional retrieval context carrying per-request overrides.

        Returns:
            EmbeddingResult with embeddings and total token count.

        Raises:
            EmbedderException: If the embedding fails after all retries.
        """
        api_kwargs: dict[str, Any] = {
            "model": self.model_name,
            "inputs": inputs,
        }
        if self.output_dimension is not None:
            api_kwargs["output_dimension"] = self.output_dimension

        last_exception: Exception | None = None

        for attempt in range(self.max_retry + 1):
            outcome = await self._attempt_embeddings(api_kwargs, context)
            if not isinstance(outcome, Exception):
                total_tokens = outcome.usage.total_tokens or 0
                self.instrumentation.input_tokens_counter.add(
                    total_tokens,
                    attributes={"embedder_name": self.__class__.__name__},
                )
                return EmbeddingResult(
                    embeddings=[chunk.embedding or [] for chunk in outcome.data],
                    total_tokens=total_tokens,
                )

            last_exception = outcome
            if self._is_unrecoverable_error(outcome):
                raise EmbedderException(f"Mistral embedding failed: {outcome}") from outcome

            if attempt < self.max_retry:
                base_time = 2**attempt
                jitter = random.uniform(0, base_time * 0.5)
                backoff_time = base_time + jitter
                logger.debug(
                    "Retrying",
                    attempt=attempt + 1,
                    backoff_seconds=backoff_time,
                )
                await asyncio.sleep(backoff_time)

        raise EmbedderException(f"Mistral embedding failed: {last_exception}") from last_exception

    @override
    async def embed_query(self, text: str, context: RetrievalContext = RetrievalContext()) -> list[float]:
        """Embed a single query string, bypassing the accumulation buffer.

        Overrides the base Embedder.embed_query() whose default implementation
        calls embed(), which here goes through the accumulation buffer.
        Query embeddings are latency-sensitive (the user is waiting for search
        results), so we skip the buffer and call the API directly instead of
        waiting for the flush deadline.
        """
        result = await self._embed(
            texts=[text],
            execution_mode=_EmbeddingExecutionMode.IMMEDIATE,
            context=context,
        )
        return result.embeddings[0]

    @override
    async def embed(
        self,
        texts: list[str],
        context: _CallContext = RetrievalContext(),
    ) -> EmbeddingResult:
        return await self._embed(texts=texts, execution_mode=_EmbeddingExecutionMode.QUEUED, context=context)

    async def _embed(
        self,
        texts: list[str],
        execution_mode: _EmbeddingExecutionMode,
        context: _CallContext = RetrievalContext(),
    ) -> EmbeddingResult:
        """Embed a list of strings.

        Inputs are split into batches based on token and input-count limits.

        In QUEUED mode (default), full batches are executed immediately and the
        last (potentially partial) batch is added to an internal buffer, flushed
        when the token/input-count limit is reached or a configurable deadline
        expires (``batch_flush_delay``).

        In IMMEDIATE mode, all batches are executed directly without buffering.

        Returns:
            EmbeddingResult with embeddings and total token count.

        Raises:
            EmbedderException: If the embedding or related processing fails
        """
        if not texts:
            return EmbeddingResult(embeddings=[], total_tokens=0)

        with self.instrumentation.call_latency_histogram.measure():
            if execution_mode == _EmbeddingExecutionMode.IMMEDIATE:
                return await self._embed_immediate(texts, context)

            batches, batch_token_counts = self._split_inputs(inputs=texts)

            # Execute full batches immediately — they are at capacity
            immediate_coros = [self._embed_batch(inputs=batch, context=context) for batch in batches[:-1]]

            # Buffer the last (potentially partial) batch
            loop = asyncio.get_running_loop()
            last_entry = _PendingEmbeddingRequest(
                texts=batches[-1],
                token_count=batch_token_counts[-1],
                future=loop.create_future(),
                context=context,
            )
            await self._accumulator.enqueue(last_entry)

            all_results = await asyncio.gather(*immediate_coros, last_entry.future)

        embeddings = [emb for result in all_results for emb in result.embeddings]
        return EmbeddingResult(embeddings=embeddings, total_tokens=sum(batch_token_counts))

    async def _embed_immediate(
        self,
        texts: list[str],
        context: _CallContext,
    ) -> EmbeddingResult:
        """Embed inputs directly, bypassing the tokenizer.

        The immediate path serves ``embed_query`` — a latency-sensitive single
        short query — so it skips ``_split_inputs`` (which tokenizes every input
        to batch by token budget and fast-fail oversized inputs). Inputs are
        batched by input-count limit only; the API enforces per-input and
        per-request token limits, and reports the real token count.
        """
        batches = [
            texts[start : start + self.max_inputs_per_request]
            for start in range(0, len(texts), self.max_inputs_per_request)
        ]
        all_results = await asyncio.gather(*(self._embed_batch(inputs=batch, context=context) for batch in batches))
        embeddings = [emb for result in all_results for emb in result.embeddings]
        total_tokens = sum(result.total_tokens for result in all_results)
        return EmbeddingResult(embeddings=embeddings, total_tokens=total_tokens)
