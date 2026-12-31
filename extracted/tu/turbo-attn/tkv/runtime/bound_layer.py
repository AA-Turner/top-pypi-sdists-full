# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""A whole attention layer bound at boot: every step it can meet, launched from C++ by host lengths.

:class:`StepBinder` holds what the layers of one step share: its metadata tensors at fixed addresses,
its scratch and its page lists. :meth:`StepBinder.layer` binds one layer over fixed operands. The
runner then calls :func:`run_layer_address` with the layer's address and a ``TkvStep``
(``_tkv_layer.h``): lengths in, launches out. A step nothing was bound for is refused there by name.
"""

from __future__ import annotations

import contextlib
import copy
import ctypes
import dataclasses
import functools
import operator
from collections.abc import Sequence
from typing import Any

import torch

from tkv.core import codec_table_revision
from tkv.kernels.verify_shape import MIXED_VERIFY_MAX_WIDTH, pick_num_seqs
from tkv.rel_bias import RelBias, rel_bias_form
from tkv.runtime import bound, bound_stored
from tkv.runtime._decode_rows import decode_rows_of, rows_stand_apart
from tkv.runtime.bound_plan import (
    Bounds,
    LayerShape,
    aligned,
    prefill_bytes,
    prefill_reads_stored_keys,
    tables_bytes,
    turned_bytes,
    verify_on_prefill_bytes,
)
from tkv.runtime.core_features import score_mod_kwargs
from tkv.runtime.verify_pad import _STEP_STAMPS


def _host():
    from tkv.kernels import devmod as _devmod

    return _devmod.launch_host().layer


def run_lists_address() -> int:
    """Address of ``int tkv_lists_run(void* lists, const TkvStep*, cudaStream_t, char* err, size_t)``."""
    return int(_host().RUN_LISTS)


def run_layer_address() -> int:
    """Address of ``int tkv_layer_run(void* layer, const TkvStep*, cudaStream_t, char* err, size_t)``."""
    return int(_host().RUN_LAYER)


def identity_address() -> int:
    """Address of ``int tkv_layer_identity(void* layer, const TkvStep*, uint64_t* id, char* err,
    size_t)``: two steps with the same id are one graph with other arguments."""
    return int(_host().IDENTITY)


@functools.cache
def _identity() -> Any:
    kind = ctypes.CFUNCTYPE(
        ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint64),
        ctypes.c_char_p, ctypes.c_size_t,
    )  # fmt: skip
    return kind(identity_address())


class StepLengths:
    """The ``TkvStep`` of a step (``_tkv_layer.h``), at one address for every step of up to ``seqs``
    sequences."""

    class _Step(ctypes.Structure):
        _fields_ = [
            ("size", ctypes.c_uint64),
            ("q_lens", ctypes.POINTER(ctypes.c_int64)),
            ("kv_lens", ctypes.POINTER(ctypes.c_int64)),
            ("seqs", ctypes.c_int64),
            ("verify_seqs", ctypes.c_int64),
            ("capturing", ctypes.c_int64),
        ]

    def __init__(self, seqs: int) -> None:
        self._most = int(seqs)
        self._q, self._kv = ((ctypes.c_int64 * self._most)() for _ in range(2))
        self._step = self._Step(ctypes.sizeof(self._Step), self._q, self._kv, 0, 0, 0)

    @property
    def address(self) -> int:
        return ctypes.addressof(self._step)

    def set(
        self,
        q_lens: Sequence[int],
        kv_lens: Sequence[int],
        verify_seqs: int = 0,
        *,
        capturing: bool = False,
    ) -> None:
        """The rows each sequence brings, the keys it attends with them, and how many of the first
        sequences verify a draft. ``capturing``: the launches are recorded and replayed for others."""
        n = len(q_lens)
        if n > self._most or len(kv_lens) != n:
            raise ValueError(f"{n} row counts and {len(kv_lens)} lengths, for up to {self._most}")
        self._q[:n], self._kv[:n] = q_lens, kv_lens
        step = self._step
        step.seqs, step.verify_seqs, step.capturing = n, int(verify_seqs), int(capturing)


@contextlib.contextmanager
def _first_rows(core: Any, n: int):
    """The layer's per-token inputs (relative bias, sink) cut to a step of ``n`` rows."""
    impl = core._decode_attend._impl
    bias, sink = getattr(impl, "_rel_bias", None), getattr(impl, "_attn_sink", None)
    try:
        if bias is not None:
            impl._rel_bias = bias._replace(factors=bias.factors[:n])
        if sink is not None and sink.dim() == 2:
            impl._attn_sink = sink[:n]
        yield
    finally:
        if bias is not None:
            impl._rel_bias = bias
        if sink is not None:
            impl._attn_sink = sink


