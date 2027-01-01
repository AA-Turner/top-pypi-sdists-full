"""Map immutable on-disk partitions to reproducible numerical work units.

A partition changes the shape of reductions (and the set/order of local
winners on a tie), even when the model outputs are identical. Use the
writer's sequence order *globally*, then cut that stream by the same
residue capacity regardless of the input files. The index the caller sees
is unchanged. Only record metadata scales with database size in RAM.
"""
from __future__ import annotations
from ._device import backend, driver

import copy
import hashlib
import errno
import math
import os
import tempfile

import numpy as np

from . import _stream
from ._host_arrays import NameColumn, target_names
from ._defaults import DEFAULT_BLOCK_AA_LIMIT


_RESIDUES = ("t_aa", "t_3di", "t_rvq", "t_bias")
_OPT_RESIDUES = ("t_p3_vq", "t_tok_pq4", "t_tok_bias")
_ALL_RESIDUES = _RESIDUES + _OPT_RESIDUES


def _ranges(offsets, capacity):
    """Contiguous half-open row ranges. Never split an individual target."""
    i = 0
    while i < len(offsets) - 1:
        end = int(np.searchsorted(offsets, int(offsets[i]) + capacity, side="right")) - 1
        end = max(end, i + 1)
        yield i, end
        i = end


class QueryColumns:
    """Temporary encoded query fields, private to one call and never deserialized.

    Views keep a private file mapping alive until their last consumer has
    finished. Mutating one copy cannot affect the next target block. The
    caller keeps the schema in memory and removes the scratch directory.
    """

    def __init__(self, path, arrays):
        self.files = {}
        self.path = path
        with path.open('xb') as stream:
            for name, values in arrays.items():
                col = np.asarray(values)
                if col.dtype.hasobject:
                    raise TypeError('Encoded fields must contain only numeric data')
                pad = -stream.tell() % max(1, col.dtype.alignment)
                if pad:
                    stream.write(bytes(pad))
                self.files[name] = stream.tell(), col.dtype, col.shape
                col.tofile(stream)

    def __getitem__(self, name):
        offset, dtype, shape = self.files[name]
        if not all(shape):
            return np.empty(shape, dtype)
        view = np.memmap(self.path, mode='c', offset=offset, dtype=dtype, shape=shape)
        return np.asarray(view)


class _Slices:
    """An ordered span crossing file boundaries, without rewriting the database.

    The GPU loader walks physical slices in order. Only callers that really
    need a contiguous host buffer (e.g. CPU fallback) concatenate the span.
    """
    def __init__(self, parts):
        self.parts = tuple(parts)
        self.dtype = self.parts[0].dtype
        self.nbytes = sum(a.nbytes for a in parts)

    def __len__(self):
        return self.nbytes // self.dtype.itemsize

    def view(self, dtype):
        return _Slices(tuple(p.view(dtype) for p in self.parts))

    def __getitem__(self, key):
        if isinstance(key, slice):
            start, stop, step = key.indices(len(self))
            if step != 1:
                return np.asarray(self)[key]
            if stop <= start:
                return np.empty(0, dtype=self.dtype)
            out_parts = []
            pos = 0
            for p in self.parts:
                n = len(p)
                lo = max(start, pos)
                hi = min(stop, pos + n)
                if hi > lo:
                    out_parts.append(p[lo - pos : hi - pos])
                pos += n
                if pos >= stop:
                    break
            if len(out_parts) == 1:
                return out_parts[0]
            return np.concatenate(out_parts) if out_parts else np.empty(0, dtype=self.dtype)
        if isinstance(key, (int, np.integer)):
            idx = int(key)
            n_tot = len(self)
            if idx < 0:
                idx += n_tot
            if idx < 0 or idx >= n_tot:
                raise IndexError(idx)
            pos = 0
            for p in self.parts:
                n = len(p)
                if idx < pos + n:
                    return p[idx - pos]
                pos += n
            raise IndexError(idx)
        return np.asarray(self)[key]

    def __array__(self, dtype=None, copy=None):
        if copy is False:
            raise ValueError("Cannot expose disjoint arrays without a copy")
        flat = np.concatenate(self.parts, dtype=dtype)
        _drop(self)
        return flat


