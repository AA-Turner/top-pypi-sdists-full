"""Bound the live host pages of immutable targets; no index or arithmetic changes."""
from __future__ import annotations
from ._device import backend, driver, fetch as to_host, send as to_device
import mmap
import numpy as np


def _mapping(source):
    if not isinstance(source, np.ndarray) or source.flags.writeable or source.ndim != 1:
        return None
    if not (source.flags.c_contiguous and hasattr(mmap, 'MADV_DONTNEED')):
        return None
    # A private *writable* copy-on-write mapping could lose genuine changes on discard.
    # Only index arrays opened read-only are eligible.
    while isinstance(source, np.ndarray):
        if isinstance(source, np.memmap):
            m = getattr(source, '_mmap', None)
            if source.mode == 'r' and isinstance(m, mmap.mmap) and hasattr(m, 'madvise'):
                return m
            return None
        source = source.base
    return None


def _forget(m):
    if m is not None:
        try:
            m.madvise(mmap.MADV_DONTNEED)
        except (OSError, ValueError):
            pass  # residency advice only


def upload(x, dev, budget):
    from .dp import _CUDA_LIB
    copy = getattr(_CUDA_LIB, "parallax_cuda_readonly_to_device", None)
    xp = backend(dev)
    if hasattr(x, "parts"):
        result = xp.empty(len(x), device=dev, dtype=(x.dtype if xp.cuda is driver else xp.from_numpy(np.empty(0, x.dtype)).dtype))
        base = 0
        for part in x.parts:
            n = max(1, budget // x.dtype.itemsize) if budget else max(1, len(part))
            m = _mapping(part)
            if copy is not None and result.is_cuda and m is not None:
                with xp.cuda.device(result.device):
                    stream = xp.cuda.current_stream(result.device).cuda_stream
                    for i in range(0, len(part), n):
                        chunk = part[i:i + n]
                        rc = copy(result[base + i:].data_ptr(), chunk.ctypes.data, chunk.nbytes, stream)
                        if rc:
                            raise RuntimeError(f"CUDA target transfer failed with error {rc}")
                        _forget(m)
            else:
                for i in range(0, len(part), n):
                    j = min(i + n, len(part))
                    src = part[i:j].copy()
                    result[base + i:base + j].copy_(src if xp.cuda is driver else xp.from_numpy(src))
                    _forget(m)
            _forget(m)
            base += len(part)
        return result
    m = _mapping(x)
    if m is None or budget <= 0 or x.nbytes <= budget:
        result = to_device(x, dev) if xp.cuda is driver else xp.tensor(x, device=dev)
    else:
        n = max(1, budget // x.itemsize)
        result = xp.empty(len(x), device=dev, dtype=(x.dtype if xp.cuda is driver else xp.from_numpy(np.empty(0, x.dtype)).dtype))
        if copy is not None and result.is_cuda:
            with xp.cuda.device(result.device):
                stream = xp.cuda.current_stream(result.device).cuda_stream
                for start in range(0, len(x), n):
                    part = x[start:start + n]
                    rc = copy(result[start:].data_ptr(), part.ctypes.data, part.nbytes, stream)
                    if rc:
                        raise RuntimeError(f"CUDA target transfer failed with error {rc}")
                    _forget(m)
        else:
            for start in range(0, len(x), n):
                part = x[start:start + n].copy()
                result[start:start + n].copy_(part if xp.cuda is driver else xp.from_numpy(part))
                _forget(m)
    _forget(m)
    return result


def hardware_bytes(gpu):
    if gpu is None:
        return 0
    from .dp import _get_cuda_l2_sm
    return _get_cuda_l2_sm(gpu['t_aa'].device.index)[0]


def tiled(fn, budget, target_pos, n_columns, *args, **kwargs):
    # The result is a function of a *single* query window and a *single* target,
    # with no cardinality-dependent terms. All offsets, matrix arguments, order
    # of arithmetic on a row and query identities remain unchanged.
    pt = args[1]
    if not budget or len(pt) == 0:
        return fn(*args, **kwargs)
    offsets = args[target_pos]
    cols = [x for x in (*args[target_pos+1:target_pos+1+n_columns], kwargs.get('t_rvq_flat'), kwargs.get('t_3di_flat')) if x is not None and len(x)]
    maps = [_mapping(x) for x in cols]
    if not maps or any(m is None for m in maps):
        return fn(*args, **kwargs)
    size = sum(x.itemsize for x in cols)
    result = np.empty(len(pt), np.float32)
    # Never split a target. One large target may itself exceed this working set.
    block = max(1, budget // size)
    if offsets[-1] <= block:
        out = fn(*args, **kwargs)
        for m in maps:
            _forget(m)
        return out
    keys = offsets[pt] // block
    perm = np.argsort(keys, kind='stable')
    keys = keys[perm]
    bounds = np.r_[0, np.flatnonzero(keys[1:] != keys[:-1]) + 1, len(pt)]
    for a, b in zip(bounds[:-1], bounds[1:]):
        take = perm[a:b]
        result[take] = fn(*(x[take] for x in args[:4]), *args[4:], **kwargs)
        for m in maps:
            _forget(m)
    return result

def prefilter_with_statistics(launch, windows, width, extended, device, statistics, *args):
    """Overlap read-only host query statistics with independent posting traversal."""
    def retrieve():
        if device and width < extended <= 512 and len(windows[0]):
            xp = backend(device)
            try:
                all_ids = launch(*windows, extended, store=True)
                return to_host(all_ids)[:, :width], all_ids
            except xp.cuda.OutOfMemoryError:
                pass
        return launch(*windows, width)[0], None

    if not device:
        ids, extra = retrieve()
        return ids, extra, statistics(*args)
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(statistics, *args)
        ids, extra = retrieve()
        return ids, extra, future.result()


def independent_slices(n, cache_rows, work):
    """Schedule elementwise work, not reductions. Keep scratch within one tile."""
    import os, sys
    from concurrent.futures import ThreadPoolExecutor
    count = (n + cache_rows - 1) // cache_rows
    torch = sys.modules.get('torch')
    threads = (torch.get_num_threads() if torch is not None
               else int(os.environ.get('OMP_NUM_THREADS', os.cpu_count() or 1)))
    jobs = min(count, threads) if count > 1 else 1
    if jobs <= 1 or np.geterrcall() is not None:
        for start in range(0, n, cache_rows):
            work(slice(start, start + cache_rows))
        return
    policy = np.geterr()
    span = max(1, cache_rows // jobs)
    def part(lane):
        with np.errstate(**policy):
            for start in range(lane * span, n, jobs * span):
                work(slice(start, start + span))
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(part, range(jobs)))


def unique_pairs(q, t, skip_keys, dev):
    if driver.owns(dev):
        # Input and output are already on the host. Lexicographic pair
        # order is precisely the unsigned order of these complete keys.
        keys = q.astype(np.uint64)
        keys <<= np.uint64(32)
        keys |= t.astype(np.uint64)
        if len(keys):
            keys.sort()
            keys = keys[np.r_[True, keys[:-1] != keys[1:]]]
        if skip_keys is not None and len(skip_keys):
            sk = np.asarray(skip_keys, dtype=np.uint64)
            pos = np.searchsorted(sk, keys)
            keys = keys[sk[np.minimum(pos, len(sk) - 1)] != keys]
        return (keys>>np.uint64(32)).astype(np.int32), keys.astype(np.int32)
    import torch
    keys = torch.from_numpy(q).to(dev, dtype=torch.int64, non_blocking=True)
    keys = keys << 32
    keys.bitwise_or_(torch.from_numpy(t).to(dev, dtype=torch.int64, non_blocking=True))
    unique = torch.unique(keys, sorted=True)
    del keys
    if skip_keys is not None and len(skip_keys):
        exclude = torch.from_numpy(skip_keys.astype(np.int64, copy=False)).to(dev)
        pos = torch.searchsorted(exclude, unique)
        pos.clamp_max_(len(exclude) - 1)
        unique = unique[exclude[pos] != unique]
    columns = torch.stack(((unique >> 32).int(), unique.int())).cpu().numpy()
    return columns[0], columns[1]


def unique_rows(fields, dev):
    """First occurrence of each nonnegative compound key, in key order.

    A stable signed radix sort can replace the full lexicographic permutation
    when the fields fit in 63 bits. Never discard high bits or leading ties.
    """
    if not len(fields[0]):
        return np.empty(0, dtype=np.int64)
    if dev is not None and not driver.owns(dev):
        import torch
        bits = [int(k.max()).bit_length() for k in fields]
        if sum(bits) < 64 and all(k.min() >= 0 for k in fields):
            try:
                key = torch.zeros(len(fields[0]), device=dev, dtype=torch.int64)
                for field, width in zip(fields,bits):
                    key.bitwise_left_shift_(width)
                    key.bitwise_or_(torch.from_numpy(field).to(dev, non_blocking=True))
                keys, perm = key.sort(stable=True)
                keep = torch.ones_like(keys, dtype=torch.bool)
                keep[1:] = keys[1:] != keys[:-1]
                return perm[keep].cpu().numpy()
            except torch.cuda.OutOfMemoryError:
                pass
    order = np.lexsort(fields[::-1])
    keep = np.zeros(len(order),dtype=bool)
    keep[0] = True
    for x in fields:
        sorted_column = x[order]
        keep[1:] |= sorted_column[1:] != sorted_column[:-1]
    return order[keep]


from contextlib import contextmanager
from contextvars import ContextVar


# Only scalar geometry is shared between the phases of this call. Do not
# retain logits, posting tables, hits or device arrays across blocks.
geometry = ContextVar('search_geometry', default=None)


@contextmanager
def query_plan():
    scope = geometry.set({})
    try:
        yield
    finally:
        geometry.reset(scope)


class _Surveyed(dict):
    """A current block loaded straight from the surveyed index."""
    def __init__(self, block, values):
        super().__init__(values)
        params, masks, off, aa, state = block._census
        if block.t_offsets is off and block.t_aa is aa and block.t_3di is state:
            self.counted = params, masks


def staged_blocks(index, device, models):
    """Copy at most one next interval, only in place of released model weights."""
    blocks = index.blocks
    xp = backend(device)
    is_cuda = device is not None and xp.device(device).type == "cuda"
    surveyed = all(getattr(b, '_census', None) is not None for b in blocks)
    if (not is_cuda or getattr(models, 'runner', None) is not None or not surveyed):
        for b in blocks:
            data = b._seed_store(device, models=models) if device is not None else None
            yield b, (_Surveyed(b, data) if (data is not None and getattr(b, '_census', None) is not None) else data)
        return
    from concurrent.futures import ThreadPoolExecutor
    dev = xp.cuda.current_device() if xp.device(device).index is None else xp.device(device).index
    worker = xp.cuda.Stream(device=dev)
    current = xp.cuda.current_stream(dev)

    def upload_next(b):
        with xp.cuda.device(dev), xp.cuda.stream(worker):
            store = b._seed_store(worker.device)
            worker.synchronize()
            return store

    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = None
        for k, b in enumerate(blocks):
            data = None if pending is None else pending.result()
            pending = None
            if data is None:
                data = b._seed_store(device, models=models)
            else:
                for column in data.values():
                    column.record_stream(current)
            if k+1 < len(blocks):
                pending = pool.submit(upload_next, blocks[k+1])
            yield b, (_Surveyed(b, data) if data is not None else None)
            del data