@contextlib.contextmanager
def _verifying(core: Any, width: int):
    """The layer told that a step's sequences bring ``width`` rows each, as an engine tells it before the step."""
    held = core._mtp_block_m
    core._mtp_block_m = width
    try:
        yield
    finally:
        core._mtp_block_m = held


def length_buckets(max_keys: int) -> list[tuple[int, int]]:
    """``(longest length, length to bind at)`` of every bucket of :func:`tkv.runtime.bound.length_bucket`
    up to ``max_keys``."""

    def at(n: int) -> int:
        return bound.length_bucket(n, "decode")

    out, lo = [], 1
    while lo <= max_keys:
        a, b = lo, max_keys
        while a < b:
            mid = (a + b + 1) // 2
            a, b = (mid, b) if at(mid) == at(lo) else (a, mid - 1)
        out.append((a, at(lo)))
        lo = a + 1
    return out


@dataclasses.dataclass(frozen=True)
class Operands:
    """One layer's tensors, for its longest step. ``out`` may not be ``q``."""

    q: torch.Tensor  # (rows, heads, head size) bf16
    k: torch.Tensor
    v: torch.Tensor
    out: torch.Tensor
    cache: torch.Tensor
    #: A score each row gives nothing, (rows, heads), and the bias of its scores by distance, with its
    #: factors for the longest step. None: whatever the layer's module carries.
    sink: torch.Tensor | None = None
    bias: RelBias | None = None


@contextlib.contextmanager
def _brought(core: Any, at: Operands):
    "The layer's module with the sink and the bias that come with the step's rows."
    impl = core._decode_attend._impl
    given = {"_attn_sink": at.sink, "_rel_bias": at.bias}
    if at.bias is not None and not core.route_spec.rel_bias_form:
        raise bound.BindRefused("the layer was built for scores without a bias")
    held = {name: getattr(impl, name, None) for name, new in given.items() if new is not None}
    try:
        for name in held:
            setattr(impl, name, given[name])
        yield
    finally:
        for name, before in held.items():
            setattr(impl, name, before)


class StepTables:
    """What every step over one page table writes first or reads: page lists, work lists, row offsets.

    It takes ``buffer``, raw card memory of :func:`~tkv.runtime.bound_plan.tables_bytes`, or its own.
    """

    def __init__(
        self, bounds: Bounds, pages: int, device: Any, buffer: torch.Tensor | None = None
    ) -> None:
        self.bounds, self.pages, size = bounds, int(pages), tables_bytes(bounds, int(pages))
        if buffer is None:
            buffer = torch.zeros(size, dtype=torch.uint8, device=device)
        if buffer.dtype != torch.uint8 or buffer.numel() < size:
            raise ValueError(f"the tables take {size} bytes, not {buffer.numel()} {buffer.dtype}")
        self._used, self._buffer = 0, buffer
        seqs = bounds.seqs
        self.indptr = self._ints(seqs + 1)
        self.indices = self._ints(seqs * self.pages)
        self.last_page = self._ints(seqs)
        self.starts = {m: self._ints(seqs + 1) for m in bounds.widths}
        self.work = buffer[self._used : size]
        self.fill()

    def _ints(self, n: int) -> torch.Tensor:
        start, self._used = self._used, self._used + aligned(4 * n)
        return self._buffer[start : start + 4 * n].view(torch.int32)

    def fill(self) -> None:
        "Write the row offsets, the part no step writes. Again, if the buffer was cleared."
        for width, held in self.starts.items():
            held.copy_(torch.arange(0, held.numel() * width, width, dtype=torch.int32))


