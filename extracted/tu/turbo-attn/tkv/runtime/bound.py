# SPDX-License-Identifier: Apache-2.0
"""A step's kernel launches as a native handle.

The attention and store code decides a step once (kernels, split counts, strides, pointers) and
then only launches. :func:`bind` runs that code with the launches held back and returns them as a
:class:`BoundStep`: a list a native runner submits by calling the C function at
:func:`run_address` with the handle's address and its stream.

What a handle fixes, the caller must hold still: the tensors the step was bound over, and every
decision Python made from step values. Lengths reach the kernels through tensors, so a handle
serves every length of its :func:`length_bucket`.
"""

from __future__ import annotations

import gc
import threading
import weakref
from collections.abc import Callable
from contextlib import contextmanager
from typing import Any

import torch
from torch.utils._python_dispatch import TorchDispatchMode

from tkv.runtime.bound_plan import SCRATCH_ALIGN, LayerShape, rows_scratch_bytes
from tkv.runtime.memory_plan_transients import decode_partials_worst_cell

_OPEN = threading.local()
_BIND_STREAMS: dict[int, torch.cuda.Stream] = {}

_EMPTY_OPS = frozenset(
    {
        torch.ops.aten.empty.memory_format,
        torch.ops.aten.empty_like.default,
        torch.ops.aten.empty_strided.default,
        torch.ops.aten.new_empty.default,
    }
)


class BindRefused(RuntimeError):
    "The step does work a handle cannot hold."


def binding() -> bool:
    "Whether a step is being bound on this thread: its buffers come from the caller's scratch."
    return getattr(_OPEN, "bind", False)


def partials() -> int | None:
    "The fp32 partials the scratch of the step being bound was stated for. None: what is reserved."
    return getattr(_OPEN, "partials", None)


@contextmanager
def stated_for(partials: int | None):
    "Bind the steps within for ``partials`` fp32 values, whatever the process has reserved by then."
    before, _OPEN.partials = getattr(_OPEN, "partials", None), partials
    try:
        yield
    finally:
        _OPEN.partials = before


def _host():
    from tkv.kernels import devmod as _devmod

    return _devmod.launch_host().bound


def run_address() -> int:
    """Address of ``int tkv_bound_run(void* bound, cudaStream_t stream, char* err, size_t err_len)``."""
    return int(_host().RUN_ADDRESS)


def run_step_address() -> int:
    """Address of ``int tkv_bound_run_step(void* bound, const void* step, cudaStream_t stream,
    char* err, size_t err_len)`` for ``BoundSlot`` / ``step_bound`` C++ dispatch."""
    return int(_host().RUN_STEP_ADDRESS)


def run_at_address() -> int:
    """Address of ``int tkv_bound_run_at(void* bound, int64_t seq, int64_t row, cudaStream_t stream,
    char* err, size_t err_len)``, for a handle of :func:`bind_range`."""
    return int(_host().RUN_AT_ADDRESS)


def length_bucket(max_seq_len: int, kind: str) -> int:
    """The length to bind a step of ``kind`` at so that the handle serves ``max_seq_len``.

    It is the length a captured graph of that step takes its kernels and split counts at. A store
    reads no length.
    """
    if kind == "store":
        return 0
    if kind not in ("decode", "verify"):
        raise ValueError(f"no bound step of kind {kind!r}")
    from tkv.runtime._autotune_dispatch import representative_capture_seq_len

    return representative_capture_seq_len(int(max_seq_len))


def step_scratch_bytes(core: Any, kv_cache: torch.Tensor, batch: int, block_m: int = 1) -> int:
    """Scratch that covers ``core``'s layer in any step of up to ``batch`` sequences of up to
    ``block_m`` rows, at the most splits any table may pick for it: one may be measured later.
    """
    attend = core._decode_attend
    return rows_scratch_bytes(
        LayerShape(core._num_heads, core._num_kv_heads, core._d_pad),
        batch,
        block_m,
        decode=[
            decode_partials_worst_cell(int(batch)),
            *attend.capture_splits(kv_cache, int(batch)),
        ],
        verify=attend.verify_splits(int(batch)),
    )