def _span(blocks, ends, key, lo, hi):
    parts = []
    i = int(np.searchsorted(ends, lo, side="right"))
    while lo < hi:
        block = blocks[i]
        right = min(hi, int(ends[i]))
        if right > lo:
            a, b = lo - block.global_t_offset, right - block.global_t_offset
            parts.append(getattr(block, key)[block.t_offsets[a]:block.t_offsets[b]])
        lo = right
        i += 1
    return parts[0] if len(parts) == 1 else _Slices(parts)


def _drop(array):
    for a in array.parts if isinstance(array, _Slices) else (array,):
        _stream._forget(_stream._mapping(a.reshape(-1)))


def _row_key(blocks, starts, k):
    # Only disambiguate rows with identical writer keys (duplicate identifiers
    # are allowed). Byte-identical occurrences can be freely interchanged.
    b = int(np.searchsorted(starts, k, side="right")) - 1
    block = blocks[b]
    i = k - starts[b]
    residues = slice(*block.t_offsets[i:i + 2])
    parts = [getattr(block, key)[residues].tobytes() for key in _RESIDUES]
    if getattr(block, 'has_tok_store', False):
        parts.extend(getattr(block, key)[residues].tobytes() for key in _OPT_RESIDUES)
    for key in ("t_pq", "t_pq_mid", "t_emb_c"):
        field = getattr(block, key, None)
        if field is not None:
            parts.append(field[i].tobytes())
    return tuple(parts)


def _writer_hashes(blocks, starts, n):
    hashes = np.empty(n, dtype=">u8")
    for blk, first in zip(blocks, starts):
        aa = memoryview(blk.t_aa)
        offsets = blk.t_offsets
        for lo, hi in _ranges(offsets, DEFAULT_BLOCK_AA_LIMIT):
            # Read in native writer order without making a bytes copy per target.
            hashes[first + lo:first + hi].view("V8")[:] = np.fromiter(
                (hashlib.blake2b(aa[a:b], digest_size=8).digest()
                 for a, b in zip(offsets[lo:hi], offsets[lo + 1:hi + 1])),
                dtype="V8", count=hi - lo,
            )
            _drop(blk.t_aa)
    return hashes


def _strictly_ordered_names(blocks, sizes, hashes):
    same = hashes[1:] == hashes[:-1]
    if (same & (sizes[:-1] > sizes[1:])).any():
        return False
    tied = same & (sizes[1:] == sizes[:-1])
    last = None
    for b in blocks:
        if not b.n_targets:
            continue
        lo, hi = b.global_t_offset, b.global_t_offset + b.n_targets
        labels = target_names(b)
        if lo and tied[lo - 1] and last >= labels[0]:
            return False
        adjacent = tied[lo:hi - 1]
        if adjacent.any() and (not isinstance(labels, NameColumn) or not labels.increasing(adjacent)):
            return False
        last = labels[-1]
    return True


def _order(blocks, sizes, names, hashes=None):
    n = len(sizes)
    starts = [b.global_t_offset for b in blocks]
    if hashes is None:
        hashes = _writer_hashes(blocks, starts, n)
    monotone = np.all(hashes[:-1] <= hashes[1:])
    if names is None and monotone and _strictly_ordered_names(blocks, sizes, hashes):
        return np.arange(n)
    order = np.arange(n) if monotone else np.argsort(hashes, kind="stable")
    h = hashes[order]
    links = h[1:] == h[:-1]
    if links.any():
        tied = np.flatnonzero(np.r_[links, False] | np.r_[False, links])
        ids = order[tied]
        if names is None:
            names = [s for b in blocks for s in b.names]
        labels = np.asarray(names, dtype=object)[ids]
        same = hashes[ids[1:]] == hashes[ids[:-1]]
        l, r = sizes[ids[:-1]], sizes[ids[1:]]
        # A preordered index may contain millions of repeated sequences.
        # Do not perform another global string sort on such databases.
        if (same & ((l > r) | ((l == r) & (labels[:-1] > labels[1:])))).any():
            ranks = np.lexsort((labels, sizes[ids], hashes[ids]))
            order[tied] = ids = ids[ranks]
            labels = labels[ranks]
        del l, r
        duplicate = ((labels[1:] == labels[:-1]) & (sizes[ids[1:]] == sizes[ids[:-1]])
                     & (hashes[ids[1:]] == hashes[ids[:-1]]))
        if duplicate.any():
            bounds = np.flatnonzero(np.diff(np.r_[False, duplicate, False]))
            for i, j in bounds.reshape(-1, 2):
                order[tied[i:j+1]] = sorted(ids[i:j+1], key=lambda k: _row_key(blocks, starts, k))
    return order