class StepBinder:
    """The step every layer over one page table shares.

    ``meta`` is the step's metadata with its tensors at the addresses every step writes: ``seq_lens``,
    ``block_table``, ``slot_mapping``, ``query_start_loc`` and ``_tq_cu_seqlens_k_i32``, and for prefill
    steps ``cached_len`` and ``fresh_off`` (int32 per sequence: the keys before the chunk, and the
    chunk's first row less those keys). ``scratch`` is raw card memory of :meth:`scratch_bytes`, free
    between layers; leave it out to give each layer its own. ``tables`` may serve several binders of
    one page table. ``reserved`` are the fp32 partials and the bytes of decoded keys a prefill's
    launches are chosen for: by default what this process set aside.
    """

    def __init__(
        self,
        meta: Any,
        bounds: Bounds,
        *,
        page_size: int,
        scratch: torch.Tensor | None = None,
        tables: StepTables | None = None,
        reserved: tuple[int, int] | None = None,
    ) -> None:
        self.meta, self.bounds, self.page_size = meta, bounds, int(page_size)
        self.scratch, self.reserved = scratch, reserved
        self.buckets = length_buckets(bounds.keys)
        pages = int(meta.block_table.shape[1])
        self.tables = tables or StepTables(bounds, pages, meta.seq_lens.device)
        held = self.tables.bounds
        if self.tables.pages != pages or held.seqs < bounds.seqs:
            raise ValueError(f"tables of {held}, {self.tables.pages} pages, for {bounds}, {pages}")
        self._lists: dict[tuple[int, int, int], bound.PageLists] = {}
        # None: a step planned by its lengths, which reads no lists.
        self._handles: dict[tuple[int, int, int], Any] = {}
        self._choosers: dict[tuple, Any] = {}
        self._native = None

    @staticmethod
    def scratch_bytes(core: Any, cache: torch.Tensor, bounds: Bounds) -> int:
        "Scratch that any step of ``bounds`` through ``core``'s layer needs."
        shape = LayerShape(
            core._num_heads, core._num_kv_heads, core._d_pad, core._head_size != core._d_pad
        )
        whole = bound.step_scratch_bytes(core, cache, bounds.seqs, max(bounds.widths))
        attends = core._decode_attend
        routed = [
            (seqs, width)
            for seqs in bounds.batches
            for width in bounds.widths
            if width > 1 and attends.verify_routes_to_prefill(width, num_seqs=seqs)
        ]
        given = dict(
            sms=torch.cuda.get_device_properties(cache.device).multi_processor_count,
            ring_rows=0 if core._ring is None else int(core._ring.ring.w),
        )
        given["partials"], given["key_bytes"] = _reserved(cache.device)
        if routed:
            on_prefill = verify_on_prefill_bytes(
                shape,
                routed,
                bounds.keys,
                **given,
            )
            whole = max(whole, on_prefill)
        if not bounds.prefill:
            return whole
        fresh = bool(core._fresh_diagonal_eligible())
        if _by_bf16(core):
            native = prefill_bytes(shape, bounds.rows, bounds.seqs, bounds.keys, **given)
        else:
            native = bind_prefill(core, cache, bounds, fresh=fresh, own_rows=False).scratch_bytes
        return turned_bytes(shape, bounds.rows, fresh=fresh) + max(whole, int(native))

    @property
    def lists_address(self) -> int:
        "The ``void* lists`` of :func:`run_lists_address`: run once a step, before its layers."
        if self._native is None:
            self._native = _host().Lists([(*key, held) for key, held in self._handles.items()])
        return int(self._native.address)

    def _view(self, seqs: int, width: int, max_len: int, seq: int = 0) -> Any:
        """The metadata of ``seqs`` sequences of ``width`` rows each from sequence ``seq`` on."""
        view = copy.copy(self.meta)
        for stamp in _STEP_STAMPS:
            vars(view).pop(stamp, None)
        end = seq + seqs
        view.seq_lens = self.meta.seq_lens[seq:end]
        view.block_table = view._tq_block_table_i32 = self.meta.block_table[seq:end]
        view._tq_cu_seqlens_k_i32 = self.meta._tq_cu_seqlens_k_i32[seq : end + 1]
        view.slot_mapping = self.meta.slot_mapping[: seqs * width]
        ring = getattr(self.meta, "_tq_ring_dst", None)
        view._tq_ring_dst = None if ring is None else ring[: seqs * width]
        view.query_start_loc = self.tables.starts[width][: seqs + 1]
        view.max_query_len = view._tq_min_query_len = width
        view.max_seq_len, view.num_actual_tokens = max_len, seqs * width
        view._tq_query_lens = view._tq_seq_lens = view._tq_mixed_verify = None
        view._tq_bypass_safe = False
        tables = self.tables
        view._tq_indptr = tables.indptr[: seqs + 1]
        view._tq_indices = tables.indices[: seqs * tables.pages]
        view._tq_lpl = tables.last_page[:seqs]
        return view

    def _written(self, key: tuple[int, int, int], step, view):
        """The page lists of a step shape, bound by the first layer that asks for them."""
        if key not in self._lists:
            seqs, _, upto = key
            lists = _built(
                step, lambda: bound.PageLists(step, view, seqs, self.page_size, self.tables.work)
            )
            self._lists[key] = lists
            self._handles[key] = lists.bind()._handle
            self._native = None
        return self._lists[key].written(view)

    def layer(self, core: Any, at: Operands, *, scratch: torch.Tensor | None = None) -> BoundLayer:
        """Bind ``core``'s store, attention and rotations over ``at`` for every step of the bounds.

        ``scratch`` takes the place of the binder's own for this layer. The first layer of a process may
        have to run a step to build what is built on first use. It then writes over ``at`` and the
        cache's page 0, so bind before anything is served.
        """
        scratch = self.scratch if scratch is None else scratch
        with _brought(core, at), bound.stated_for(self.reserved and self.reserved[0]):
            return self._layer(core, at, scratch)

    def _layer(self, core: Any, at: Operands, scratch: torch.Tensor | None) -> BoundLayer:
        core._bind_cache_layout(at.cache)
        whole, planned = [], 0  # rows of the longest verify that is planned by its lengths
        for seqs in self.bounds.batches:
            for width in self.bounds.widths:
                attends = core._decode_attend
                prefills = width > 1 and attends.verify_routes_to_prefill(width, num_seqs=seqs)
                if prefills:
                    _reads_stored_keys(core)
                if prefills and _by_bf16(core):
                    planned = max(planned, seqs * width)
                    for upto, _ in self.buckets:
                        whole.append((seqs, width, upto, None))
                        if (seqs, width, upto) not in self._handles:
                            self._handles[seqs, width, upto], self._native = None, None
                    continue
                for upto, length in self.buckets:
                    if prefills:  # it decodes no key past the host's length
                        length = upto
                    n, view = seqs * width, self._view(seqs, width, length)

                    def step(n=n, view=view, width=width) -> None:
                        with _first_rows(core, n), _verifying(core, width):
                            core.forward(
                                at.q[:n], at.k[:n], at.v[:n], at.cache, view, at.out[:n], n
                            )

                    with self._written((seqs, width, upto), step, view):
                        handle = _built(step, lambda step=step: bound.bind(step, scratch=scratch))
                    whole.append((seqs, width, upto, handle))
        layer = BoundLayer(core, at.cache.device, at, whole)
        if self.bounds.prefill or planned:
            rows = self.bounds.rows if self.bounds.prefill else planned
            _Planned(self, core, at, scratch, rows).add_to(layer)
        return layer

    def store(
        self,
        core: Any,
        k: torch.Tensor,
        v: torch.Tensor,
        cache: torch.Tensor,
        *,
        scratch: torch.Tensor | None = None,
    ) -> BoundLayer:
        """Bind the store of ``core``'s layer alone, for a step whose rows nothing attends.

        ``k`` and ``v`` hold the longest step's rows, ``scratch`` up to
        :func:`~tkv.runtime.bound_plan.store_scratch_bytes`. Bind before anything is served, as :meth:`layer`.
        """
        core._bind_cache_layout(cache)
        meta, scratch = self.meta, self.scratch if scratch is None else scratch
        ring = getattr(meta, "_tq_ring_dst", None)

        def rows(n: int) -> None:
            core.compress_store(
                k[:n], v[:n], cache, meta.slot_mapping[:n],
                ring_dst=None if ring is None else ring[:n],
            )  # fmt: skip

        bound_rows = _bind_rows(rows, self.bounds.rows, scratch)
        layer = BoundLayer(core, cache.device, None, bound_rows)
        layer._keep += [k, v, cache, meta]
        return layer