def _tensors(tree: Any) -> list[torch.Tensor]:
    return [t for t in torch.utils._pytree.tree_leaves(tree) if isinstance(t, torch.Tensor)]


class _ScratchAllocations(TorchDispatchMode):
    """Give a step's uninitialised card buffers out of ``buffer``, or measure them when it is None.

    An op that makes any other new card tensor would leave the handle pointing at memory the
    allocator takes back, so it is refused.
    """

    def __init__(
        self,
        buffer: torch.Tensor | None,
        places: list[int] | None = None,
        *,
        retain_unknown: bool = False,
    ) -> None:
        super().__init__()
        self.buffer = buffer
        #: Where each buffer starts and, last, where they end: those of the longest step that takes the
        #: same kernels, so that no address depends on how many rows a shorter one has.
        self.places = places
        self.retain_unknown = retain_unknown
        self.starts: list[int] = []
        self.used = 0
        self._given: list = []
        self.retained: list[Any] = []

    def alive(self) -> list[str]:
        "Shapes of the buffers handed out that something still holds."
        return [str(what) for ref, what in self._given if ref() is not None]

    def _place(self, func, args, kwargs, device: torch.device) -> torch.Tensor:
        shape = func(*args, **{**kwargs, "device": torch.device("meta"), "pin_memory": None})
        size = shape.untyped_storage().nbytes()
        start, index = self.used, len(self.starts)
        next_used = self.used + (size + SCRATCH_ALIGN - 1) // SCRATCH_ALIGN * SCRATCH_ALIGN
        if self.places is not None:
            if index + 1 >= len(self.places):
                raise BindRefused(
                    "a shorter step of the same kernels allocates buffers a longer one does not"
                )
            start, next_used = self.places[index], self.places[index + 1]
            if start + size > next_used:
                raise BindRefused("a buffer of a shorter step is larger than the longer step's")
        if self.buffer is None:
            self.used = next_used
            self.starts.append(start)
            return func(*args, **kwargs)
        if next_used > self.buffer.numel():
            if self.retain_unknown:
                out = func(*args, **kwargs)
                self.retained.append(out.untyped_storage())
                return out
            raise BindRefused(
                f"the step needs more than the {self.buffer.numel()} scratch bytes it was given"
            )
        self.used = next_used
        self.starts.append(start)
        offset = self.buffer.storage_offset() + start
        out = torch.empty(0, dtype=shape.dtype, device=device)
        out.set_(
            self.buffer.untyped_storage(), offset // shape.itemsize, shape.shape, shape.stride()
        )
        self._given.append((weakref.ref(out), f"{tuple(shape.shape)} {shape.dtype}"))
        return out

    def __torch_dispatch__(self, func, types, args=(), kwargs=None):
        kwargs = dict(kwargs or {})
        if func in _EMPTY_OPS:
            device = kwargs.get("device")
            if device is None and func not in (
                torch.ops.aten.empty.memory_format,
                torch.ops.aten.empty_strided.default,
            ):
                device = args[0].device
            device = torch.device(device or "cpu")
            if device.type == "cuda":
                return self._place(func, args, kwargs, device)
            return func(*args, **kwargs)
        out = func(*args, **kwargs)
        held = {t.untyped_storage()._cdata for t in _tensors((args, kwargs))}
        for t in _tensors(out):
            if t.is_cuda and t.untyped_storage()._cdata not in held:
                if self.retain_unknown:
                    self.retained.append(t.untyped_storage())
                    held.add(t.untyped_storage()._cdata)
                else:
                    raise BindRefused(f"the step makes a new card tensor of its own with {func}")
        return out


@contextmanager
def _bind_stream(device: torch.device):
    index = device.index if device.index is not None else torch.cuda.current_device()
    stream = _BIND_STREAMS.get(index)
    if stream is None:
        stream = _BIND_STREAMS[index] = torch.cuda.Stream(device=index)
    with torch.cuda.stream(stream):
        yield