def _gather(src, dst, rows, old, new, dst_rows, base=0):
    """Copy whole variable-length rows: old row rows[k] fills new row dst_rows[k]."""
    m = len(rows)
    if not m:
        return
    first = old[rows] - base
    size = old[rows + 1] - old[rows]
    into = new[dst_rows]
    from ._host_arrays import _SELECT_ROWS
    if (_SELECT_ROWS is not None and src.flags.c_contiguous and dst.flags.c_contiguous
            and src.dtype == dst.dtype and not src.dtype.hasobject and src.shape[1:] == dst.shape[1:]
            and src.itemsize * math.prod(src.shape[1:]) > 0):
        # One (start, end) entry per copied row on either side. The routine
        # checks both ranges against the lengths of the two arrays.
        spans = np.empty((2, 2 * m + 1), dtype=np.int64)
        for line, start, limit in ((spans[0], first, len(src)), (spans[1], into, len(dst))):
            line[0:-1:2] = start
            line[1::2] = start + size
            line[-1] = limit
        picks = np.arange(0, 2 * m, 2, dtype=np.int64)
        if _SELECT_ROWS(m, 2 * m, 0, len(src), src.itemsize * math.prod(src.shape[1:]),
                        *[a.ctypes.data for a in (picks, spans[0], spans[1], src, dst)]):
            raise ValueError('Invalid selection or record offsets')
        return
    for a, n, to in zip(first.tolist(), size.tolist(), into.tolist()):
        dst[to:to+n] = src[a:a+n]


def _select_rows(src, dst, rows, old, new, base):
    _gather(src, dst, rows, old, new, rows, base)