def _arena(device: Any) -> tuple[Any, Any]:
    "The memory this process's launches pre-decode keys and sum parts in."
    from tkv.kernels.cuda.prefill import predec_scratch, split_scratch

    key = split_scratch.device_key(device)
    keys, partials = predec_scratch._ARENAS.get(key), split_scratch._ARENAS.get(key)
    return keys and keys.buf, partials and partials.o


class _MadeOver:
    """What the launches of ``core``'s layer hold addresses in or were chosen by, and may be replaced later:
    its codec with the tables in it, its ring, its projection and the process's arenas."""

    def __init__(self, core: Any, device: Any) -> None:
        self.core, self.device, self.codec, self.ring = core, device, core._ops, core._ring
        self.folded, self.arena = core._o_proj_folded, _arena(device)
        self.vq = (self.codec.vq_mode_k, self.codec.vq_mode_v)
        # A table that does not count its writes is refused, as nothing would tell that it was refitted.
        self.tables = [
            (name, t, codec_table_revision(t, name))
            for name, t in vars(self.codec).items()
            if isinstance(t, torch.Tensor)
        ]

    def holds(self, core: Any) -> bool:
        codec = self.codec
        if core is not self.core or core._ops is not codec or core._ring is not self.ring:
            return False
        if core._o_proj_folded is not self.folded or (codec.vq_mode_k, codec.vq_mode_v) != self.vq:
            return False
        for name, table, written in self.tables:
            if getattr(codec, name) is not table or table._version != written:
                return False
        return all(map(operator.is_, _arena(self.device), self.arena))