def _held_back(
    step: Callable[[], Any],
    device: torch.device,
    buffer: torch.Tensor | None,
    places: list[int] | None = None,
    *,
    capture_graph: bool = False,
):
    host = _host()
    allocations = _ScratchAllocations(buffer, places, retain_unknown=capture_graph)
    with _bind_stream(device):
        host.begin(buffer is None, capture_graph)
        _OPEN.bind = True
        try:
            with torch.no_grad(), allocations:
                step()
        except BaseException:
            host.end(True)
            raise
        finally:
            _OPEN.bind = False
        return host.end(False), allocations


def scratch_bytes(step: Callable[[], Any], device: torch.device | str) -> int:
    "Bytes of scratch ``step`` allocates; nothing is launched."
    return _held_back(step, torch.device(device), None)[1].used


class BoundStep:
    "The launches of one step, held for a native runner."

    def __init__(self, handle, scratch: torch.Tensor, keep: tuple) -> None:
        self._handle = handle
        self._scratch = scratch
        self._keep = keep

    @property
    def address(self) -> int:
        "The ``void* bound`` of :func:`run_address`; valid while this object lives."
        return int(self._handle.address)

    def launches(self) -> list[dict]:
        "Each launch's module, role, grid, block, shared memory and argument bytes."
        return self._handle.describe()

    def run(self) -> None:
        "Submit on torch's current stream."
        self._handle.run()


class BoundSlot:
    "Host-side indirection slot pointing to the active :class:`BoundStep` for :func:`run_step_address`."

    def __init__(self, initial: BoundStep | None = None) -> None:
        self._native = _host().BoundSlot()
        self._active: BoundStep | None = None
        if initial is not None:
            self.set(initial)

    @property
    def address(self) -> int:
        return int(self._native.address)

    def set(self, step: BoundStep) -> None:
        self._active = step
        self._native.set(step._handle)

    def clear(self) -> None:
        self._active = None
        self._native.clear()


def bind(
    step: Callable[[], Any],
    *,
    scratch: torch.Tensor,
    keep: tuple = (),
    capture_graph: bool = False,
    _places: list[int] | None = None,
) -> BoundStep:
    """Run ``step`` with its launches held back, over ``scratch`` (contiguous uint8, on the card).

    ``step`` must have run once before: a kernel or a table it builds on first use cannot be built
    here. ``keep`` holds tensors the launches read that nothing else keeps alive. Raises when part
    of the step would not be in the handle. When ``capture_graph`` is True, captures all CUDA
    graph nodes on the bind stream (Triton, ATen, cuBLAS, memcpy, memset, and tkv launches) so
    non-`_tkv_launch.h` families (KDA, MLA, QSA) run through the same native ``BoundStep`` handle.
    """
    if scratch.dtype != torch.uint8 or not scratch.is_contiguous() or not scratch.is_cuda:
        raise ValueError("scratch must be a contiguous uint8 tensor on the card")
    if scratch.numel() and scratch.data_ptr() % SCRATCH_ALIGN:
        raise ValueError(f"scratch must start on a {SCRATCH_ALIGN}-byte boundary")
    storage = scratch.untyped_storage()
    before = torch._C._storage_Use_Count(storage._cdata)
    handle, allocations = _held_back(
        step, scratch.device, scratch, _places, capture_graph=capture_graph
    )
    if torch._C._storage_Use_Count(storage._cdata) > before:
        gc.collect()  # a buffer held only by a reference cycle is not kept
    if torch._C._storage_Use_Count(storage._cdata) > before:
        raise BindRefused(
            "the step kept a buffer it allocated while binding; the next step would find it "
            f"overwritten. Allocate it before binding. Still held: {allocations.alive() or 'a view'}"
        )
    retained = tuple(allocations.retained)
    bound = BoundStep(handle, scratch, (step, *keep, *retained))
    bound.places = [*allocations.starts, allocations.used]
    return bound