def _select_spans(source, packed, rows, old, new, base, budget):
    """Limit source pages, not the much smaller gathered result."""
    mapping = _stream._mapping(source)
    if mapping is None or not budget or source.nbytes <= budget:
        _select_rows(source, packed, rows, old, new, base)
        return
    capacity = max(1, budget // source.itemsize)
    ends = old[rows + 1]
    i = 0
    while i < len(rows):
        limit = int(old[rows[i]]) + capacity
        j = max(i + 1, int(np.searchsorted(ends, limit, side='right')))
        _select_rows(source, packed, rows[i:j], old, new, base)
        _stream._forget(mapping)
        i = j


def _call_with_models(fn, *args, models=None):
    if models is None:
        return fn(*args)
    try:
        return fn(*args, models=models)
    except TypeError:
        return fn(*args)


def selected_arrays(block, device, ids, *, models=None):
    """Pack only referenced rows for one operation, keeping the original ids.

    Unreferenced rows have length zero in both host and device copies. Never
    use these offsets for database statistics or full-block prefiltering.
    """
    if device is None:
        return block._target_views(), None
    if ids is None or block._gpu_dp is not None:
        return block._target_views(), _call_with_models(block.get_gpu_dp, device, models=models)
    ids = np.asarray(ids)
    if not ids.size:
        return block._target_views(), None
    if ids.min() < 0 or ids.max() >= block.n_targets:
        raise IndexError("Selected target outside its block")
    used = np.zeros(block.n_targets, dtype=bool)
    used[ids] = True
    rows = np.flatnonzero(used)
    if len(rows) == block.n_targets:
        return block._target_views(), _call_with_models(block.get_gpu_dp, device, models=models)
    old = block.t_offsets
    offsets = np.zeros_like(old)
    offsets[rows + 1] = old[rows + 1] - old[rows]
    np.cumsum(offsets, out=offsets)
    packed = {"t_offsets": offsets}
    active_res = _ALL_RESIDUES if getattr(block, 'has_tok_store', False) else _RESIDUES
    if driver.owns(device) and all(
        _stream._mapping(getattr(block, key)) is not None for key in active_res
    ):
        row_bytes = sum(getattr(block, key).itemsize for key in active_res)
        if row_bytes * int(offsets[-1]) > driver.get_device_properties(device).l2_cache_size:
            return block._target_views(), _call_with_models(block.get_gpu_dp, device, models=models)
    budget = driver.get_device_properties(device).l2_cache_size if driver.owns(device) else 0
    for key in active_res:
        field = getattr(block, key)
        if not len(field):
            packed[key] = field
            continue
        if len(field) != old[-1]:
            raise ValueError("Incorrect target column length: " + key)
        out = np.empty(offsets[-1], dtype=field.dtype)
        start = left = 0
        for piece in field.parts if isinstance(field, _Slices) else (field,):
            stop = start + len(piece)
            # File boundaries always lie between records.
            end = np.searchsorted(old, stop, side="left")
            right = np.searchsorted(rows, end)
            selected = rows[left:right]
            _select_spans(piece, out, selected, old, offsets, start, budget)
            start, left = stop, right
        _drop(field)
        packed[key] = out
    return packed, _call_with_models(block._upload_store, device, packed, models=models)


def _materialize(shape, dtype, write, mapped):
    """Produce a read-only column; large working sets live on scratch disk."""
    if not mapped or not shape[0]:
        result = np.empty(shape, dtype)
        write(result)
        result.flags.writeable = False
        return result
    with tempfile.TemporaryFile() as file:
        size = int(np.prod(shape)) * np.dtype(dtype).itemsize
        if hasattr(os, "posix_fallocate"):
            try:
                os.posix_fallocate(file.fileno(), 0, size)
            except OSError as exc:
                if exc.errno not in (errno.EOPNOTSUPP, errno.EINVAL, errno.ENOSYS, errno.ENOTSUP):
                    raise
                file.truncate(size)
        else:
            file.truncate(size)
        writable = np.memmap(file, mode="r+", dtype=dtype, shape=shape)
        write(writable)
        writable.flush()
        del writable
        return np.memmap(file, mode="r", dtype=dtype, shape=shape)


def missing_bias(offsets, aa, structure, compute, matrix, partitioned):
    """Precomputed bias is absent in some v2 indexes. Each row is independent."""
    if len(aa) <= DEFAULT_BLOCK_AA_LIMIT and not partitioned:
        out = compute(offsets, aa, structure, matrix)
        _drop(aa)
        _drop(structure)
        return out

    def write(out):
        for i, j in _ranges(offsets, DEFAULT_BLOCK_AA_LIMIT):
            s = slice(offsets[i], offsets[j])
            out[s] = compute(offsets[i:j+1] - offsets[i], aa[s], structure[s], matrix)
            _drop(aa)
            _drop(structure)
            _stream._forget(out._mmap)

    return _materialize(aa.shape, np.uint8, write, True)


def background(structure):
    # bincount converts its input to intp; cap tile to 4M positions (~32 MB peak).
    tile = min(4_000_000, max(1, DEFAULT_BLOCK_AA_LIMIT // np.dtype(np.intp).itemsize))
    total = np.zeros(20, dtype=np.int64)
    for i in range(0, len(structure), tile):
        total += np.bincount(structure[i:i+tile] & 31, minlength=20)[:20]
        _drop(structure)
    return total


def _row_moves(blocks, order, ranges):
    """Bucket rows once. Every target belongs to exactly one copy operation.

    Build the destination a slab at a time: flushing after each *input*
    block instead would dirty almost every output page once per block on
    interleaved data. Split long source files by the same residency bound.
    """
    sources, ends = [], []
    for block in blocks:
        for _, e in _ranges(block.t_offsets, DEFAULT_BLOCK_AA_LIMIT):
            sources.append(block)
            ends.append(block.global_t_offset + e)
    ends = np.asarray(ends)
    moves = []
    for i, j in ranges:
        chunk = np.searchsorted(ends, order[i:j], side="right")
        dest = i + np.argsort(chunk, kind="stable")
        chunks = chunk[dest-i]
        cuts = np.r_[0, np.flatnonzero(np.diff(chunks)) + 1, len(dest)]
        groups = []
        for a, b in zip(cuts, cuts[1:]):
            src = sources[chunks[a]]
            dst = dest[a:b]
            groups.append((src, order[dst] - src.global_t_offset, dst))
        moves.append(groups)
    return moves


def _column(blocks, key, offsets, moves, ranges):
    """Pack a canonical column, without keeping the full input or output hot."""
    per_residue = key in _ALL_RESIDUES
    exemplar = next(getattr(b, key) for b in blocks if b.n_targets)
    n = int(offsets[-1]) if per_residue else len(offsets) - 1
    if exemplar is None:
        raise ValueError("Missing index column: " + key)
    shape = (n, *exemplar.shape[1:])
    dtype = exemplar.dtype
    for block in blocks:
        if not block.n_targets:
            continue
        src = getattr(block, key)
        if src is None or src.shape[1:] != shape[1:] or src.dtype != dtype:
            raise ValueError("Incompatible index columns across partitions: " + key)
        if len(src) != (block.total_aa if per_residue else block.n_targets):
            raise ValueError("Incorrect target column length: " + key)

    def pieces():
        if moves is None:
            # Identity order: feed contiguous immutable file slices directly.
            for block in blocks:
                src, old = getattr(block, key), block.t_offsets
                for i, j in _ranges(old, DEFAULT_BLOCK_AA_LIMIT):
                    yield src[old[i]:old[j]] if per_residue else src[i:j]
                    _drop(src)
            return
        for (i, j), groups in zip(ranges, moves):
            # A scatter into file-backed pages repeatedly dirties nearly every
            # destination page. Gather one bounded slab, then write it once.
            count = offsets[j] - offsets[i] if per_residue else j - i
            work = np.empty((count, *shape[1:]), dtype=dtype)
            local = offsets[i:j+1] - offsets[i] if per_residue else None
            for block, rows, dest in groups:
                src = getattr(block, key)
                if per_residue:
                    _gather(src, work, rows, block.t_offsets, local, dest-i)
                else:
                    work[dest-i] = src[rows]
                _drop(src)
            yield work
            del work

    if not shape[0]:
        empty = np.empty(shape, dtype)
        empty.flags.writeable = False
        return empty
    # Even a single computation unit can span many on-disk files. Keep
    # assembled residues reclaimable between alignment and query encoding.
    with tempfile.TemporaryFile() as file:
        for part in pieces():
            part.tofile(file)
            del part
        file.flush()
        return np.memmap(file, mode="r", shape=shape, dtype=dtype)


def _release_dp_if_vram_tight(block):
    """Return the native search slab, or free a framework copy under pressure."""
    if driver.owns(getattr(block, "_gpu_csr_dev", None)):
        block._gpu_csr = None
        block._gpu_csr_tried = False
        block._fm_cache = None
    dp = getattr(block, "_gpu_dp", None)
    if dp is None:
        block._gpu_dp_tried = False
        return
    xp = backend(getattr(block, "_gpu_dp_dev", None))
    if xp.cuda is driver or not xp.cuda.is_available():
        block._release_dp()
        return
    dev_idx = getattr(block, "_gpu_dp_dev", None)
    if dev_idx is None:
        dev_idx = xp.cuda.current_device()
    need_bytes = sum(t.numel() * t.element_size() for t in dp.values() if hasattr(t, 'numel')) if isinstance(dp, dict) else 0
    free_bytes, _ = xp.cuda.mem_get_info(dev_idx)
    if free_bytes < need_bytes + 2 * (1024 ** 3):
        block._release_dp()


def _slice_name_column(blocks, s: int, e: int):
    """Slice a single-block NameColumn without materializing Python strings."""
    if len(blocks) == 1:
        col = target_names(blocks[0])
        if isinstance(col, NameColumn):
            return col.slice_rows(s, e)
    return None


# A five-byte canonical residue store: one full block for streaming
# target operations. During trace, the transient scratch is separate.
_WINDOW = 5 * DEFAULT_BLOCK_AA_LIMIT


def _capacity(has_tokens, device):
    width = 11 if has_tokens else 5
    return (5 * DEFAULT_BLOCK_AA_LIMIT) // width


def shared_protein_columns(encoded, match_names):
    """Factor a single encoded tile into distinct columns and a scatter map."""
    names, sizes, starts, aa, state, conf, profile, pool, windows, tok = encoded[:10]
    extra = encoded[10:]
    mid_pool = extra[0] if len(extra) > 0 else None
    dm = extra[1] if len(extra) > 1 else None
    dp_arr = extra[2] if len(extra) > 2 else None
    n = len(names)
    other = tuple(x for x in (state, conf, profile, tok, dm, dp_arr) if x is not None)
    if windows:
        swq = windows['sub_q_idx']
        spans = np.searchsorted(swq, np.arange(n+1))
        fields = [x for k, x in windows.items() if k != 'sub_q_idx']

    def fields_at(i):
        sl = slice(starts[i], starts[i+1])
        key = tuple(x[sl].tobytes() for x in other)
        if pool is not None:
            key += (pool[i].tobytes(),)
        if mid_pool is not None:
            key += (mid_pool[i].tobytes(),)
        if windows:
            span = slice(spans[i], spans[i+1])
            key += tuple(x[span].tobytes() for x in fields)
        return key

    seen = {}
    direct = []
    inverse = np.empty(n, dtype=np.int32)
    for i, (first, last) in enumerate(zip(starts[:-1], starts[1:])):
        key = aa[first:last].tobytes()
        if match_names:
            key = names[i], key
        aliases = seen.get(key)
        if aliases is None:
            seen[key] = i
            inverse[i] = len(direct)
            direct.append(i)
        else:
            if isinstance(aliases, int):
                aliases = seen[key] = {fields_at(aliases): inverse[aliases]}
            j = aliases.setdefault(fields_at(i), len(direct))
            if j == len(direct):
                direct.append(i)
            inverse[i] = j
    if len(direct) == n:
        return encoded, None

    keep = np.zeros(n, dtype=bool)
    keep[direct] = True
    positions = np.repeat(keep, sizes)
    size = sizes[keep]
    off = np.empty(len(size)+1, dtype=starts.dtype)
    off[0] = 0
    np.cumsum(size, out=off[1:])
    if windows:
        windows = {k: x[keep[swq]] for k, x in windows.items()}
        windows['sub_q_idx'] = inverse[windows['sub_q_idx']]

    def select(x):
        return None if x is None else x[positions]

    rows = (
        [names[i] for i in direct], size, off, select(aa), select(state), select(conf),
        select(profile), None if pool is None else pool[keep], windows, select(tok),
    )
    if extra:
        rows = rows + (None if mid_pool is None else mid_pool[keep], select(dm), select(dp_arr))
    return rows, inverse


def physical_protein_rows(query, n, inverse):
    """Scatter ranked rows including all ties into physical query order."""
    counts = np.bincount(query, minlength=n)
    begin = np.cumsum(counts) - counts
    size = counts[inverse]
    q = np.repeat(np.arange(len(inverse), dtype=query.dtype), size)
    displacement = begin[inverse] - (np.cumsum(size) - size)
    indices = displacement[q]
    indices += np.arange(len(indices))
    return q, indices


def protein_chunks(records, exhausted, capacity, encode, consume, release):
    """Finish one external chunk before requesting any more input."""
    import json
    from pathlib import Path

    offsets = np.empty(len(records) + 1, np.int64)
    offsets[0] = 0
    np.cumsum([len(seq) for _, seq in records], out=offsets[1:])
    if offsets[-1] <= capacity or len(records) == 1:
        def prepared():
            encoded = encode(records)
            release()
            return encoded

        consume(prepared(), exhausted)
        return

    has_extra = [False]
    def save(path, part):
        enc = encode(part)
        names, sizes, starts, aa, state, conf, profile, pool, windows, tok = enc[:10]
        extra = enc[10:]
        if extra:
            has_extra[0] = True
        mid_pool = extra[0] if len(extra) > 0 else None
        dm = extra[1] if len(extra) > 1 else None
        dp_arr = extra[2] if len(extra) > 2 else None
        fields = dict(
            names=np.frombuffer(json.dumps(names).encode('ascii'), dtype=np.uint8),
            sizes=sizes, starts=starts, aa=aa, state=state, conf=conf,
            profile=profile, pool=pool, tok=tok, mid_pool=mid_pool, dm=dm, dp_arr=dp_arr,
            **(windows or {}),
        )
        return QueryColumns(path, {k: v for k, v in fields.items() if v is not None})

    def load(columns):
        data = {k: columns[k] for k in columns.files}
        names = json.loads(data.pop('names').tobytes())
        values = [data.pop(k, None) for k in ('sizes', 'starts', 'aa', 'state', 'conf', 'profile', 'pool')]
        tok = data.pop('tok', None)
        mid_pool = data.pop('mid_pool', None)
        dm = data.pop('dm', None)
        dp_arr = data.pop('dp_arr', None)
        out = (names, *values, data or None, tok)
        if has_extra[0]:
            out = out + (mid_pool, dm, dp_arr)
        return out

    with tempfile.TemporaryDirectory(prefix='parallax_encode_') as directory:
        pieces = []
        for begin, end in _ranges(offsets, capacity):
            path = Path(directory, f'{len(pieces)}.dat')
            pieces.append(save(path, records[begin:end]))
        release()
        for index, columns in enumerate(pieces):
            consume(load(columns), exhausted and index == len(pieces) - 1)
            columns.path.unlink()


def query_span(device, limit, strands):
    if not driver.owns(device):
        return limit
    return min(limit, max(1, (6 * driver.get_device_properties(device).l2_cache_size) // (64 * strands)))


def prepare_inputs(index, use_gpu, encode, *, device=None, model=None, profiles=False, dense=False):
    """Overlap independent cold host ordering with the first GPU encode.

    Ordering a multi-unit database and encoding a full query can each need
    the entire host workspace. Keep these phases separate in that case.
    The encoder stays on the calling thread. A ready single-unit index keeps
    its GPU residue copy across repeat calls unless free VRAM is tight.
    """
    has_all_tok = bool(index.blocks) and all(getattr(b, "has_tok_store", False) for b in index.blocks)
    unit_cap = _capacity(has_all_tok, device)
    if (use_gpu and index.format_version == 2 and index.n_targets
            and index.total_aa <= unit_cap
            and not getattr(index, "_execution", None)):
        from concurrent.futures import ThreadPoolExecutor
        if len(index.blocks) == 1:
            _release_dp_if_vram_tight(index.blocks[0])
        def ordered():
            view = execution_index(index, device=device)
            # These host-only columns depend on the immutable database and
            # model, never on encoded queries. Reuse exactly the same getters
            # and cache keys the scoring calls will use after the join.
            if model is not None:
                from ._iterative import get_block_digests
                fold = getattr(model, "fold_manifold", None)
                for block in view.blocks:
                    if profiles:
                        get_block_digests(block)
                    if (dense and fold is not None and getattr(block, "has_tok_store", False)
                            and fold.supports_block(block)):
                        block.get_target_fold_gate(model.c_cal)
            return view

        with ThreadPoolExecutor(max_workers=1) as pool:
            pending = pool.submit(ordered)
            encoded = encode()
            return pending.result(), encoded
    view = execution_index(index, device=device if use_gpu else None)
    if use_gpu and len(view.blocks) == 1:
        _release_dp_if_vram_tight(view.blocks[0])
    return view, encode()


def execution_index(index, *, device=None):
    """Keep public file boundaries intact; cache only as long as the index."""
    blocks = index.blocks
    if index.format_version == 1 or not index.n_targets:
        return index
    cache = getattr(index, "_execution", None)
    if cache:
        return cache[0] if cache[0] is not None else index
    for b in blocks:
        if not len(b.t_offsets) or b.t_offsets[0] != 0 or any(
            len(getattr(b, key)) != b.total_aa for key in _RESIDUES
        ):
            raise ValueError("Invalid target residue columns or offsets")
    sizes = np.concatenate([np.diff(b.t_offsets) for b in blocks])
    names = None
    if any(len(target_names(b)) != b.n_targets for b in blocks):
        names = [s for b in blocks for s in b.names]
    if (names is not None and len(names) != len(sizes)) or np.any(sizes < 0):
        raise ValueError("Invalid target names or offsets")
    from .engine import resolve_uniform_tok_manifold_id
    uniform_tok_id = resolve_uniform_tok_manifold_id(blocks, getattr(index, "_manifest_tok_id", ""))
    has_all_tok = bool(uniform_tok_id)
    unit_cap = _capacity(has_all_tok, device)
    aux = digs = None
    if device is not None and index.total_aa > unit_cap:
        from ._summary import publish, summarize
        aux = summarize(index, device, _ranges, unit_cap)
    order = _order(blocks, sizes, names, aux[0] if aux is not None else None)
    identity = bool(np.all(order[1:] > order[:-1]))
    offsets = np.empty(len(order)+1, np.int64)
    offsets[0] = 0
    np.cumsum(sizes[order], out=offsets[1:])
    ranges = list(_ranges(offsets, unit_cap))
    if identity and [b.n_targets for b in blocks] == [end-start for start, end in ranges] and (has_all_tok or not any(getattr(b, 'has_tok_store', False) for b in blocks)):
        if aux is not None:
            publish(index, aux[1], aux[2])
        index._execution = [None]
        return index
    can_slice_nc = identity and names is None and len(blocks) == 1 and isinstance(target_names(blocks[0]), NameColumn)
    if not can_slice_nc and names is None:
        names = [s for b in blocks for s in b.names]
    has_any_titles = any(getattr(b, "_title_data", None) is not None for b in blocks)
    titles_all = None
    if has_any_titles:
        titles_all = [
            s for b in blocks
            for s in (b._title_data if getattr(b, "_title_data", None) is not None else target_names(b))
        ]
    moves = None if identity else _row_moves(blocks, order, ranges)
    if not identity:
        names = [names[i] for i in order]
        if titles_all is not None:
            titles_all = [titles_all[i] for i in order]
    if aux is not None:
        digs, masks = aux[1:]
        if not identity:
            digs = tuple(a[order] for a in digs)
    del order, sizes, aux
    view = copy.copy(index)
    view.tok_manifold_id = uniform_tok_id
    view._manifest_tok_id = uniform_tok_id
    view.blocks = []
    view._global_ban_masks = None
    for i, (s, e) in enumerate(ranges):
        b = copy.copy(blocks[0])
        b._execution = None
        b._seq_digests_u64 = None
        b._clear_buffers()
        if can_slice_nc:
            b._name_data = _slice_name_column(blocks, s, e)
        else:
            b.names = names[s:e]
        b._title_data = titles_all[s:e] if titles_all is not None else None
        b.t_offsets = offsets[s:e+1] - offsets[s]
        b.n_targets, b.total_aa = e-s, int(b.t_offsets[-1])
        b.block_id, b.global_t_offset = i, s
        b.has_tok_store = has_all_tok
        b.tok_manifold_id = uniform_tok_id
        b.is_dual_depth_tok = (uniform_tok_id == "univ_tok_dual_v3")
        b._raw_bmeta_tok_id = uniform_tok_id
        if not has_all_tok:
            b.t_p3_vq = b.t_tok_pq4 = b.t_tok_bias = b.t_pq_mid = None
        view.blocks.append(b)
    ends = np.cumsum([b.n_targets for b in blocks])
    def attach(key):
        if all(getattr(b, key) is None for b in blocks):
            return
        if identity and len(ranges) > 1 and key in _ALL_RESIDUES:
            for b, (s, e) in zip(view.blocks, ranges):
                setattr(b, key, _span(blocks, ends, key, s, e))
            return
        if identity and len(blocks) == 1:
            column = getattr(blocks[0], key)
        else:
            column = _column(blocks, key, offsets, moves, ranges)
        for b, (s, e) in zip(view.blocks, ranges):
            sl = slice(offsets[s], offsets[e]) if key in _ALL_RESIDUES else slice(s, e)
            setattr(b, key, column[sl])

    res_keys = _ALL_RESIDUES if has_all_tok else _RESIDUES
    if identity and len(ranges) > 1:
        for key in res_keys:
            attach(key)
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=len(res_keys)) as pool:
            list(pool.map(attach, res_keys))
    for key in ("t_pq", "t_pq_mid", "t_emb_c", "t_tau"):
        if (key != "t_pq_mid" or uniform_tok_id == "univ_tok_dual_v3") and all(getattr(b, key, None) is not None for b in blocks):
            attach(key)
        else:
            for vb in view.blocks:
                setattr(vb, key, None)
    # One invalidation severs the references to every derived block. A live
    # search still owns its view, including all its read-only mappings.
    if digs is not None:
        publish(view, digs, masks)
    index._execution = [view]
    view._execution = [None]
    for block in blocks:
        block._execution = index._execution
    return view