def _built(step, bind):
    "``bind()``, after one run of ``step`` where a table or buffer it needs is made on first use."
    try:
        return bind()
    except RuntimeError:  # a second refusal is the step's own
        step()
        return bind()


def _bind_rows(part, rows: int, scratch: torch.Tensor) -> bound.BoundRows:
    def ready() -> None:  # a store of few rows is another kernel, with buffers of its own
        for n in {rows, 1}:
            part(n)

    return _built(ready, lambda: bound.bind_rows(part, rows, scratch=scratch))


class BoundLayer:
    "Every step of one layer; ``address`` is the ``void* layer`` of :func:`run_layer_address`."

    def __init__(
        self, core: Any, device: Any, at: Operands | None, held: list | bound.BoundRows
    ) -> None:
        "``held``: the launches of whole decode and verify steps, or those of a store alone."
        self._keep: list[Any] = [core, at, held]
        self._over = _MadeOver(core, device)
        if isinstance(held, bound.BoundRows):
            self._native = _host().Layer(held._handle)
        else:
            self._native = _host().Layer([(s, w, upto, h and h._handle) for s, w, upto, h in held])

    @property
    def address(self) -> int:
        return int(self._native.address)

    def serves(self, core: Any) -> bool:
        """Whether these are still the launches of ``core``.

        They hold addresses in its codec's tables, its ring and this process's arenas, and values made from
        the tables. A codec installed or refitted, a ring attached, a projection folded or an arena
        reserved again since then leaves them reading what no longer holds.
        """
        return self._over.holds(core)

    def identity(self, step: StepLengths) -> int:
        "A number two steps share exactly when a graph that recorded one replays the other."
        found, err = ctypes.c_uint64(), ctypes.create_string_buffer(512)
        if _identity()(self.address, step.address, ctypes.byref(found), err, len(err)):
            raise RuntimeError(err.value.decode())
        if not found.value:
            raise RuntimeError("the layer was not bound for this step")
        return found.value


def _reads_stored_keys(core: Any) -> None:
    """Refuse a layer whose stored keys no native prefill reads."""
    if not prefill_reads_stored_keys(core._d_pad):
        raise bound.BindRefused(f"no native prefill reads stored keys at head dim {core._d_pad}")


def _by_bf16(core: Any) -> bool:
    "Whether the prefill over ``core``'s stored keys is the bf16 kernel, which the int8 one does not serve."
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import HEAD_DIMS

    return core._d_pad not in HEAD_DIMS


def _reserved(device: Any) -> tuple[int, int]:
    "The fp32 partials and the bytes of decoded keys this process set aside."
    from tkv.kernels.cuda.prefill import predec_scratch, split_scratch

    return split_scratch.reserved_partials(device), predec_scratch.predec_scratch_capacity(device)