class BoundRows:
    "The launches of a step of any row count up to ``rows``, for :func:`run_rows_address`."

    def __init__(self, spans: list, rows: int, scratch: torch.Tensor, keep: tuple) -> None:
        "``spans``: the first and last row count of each, its launches, and its buffers' places."
        self._handle = _host().AnyRows([span for _, _, span, _ in spans])
        self._spans = spans
        self._scratch = scratch
        #: The most flags one set of kernels changes over its rows, of :data:`MAX_FLAG_CUTS`.
        self.flag_cuts = 0
        self.rows = rows
        self._keep = keep

    @property
    def address(self) -> int:
        "The ``void* any`` of :func:`run_rows_address`; valid while this object lives."
        return int(self._handle.address)

    def difference(self, step_of: Callable[[int], Any], rows: int) -> str:
        "What the launches held for ``rows`` rows do that ``step_of(rows)`` does not, or nothing."
        span, places = next((s, at) for lo, hi, s, at in self._spans if lo <= rows <= hi)
        span.fit(rows)
        truth = bind(lambda: step_of(rows), scratch=self._scratch, _places=places)
        return _host().difference(span.bound, truth._handle)


def run_rows_address() -> int:
    """Address of ``int tkv_bound_run_rows(void* any, int64_t rows, cudaStream_t stream, char* err,
    size_t err_len)``, for a handle of :func:`bind_rows`."""
    return int(_host().RUN_ROWS_ADDRESS)


#: Flags a step may change over the rows one set of kernels serves. A step that needs more cuts does not
#: follow its rows at all.
MAX_FLAG_CUTS = 4


class _Unfit(BindRefused):
    "The launches of a span do not follow its rows; fewer rows may."


def _span_starts(kernels: Callable[[int], Any], rows: int) -> list[int]:
    """The row counts up to ``rows`` where ``kernels`` begins to give another answer, 1 among them.

    A kernel's row ceiling is a power of two, so each is asked for with the count behind it. Between two
    of them the kernels may change more than once, where a choice follows the outputs of a card's SMs:
    the search goes on from each change it finds."""
    counts = {1, rows}
    for k in range(rows.bit_length()):
        counts |= {n for n in (1 << k, (1 << k) + 1) if n <= rows}
    counts, starts = sorted(counts), [1]
    for a, end in zip(counts, counts[1:], strict=False):
        while kernels(a) != kernels(end):
            b = end
            while b - a > 1:
                mid = (a + b) // 2
                a, b = (mid, b) if kernels(mid) == kernels(a) else (a, mid)
            starts.append(b)
            a = b
    return starts