def bind_prefill(
    core: Any,
    cache: torch.Tensor,
    bounds: Bounds,
    *,
    fresh: bool,
    own_rows: bool | str,
    reserved: tuple[int, int] | None = None,
):
    """The native planner of ``core``'s prefill and mixed steps, for the ``reserved`` partials and bytes
    of decoded keys, or what this process set aside.

    ``fresh``: a chunk is attended from its bf16 rows. ``own_rows``: decode and verify rows of a mixed
    step go to their own kernels, or ``"verify"`` rows alone.
    """
    from tkv.kernels.cuda.prefill import planned, split_scratch
    from tkv.kernels.cuda_compress_store import layout_of_cache

    _reads_stored_keys(core)
    attend, impl = core._prefill_attend, core._prefill_attend._impl
    attend._ensure_init(cache.device)
    attend._ensure_codec_tables(cache.device)
    mods = score_mod_kwargs(core, impl, cache.device)
    bias = mods.pop("rel_bias", None)
    sink = getattr(impl, "_attn_sink", None)
    window = core._sliding_window
    partials, key_bytes = reserved or (split_scratch.reserved_partials(cache.device), None)
    _, _, _, _, k_packed, v_packed = core.layout_offsets
    return planned.bind_prefill(
        kv_cache=cache,
        layout={
            "k_packed_off": 0,
            **layout_of_cache(cache, core._num_kv_heads, k_packed, v_packed),
        },
        k_centroids=attend._k_cent,
        v_centroids=attend._v_cent,
        k_bit_width=core._k_bw,
        v_bit_width=core._v_bw,
        num_q_heads=core._num_heads,
        num_kv_heads=core._num_kv_heads,
        head_dim=core._d_pad,
        bounds=planned.Bounds(bounds.rows, bounds.seqs, bounds.keys),
        partials=partials,
        key_bytes=key_bytes,
        vq_mode_k=attend._vq_mode_k,
        vq_mode_v=attend._vq_mode_v,
        # The query's rotation carries the model's softmax scale.
        softmax_scale=1.0,
        window_size_left=None if window is None else int(window) - 1,
        window_size_right=None if window is None else 0,
        sink="per_token" if sink is not None and sink.dim() == 2 else sink,
        rel_bias=None if bias is None else "logits" if rel_bias_form(bias) == 2 else "factors",
        rel_extent=0 if bias is None else int(bias.extent),
        ring=core._ring,
        fresh_chunks=fresh,
        splits_rows_out=own_rows,
        **mods,
    )


class _Planned:
    """The prefill and mixed steps of a layer: its rows' store and rotations around a native plan."""

    def __init__(
        self, binder: StepBinder, core: Any, at: Operands, scratch: torch.Tensor, rows: int
    ) -> None:
        "``rows``: of the longest step."
        self.rows = rows
        self.binder, self.core, self.at, self.scratch = binder, core, at, scratch
        if core._rotation_state is None:
            core._build_rotation_state(at.q.device)
        wide = core._d_pad
        self._used = 0
        # A verify's rows are read as they were stored, as the decode kernel reads them.
        self.fresh = binder.bounds.prefill and bool(core._fresh_diagonal_eligible())
        self.padded = core._head_size != wide
        self.q_rot = self._take((rows, core._num_heads, wide))
        self.out = self._take((rows, core._num_heads, wide)) if self.padded else at.out[:rows]
        self.k_rot = self.v_rot = None
        if self.fresh:
            self.k_rot = self._take((rows, core._num_kv_heads, wide))
            self.v_rot = self._take((rows, core._num_kv_heads, wide))
        #: What the layer's launches may use beside those rows.
        self.rest = scratch[self._used :]

    def _take(self, shape: tuple[int, ...]) -> torch.Tensor:
        "A bf16 buffer of the step's scratch that lives for the whole layer."
        size = 2 * torch.Size(shape).numel()
        start = self._used
        self._used += aligned(size)
        if self._used > self.scratch.numel():
            raise bound.BindRefused(f"the layer's turned rows end at scratch byte {self._used}")
        return self.scratch[start : start + size].view(torch.bfloat16).view(shape)

    def before(self, n: int) -> None:
        "Store the step's rows, and turn them and its queries into the codec's basis."
        core, at, meta = self.core, self.at, self.binder.meta
        k, v = at.k[:n], at.v[:n]
        turned = (self.k_rot[:n], self.v_rot[:n]) if self.fresh else None
        if not core.is_kv_sharing:
            ring = getattr(meta, "_tq_ring_dst", None)
            core.compress_store(
                k, v, at.cache, meta.slot_mapping[:n],
                rotated_into=None if self.padded else turned,
                ring_dst=None if ring is None else ring[:n],
            )  # fmt: skip
        if turned is not None and self.padded:
            core._rotation_state.rotate_kv_fresh_into(k, v, *turned)
        core._rotation_state.rotate_q_into(at.q[:n], self.q_rot[:n])

    def after(self, n: int) -> None:
        "Turn the attended rows back, where no projection behind the layer does."
        if self.padded:
            self.core.rotate_output_from(self.out[:n], self.at.out[:n])
        else:
            self.core.rotate_output(self.at.out[:n])

    def _ranges(self) -> list:
        """The decode and verify rows of a mixed step, wherever they stand in it."""
        core, binder, at, bounds = self.core, self.binder, self.at, self.binder.bounds
        raw = decode_rows_of(core)
        widths = tuple(w for w in bounds.widths if w <= MIXED_VERIFY_MAX_WIDTH)
        if raw is None:
            # Under OSCAR the prefill launches take a mixed step's decode rows, not its verify rows.
            if not core._fuse_oscar or not rows_stand_apart(core):
                return []
            widths = tuple(w for w in widths if w > 1)
        if core._mtp_attend is None and max(bounds.widths) > 1:
            raise bound.BindRefused("the layer was built without the kernel that verifies a draft")
        out = []
        for width in widths:
            for n in range(1, bounds.seqs):
                rows, unturned = n * width, raw
                if width > 1:
                    # As attend_mixed_verify hands them to the verify kernel.
                    keep = core._decode_attend.keeps_verify_on_mma(width, pick_num_seqs(n, width))
                    unturned = core._fuse_oscar or (raw and not keep)
                q = at.q if unturned else self.q_rot
                for upto, length in binder.buckets:

                    def attend(view, row, q=q, n=n, width=width, rows=rows) -> None:
                        q_in, into = q[row : row + rows], self.out[row : row + rows]
                        with _verifying(core, width):
                            if width == 1:
                                done = core._decode_attend(q_in, at.cache, view, into)
                            else:
                                done = core._mtp_attend(
                                    q_in, into, at.cache, view, n, rows, width,
                                    fuse_oscar_output=False,
                                )  # fmt: skip
                        if not done:
                            raise bound.BindRefused(
                                f"no kernel for {n} x {width} rows of a mixed step"
                            )

                    # A verify starts the step; decode rows stand anywhere in it.
                    farthest = (bounds.seqs - n, bounds.rows - rows)
                    whole = binder._view(n, width, length)

                    def listed(attend=attend, view=whole, n=n):
                        return bound.PageLists(
                            lambda: attend(view, 0), view, n, binder.page_size, binder.tables.work
                        )

                    lists = _built(lambda attend=attend, view=whole: attend(view, 0), listed)

                    def part(seq, row, attend=attend, lists=lists, n=n, width=width, upto=length):
                        # The part writes its own lists: those of the step are for all its sequences.
                        view = binder._view(n, width, upto, seq)
                        lists._write(view)
                        with lists.written(view):
                            attend(view, row)

                    handle = bound.bind_range(part, scratch=self.rest, farthest=farthest)
                    out.append((n, width, upto, handle))
        return out

    def add_to(self, layer: BoundLayer) -> None:
        core, binder, at, meta = self.core, self.binder, self.at, self.binder.meta
        bounds, rows, by_bf16 = binder.bounds, self.rows, _by_bf16(core)
        if by_bf16:
            _reads_stored_keys(core)
        else:
            ranges = self._ranges()
            own = bool(ranges)
            if own and all(width > 1 for _, width, *_ in ranges):
                own = "verify"
            native = bind_prefill(
                core, at.cache, bounds, fresh=self.fresh, own_rows=own, reserved=binder.reserved
            )
        before = _bind_rows(self.before, rows, self.rest)
        after = None
        if not core._o_proj_folded:
            after = _bind_rows(self.after, rows, self.rest)
        impl = core._prefill_attend._impl
        sink, bias = getattr(impl, "_attn_sink", None), getattr(impl, "_rel_bias", None)
        rel_r = None if bias is None else bias.factors[:rows]
        rel_p = None if bias is None or rel_bias_form(bias) == 2 else bias.table
        chunk = {}
        if self.fresh:
            chunk = dict(
                fresh_k=self.k_rot, fresh_v=self.v_rot,
                cached_len=meta.cached_len[: bounds.seqs], fresh_off=meta.fresh_off[: bounds.seqs],
            )  # fmt: skip
        step = _host().StepTensors(
            q=self.q_rot, out=self.out, block_table=meta.block_table[: bounds.seqs],
            cu_q=meta.query_start_loc[: bounds.seqs + 1],
            cu_k=meta._tq_cu_seqlens_k_i32[: bounds.seqs + 1],
            sink=sink[:rows] if sink is not None and sink.dim() == 2 else None,
            rel_r=rel_r, rel_p=rel_p, **chunk,
        )  # fmt: skip
        layer._keep += [self, before, after]
        if by_bf16:
            bound_stored.add_to(
                layer, core, cache=at.cache, step=step, sink=sink, bounds=bounds, rows=rows,
                relbias=0 if rel_r is None else 2 if rel_p is None else 1,
                reserved=binder.reserved or _reserved(at.cache.device), choosers=binder._choosers,
                before=before, after=after, scratch=self.rest,
            )  # fmt: skip
            if bounds.prefill:
                self._add_prompts(layer, sink, rel_r, rel_p)
            return
        layer._native.plan_with(
            native, step, bounds.rows, bounds.seqs,
            [(n, w, upto, h._handle) for n, w, upto, h in ranges],
            before._handle, None if after is None else after._handle, self.rest,
        )  # fmt: skip
        layer._keep += [native, ranges]
        self._add_prompts(layer, sink, rel_r, rel_p)

    def store(self, n: int) -> None:
        "Store the step's rows and nothing else."
        core, at, meta = self.core, self.at, self.binder.meta
        ring = getattr(meta, "_tq_ring_dst", None)
        core.compress_store(
            at.k[:n], at.v[:n], at.cache, meta.slot_mapping[:n],
            ring_dst=None if ring is None else ring[:n],
        )  # fmt: skip

    def into_basis(self, n: int) -> None:
        "Turn an output in the model's basis into the one a folded projection reads."
        self.core.inverse_rotate_output(self.at.out[:n])

    def _add_prompts(self, layer: BoundLayer, sink, rel_r, rel_p) -> None:
        """Steps of whole prompts, which attend the rows they bring before those are quantised."""
        from tkv.kernels.cuda.prefill import turbo_attn_bf16_paged as bf16

        core, at, bounds = self.core, self.at, self.binder.bounds
        below = 1
        while below <= bounds.keys and core.should_bypass(1, below, below, True):
            below *= 2
        if below == 1:
            return
        lo, hi = below // 2, min(below, bounds.keys + 1)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (mid, hi) if core.should_bypass(1, mid, mid, True) else (lo, mid)
        mods = score_mod_kwargs(core, core._prefill_attend._impl, at.q.device)
        mods.pop("rel_bias", None)
        build = bf16._get_module(
            head_dim=core._head_size,
            softcap="softcap" in mods,
            alibi="alibi_slopes" in mods,
            relbias_mode=0 if rel_r is None else 2 if rel_p is None else 1,
        )
        window = core._sliding_window
        after = None
        rows, scratch = self.rows, self.scratch
        before = _bind_rows(self.store, rows, scratch)
        if core._o_proj_folded:
            after = _bind_rows(self.into_basis, rows, scratch)
        layer._native.prompts_with(
            build, q=at.q[:rows], k=at.k[:rows], v=at.v[:rows],
            cu=self.binder.meta.query_start_loc[: bounds.seqs + 1], out=at.out[:rows],
            scale=core._scale, causal=True, window_left=int(window) - 1 if window else -1,
            window_right=0 if window else -1, sink=sink, rel_r=rel_r, rel_p=rel_p, below=hi,
            before=before._handle, after=None if after is None else after._handle, **mods,
        )  # fmt: skip
        layer._keep += [before, after]