def bind_rows(
    step_of: Callable[[int], Any], rows: int, *, scratch: torch.Tensor, keep: tuple = ()
) -> BoundRows:
    """Bind a step whose launches depend on its row count alone, for every count up to ``rows``.

    ``step_of(n)`` runs the step over the first ``n`` rows of fixed buffers. The counts fall into
    spans of the same kernels and flags and as many buffers. In each, an argument is linear in the
    rows and a grid axis is their share of a block, both learned from a few counts and held to
    others; a step that does anything else is refused. A span's buffers lie where its longest step
    has them: steps of other kernels may take other buffers, or none.
    """
    # By row count, with every buffer where that step alone would put it: only for its kernels.
    free: dict[int, BoundStep] = {}

    def alone(n: int) -> BoundStep:
        if n not in free:
            free[n] = bind(lambda: step_of(n), scratch=scratch)
        return free[n]

    def kernels(n: int) -> tuple:
        step = alone(n)
        of = [(x["module"], x["role"], x["how"], x["block"], x["smem"]) for x in step.launches()]
        return of, len(step.places)

    starts = _span_starts(kernels, rows)

    def learned(lo: int, hi: int):
        places = alone(hi).places
        known = {n for n in free if lo <= n <= hi}
        return lo, hi, _learn_span(step_of, lo, hi, known, places, scratch), places

    def longest(lo: int, hi: int) -> tuple:
        """The most rows from ``lo`` that one span holds, where ``hi`` are too many: a launch may change a
        flag and keep its kernel."""
        held, fits, over = learned(lo, lo), lo, hi
        while over - fits > 1:
            # The counts already bound first: a ceiling most often lies between two of them.
            between = sorted(n for n in free if fits < n < over)
            mid = between[len(between) // 2] if between else (fits + over) // 2
            try:
                held, fits = learned(lo, mid), mid
            except _Unfit:
                over = mid
        return held

    spans, most = [], 0
    for lo, hi in zip(starts, [s - 1 for s in starts[1:]] + [rows], strict=True):
        cuts = 0
        while lo <= hi:
            try:
                span = learned(lo, hi)
            except _Unfit:
                cuts += 1
                if cuts > MAX_FLAG_CUTS:
                    raise
                span = longest(lo, hi)
            spans.append(span)
            lo = span[1] + 1
        most = max(most, cuts)
    held = BoundRows(spans, rows, scratch, (step_of, *keep))
    held.flag_cuts = most
    return held


#: The most row counts a span is learned from before it is refused.
MAX_LEARNED = 40


def _learn_span(
    step_of: Callable[[int], Any],
    lo: int,
    hi: int,
    known: set[int],
    places: list[int],
    scratch: torch.Tensor,
):
    """The launches of ``lo`` to ``hi`` rows, which take the same kernels, over buffers at ``places``.

    ``known``: row counts whose kernels were looked at, the first to learn from. A formula that the
    counts seen do not tell from another is never taken: the host asks for the count that does
    (``_tkv_row_shares.h``), and where ``MAX_LEARNED`` counts leave two, the span is refused."""
    host, held = _host(), {}

    def fresh(n: int):
        return bind(lambda: step_of(n), scratch=scratch, _places=places)._handle

    def at(n: int):
        if n not in held:
            held[n] = fresh(n)
        return held[n]

    seen = sorted({lo, hi, *(n for n in known if lo <= n <= hi)})
    while True:
        # learn_rows takes the last handle as its mutable template (span.fit mutates it in
        # place), so bind a fresh copy at `hi` and keep `at(hi)` untouched as ground truth.
        target = fresh(hi)
        handles = [(n, target if n == hi else at(n)) for n in seen]
        try:
            span = host.learn_rows(handles)
        except RuntimeError as why:
            raise _Unfit(str(why)) from why
        if span.ask:
            if span.ask in seen or len(seen) >= MAX_LEARNED:
                raise _Unfit(f"{len(seen)} row counts up to {hi} leave more than one formula")
            seen = sorted({*seen, span.ask})
            continue
        # A step may be none of the formulas the host knows: held to counts in a row as well.
        checks = set(range((lo + hi) // 2, (lo + hi) // 2 + 4))
        for q in span.steps:
            block = hi // q * q
            checks |= {block - 1, block, block + 1, block // 2, block // 2 + 1}
        bad = None
        for n in sorted(n for n in checks | set(seen) if lo <= n <= hi):
            span.fit(n)
            if why := host.difference(span.bound, at(n)):
                bad = (n, why)
                break
        if bad is None:
            return span
        n, why = bad
        if n in seen or len(seen) >= MAX_LEARNED:
            raise _Unfit(f"a step of {n} rows does not follow from one of {hi}: {why}")
        seen = sorted({*seen, n})


def bind_range(
    step_at: Callable[[int, int], Any],
    *,
    scratch: torch.Tensor,
    farthest: tuple[int, int] = (2, 3),
    keep: tuple = (),
) -> BoundStep:
    """Bind a step over part of a batch so that it runs wherever that part starts.

    ``step_at(seq, row)`` runs the step over the sequences from ``seq`` on, whose query rows start at
    ``row``. It is bound at the batch's start, one sequence and one row further on, which show the
    addresses that move, and at the ``farthest`` start, which holds them to it. A step in which anything
    else moves is refused.
    """
    base = bind(lambda: step_at(0, 0), scratch=scratch, keep=(step_at, *keep))
    others = [
        bind(lambda at=at: step_at(*at), scratch=scratch) for at in ((1, 0), (0, 1), farthest)
    ]
    _host().learn_moves(base._handle, *(o._handle for o in others), *farthest)
    return base


class PageLists:
    """The page list and decode work lists every attention layer of one step shape reads.

    One launch writes them at the start of the step, so they are a step of their own, ahead of the
    layers: bind it with :meth:`bind`, and each layer inside :meth:`written`. ``step`` is any layer
    of the shape; the work lists are the ones it asks for, laid in ``buffer``
    (:func:`~tkv.runtime.bound_plan.work_list_bytes`). A layer that walks other split counts builds
    its own list in its own launches.

    For a step over part of a batch (:func:`bind_range`), pass the view of the part to
    :meth:`bind_range` and :meth:`written`: every view shares this one's list buffers.
    """

    def __init__(
        self,
        step: Callable[[], Any],
        attn_metadata: Any,
        batch: int,
        page_size: int,
        buffer: torch.Tensor,
    ) -> None:
        from tkv.runtime.decode_plan import plan_rows, take_step_plans

        self.metadata, self.batch, self.page_size = attn_metadata, int(batch), int(page_size)
        device = attn_metadata._tq_indptr.device
        take_step_plans()
        with self._stamp(None):
            try:
                _held_back(step, device, None)
            finally:
                asked = take_step_plans()
        if len(asked) > 1:
            raise BindRefused(
                f"one layer walks work lists of several split counts: {sorted(asked)}"
            )
        self.plans = {}
        for ns in asked:
            need = 16 * plan_rows(self.batch, ns)
            if need > buffer.numel():
                raise BindRefused(f"the work list takes {need} bytes, not {buffer.numel()}")
            self.plans[ns] = buffer[:need].view(torch.int32).view(-1, 4)

    @contextmanager
    def _stamp(self, value: str | None, metadata: Any = None):
        m = self.metadata if metadata is None else metadata
        before = getattr(m, "_tq_pgmeta_done", None)
        m._tq_pgmeta_done = value
        try:
            yield
        finally:
            m._tq_pgmeta_done = before

    def _write(self, metadata: Any = None) -> None:
        from tkv.kernels.page_metadata import compute_page_metadata_cuda

        m = self.metadata if metadata is None else metadata
        (ns, plan) = next(iter(self.plans.items()), (0, None))
        compute_page_metadata_cuda(
            m.seq_lens,
            m.block_table,
            m._tq_indptr,
            m._tq_indices,
            m._tq_lpl,
            self.batch,
            self.page_size,
            plan=plan,
            plan_splits=ns,
        )

    def _no_scratch(self) -> torch.Tensor:
        return torch.empty(0, dtype=torch.uint8, device=self.metadata._tq_indptr.device)

    def bind(self) -> BoundStep:
        "The launch that writes the lists."
        return bind(self._write, scratch=self._no_scratch(), keep=(self,))

    def bind_range(self, view_at: Callable[[int, int], Any]) -> BoundStep:
        "The launch that writes the lists of the part ``view_at(seq, row)`` views."
        return bind_range(
            lambda seq, row: self._write(view_at(seq, row)),
            scratch=self._no_scratch(),
            keep=(self,),
        )

    @contextmanager
    def written(self, metadata: Any = None):
        "Bind or size a layer that finds the step's lists already written."
        from tkv.runtime.decode_plan import adopt_step_plans, take_step_plans

        m = self.metadata if metadata is None else metadata
        with self._stamp("capture", m):
            adopt_step_plans(m, self.batch, self.page_size, self.plans)
            try:
                yield
            finally:
                take_step_plans()


from tkv.kernels.cuda.prefill.split_scratch import register_bound_hooks  # noqa: E402

register_bound_hooks(binding, partials)
