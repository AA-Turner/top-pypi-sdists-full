"""CUDA fold geometry and ranking for the released 1024-channel model.

The whitening and cosine formulas match UniversalFoldManifold. Storage is
row-major; no matrix is reduced across the query or target axis. Score-tile
boundaries therefore cannot change any score or tie. Discarded elements
cannot be in the global top K: K larger keys already occurred in that row.
"""

from __future__ import annotations
import numpy as np
from . import _cuda_arrays as a
from . import _cuda_runtime as cuda

WIDTH = 1024
TILE = 128
THREADS = 256


def _ptr(x):
    return x.data_ptr() if x is not None else 0


def _ceil(n, d):
    return (n + d - 1) // d


def _launch(x, name, fmt, grid, *args):
    f = cuda.current_stream(x.device).kernel(name, fmt)
    f(
        *grid,
        *(
            _ptr(v) if k == "p" and not isinstance(v, int) else v
            for v, k in zip(args, fmt, strict=True)
        ),
    )


def _product(x, y):
    m, k = x.shape
    n, j = y.shape
    if (
        k != j
        or not k
        or k % 8
        or x.device != y.device
        or x.dtype != np.float32
        or x.dtype != y.dtype
    ):
        raise ValueError("Invalid row-major binary32 operands")
    if min(m, n) <= 0 or _ceil(m, TILE) > 65535 or max(k, n) > np.iinfo(np.int32).max:
        raise ValueError("Product must be tiled first")
    out = a.empty((m, n), device=x.device, dtype=np.float32)
    _launch(out, "fp_product", "pppiii", (_ceil(n, TILE), _ceil(m, TILE)), x, y, out, m, n, k)
    return out


def _choose(scores, limit, start, prev, valid, rank):
    height, width = scores.shape
    width_old = min(start, limit)
    k = min(limit, start + width)
    if not (
        0 < width <= np.iinfo(np.int32).max - width_old - THREADS
        and 0 < k <= np.iinfo(np.int32).max - THREADS
    ):
        raise ValueError("Invalid selection geometry")
    ids = a.empty((height, k), device=scores.device, dtype=np.int32)
    values = a.empty_like(ids, dtype=np.float32)
    _launch(
        scores,
        "fold_choose",
        "pppppppiiii",
        (height, 1),
        scores,
        *prev,
        ids,
        values,
        rank,
        valid,
        width,
        start,
        width_old,
        k,
    )
    return ids, values


def get(model, device):
    dev = cuda.Address(device)
    if dev not in model._dev_tensors:
        model._dev_tensors[dev] = Whitening(model, dev)
    return dev, model._dev_tensors[dev]


class Whitening:
    def __init__(self, model, dev):
        self.device = dev
        self.iso = float(model.c_iso)
        rank = len(model.d_r_np)
        if (
            model.dim != WIDTH
            or model.U_r_np.shape != (WIDTH, rank)
            or model.d_r_np.shape != (rank,)
            or model.mu_c_np.shape != (WIDTH,)
            or model.mu_raw_np.shape != (WIDTH,)
        ):
            raise ValueError("Incompatible whitening operator")
        # Inner dimensions are padded in the saved operands only. A zero
        # rank is represented by one all-zero packet and the isotropic term.
        p = max(8, _ceil(rank, 8) * 8) - rank
        U = np.pad(model.U_r_np, ((0, 0), (0, p)))
        self.left = a.upload(U.T, dev, dtype=np.float32)
        self.right = a.upload(U, dev, dtype=np.float32)
        self.scale = a.upload(np.pad(model.d_r_np, (0, p)), dev, dtype=np.float32)
        self.raw = a.upload(model.mu_raw_np, dev, dtype=np.float32)
        self.center = a.upload(model.mu_c_np, dev, dtype=np.float32)
        # Streaming scratch: one L2-sized panel, rounded down to a complete
        # output tile. Several panels may coexist; none scales with the DB.
        self.bytes = cuda.get_device_properties(dev).l2_cache_size
        self.rows = max(1, self.bytes // (4 * WIDTH * TILE)) * TILE

    def apply(self, x, eps, weights=None, inverse=None):
        p = _product(x, self.left)
        _launch(
            p,
            "scale_columns",
            "ppip",
            (_ceil(p.numel(), THREADS), 1),
            p,
            self.scale,
            len(self.scale),
            p.numel(),
        )
        y = _product(p, self.right)
        _launch(x, "combine", "ppffppi", (len(x), 1), x, y, self.iso, eps, weights, inverse, len(x))
        return y

    def queries(self, raw, frame_weights=None, linear=False):
        q = np.ascontiguousarray(raw, np.float32)
        if q.ndim not in (2, 3) or q.shape[-1] != WIDTH:
            raise ValueError("Incompatible query matrix")
        rows = q.reshape(-1, WIDTH)
        fin = np.isfinite(rows).all(axis=-1)
        if not np.all(fin):
            rows = np.where(fin[:, None], rows, np.float32(0.0))
        weights = None
        if frame_weights is not None:
            fw = np.asarray(frame_weights, np.float32)
            if fw.shape != q.shape[:-1]:
                raise ValueError("Inconsistent frame weights")
            fw = np.where(np.isfinite(fw), fw, np.float32(0.0))
            weights = a.upload(fw.reshape(-1), self.device)
        valid = a.empty(len(rows), device=self.device, dtype=np.bool_)
        # Leave large query matrices in output order, projecting one tile
        # at a time. The query-only batch size is hardware bounded.
        out = (
            a.empty(rows.shape, device=self.device, dtype=np.float32)
            if len(rows) > self.rows
            else None
        )
        for start in range(0, len(rows), self.rows):
            part = slice(start, start + self.rows)
            x = a.upload(rows[part], self.device)
            _launch(
                x,
                "prepare_queries",
                "ppppi",
                (len(x), 1),
                x,
                None if linear else self.raw,
                None if linear else self.center,
                valid[part],
                len(x),
            )
            y = self.apply(x, 0.0 if linear else 1.0e-8, None if weights is None else weights[part])
            if out is None:
                out = y
            else:
                out[part].copy_(y)
            del x, y
        if out is None:
            out = a.empty(rows.shape, device=self.device, dtype=np.float32)
        return out.reshape(q.shape), valid.reshape(q.shape[:-1])

    def block(self, blk):
        if getattr(blk, "_fm_cache", None) is None:
            blk._fm_cache = {}
        if self not in blk._fm_cache:
            blk._fm_cache[self] = Targets(blk, self)
        return blk._fm_cache[self]

    def gather(self, blk, indices):
        ids = np.asarray(indices, np.int64)
        result = np.empty((len(ids), WIDTH), np.float32)
        if ids.ndim != 1:
            raise ValueError("Expected one target ID per row")
        cb = a.upload(blk.pq_centroids, self.device, dtype=np.float32)
        for i in range(0, len(ids), self.rows):
            sl = slice(i, i + self.rows)
            codes = a.upload(blk.t_pq[ids[sl]], self.device, dtype=np.uint8)
            self.decode(codes, cb).download(result[sl])
        return result

    def decode(self, codes, centers, ids=None, inverse=None):
        m, g = codes.shape
        if not g or WIDTH % g or centers.shape != (g, 256, WIDTH // g) or codes.dtype != np.uint8:
            raise ValueError("Incompatible product-code shape")
        n = m if ids is None else len(ids)
        x = a.empty((n, WIDTH), device=self.device, dtype=np.float32)
        if not n:
            return x
        _launch(x, "decode_fold", "pppppii", (n, 1), codes, centers, self.center, x, ids, g, n)
        return self.apply(x, 1.0e-6, inverse=inverse)


class Targets:
    def __init__(self, blk, op):
        self.op = op
        self.device = op.device
        self.cb = a.upload(blk.pq_centroids, self.device, dtype=np.float32)
        self.tpq = a.upload(blk.t_pq, self.device, dtype=np.uint8)
        from ._execution import _drop
        _drop(blk.t_pq)
        self.n, self.groups = self.tpq.shape
        if (
            not 0 < self.n < 2**31
            or not self.groups
            or WIDTH % self.groups
            or self.cb.shape != (self.groups, 256, WIDTH // self.groups)
        ):
            raise ValueError("Unexpected target block geometry")
        self.inv_norm = None
        self.codes = blk.t_pq
        self.centers = blk.pq_centroids
        self.digests = None

    def _digest_priority(self, digests):
        if digests is None:
            return None
        h0, h1 = digests
        if self.digests is None or self.digests[0] is not h0 or self.digests[1] is not h1:
            if h0.shape != (self.n,) or h1.shape != (self.n,):
                raise ValueError("Inconsistent target digests")
            order = np.lexsort((h1, h0))
            ranks = np.empty(self.n, np.int32)
            ranks[order] = np.arange(self.n - 1, -1, -1, dtype=np.int32)
            self.digests = h0, h1, a.upload(ranks, self.device)
        return self.digests[-1]

    def _lookup_operands(self):
        if self.inv_norm is None:
            self.lookup_centers = a.upload(
                self.centers.transpose(0, 2, 1), self.device, dtype=np.float32
            )
            inv = a.empty(self.n, device=self.device, dtype=np.float32)
            for i in range(0, self.n, self.op.rows):
                part = slice(i, i + self.op.rows)
                self.op.decode(self.tpq[part], self.cb, inverse=inv[part])
            self.inv_norm = inv

    def _lookup(self, x):
        n = len(x)
        lut = a.empty((n, self.groups * 256), device=self.device, dtype=np.float32)
        _launch(
            x, "make_lookup", "pppi", (self.groups, n), x, self.lookup_centers, lut, self.groups
        )
        bias = _product(x, self.op.center.reshape(1, WIDTH))
        return lut, bias

    def _lookup_scores(self, lut, bias, transpose, inv):
        from .quantize import _PQ_CUDA_FN

        if _PQ_CUDA_FN is None:
            raise RuntimeError("CUDA product-code lookup unavailable")
        width = len(inv)
        scores = a.empty((len(lut), width), device=self.device, dtype=np.float32)
        st = cuda.current_stream(self.device)
        group = 16 if self.groups % 16 == 0 else 15
        rc = _PQ_CUDA_FN(
            len(lut),
            width,
            self.groups,
            group,
            _ptr(transpose),
            _ptr(lut),
            _ptr(scores),
            st.cuda_stream,
        )
        if rc:
            raise RuntimeError(f"Product-code lookup: CUDA error {rc}")
        _launch(
            scores,
            "adjust_cosine",
            "pppi",
            (_ceil(width, THREADS), len(lut)),
            bias,
            inv,
            scores,
            width,
        )
        return scores

    def dense(self, raw, k, return_scores=False, linear=False, digests=None):
        wq, valid = self.op.queries(raw, linear=linear)
        n = len(wq)
        k = max(0, min(int(k), self.n))
        ids = np.empty((n, k), np.int32)
        scores = np.empty((n, k), np.float32) if return_scores else None
        if n == 0 or k == 0:
            return (ids, scores) if return_scores else ids
        if linear:
            self._lookup_operands()
        rank = self._digest_priority(digests)
        # Keep the score panel and lookup table, separately, within L2.
        # Row limits also respect CUDA's 16-bit grid.y.
        width = min(self.n, self.op.rows)
        stride = max(width, self.groups * 256 if linear else 1)
        qr = max(1, min(65535, self.op.bytes // (4 * max(stride, 2 * k))))
        # Reuse a decoded panel across successive queries. Limit *all*
        # running lists to one cache capacity before rotating the loops.
        outer = qr * max(1, self.op.bytes // (qr * 8 * k))
        for origin in range(0, n, outer):
            end = min(n, origin + outer)
            ranges = [slice(i, min(i + qr, end)) for i in range(origin, end, qr)]
            best = [(None, None)] * len(ranges)
            for i in range(0, self.n, width):
                piece = slice(i, i + width)
                b = (
                    a.upload(self.codes[piece].T, self.device, dtype=np.uint8)
                    if linear
                    else self.op.decode(self.tpq[piece], self.cb)
                )
                for j, q in enumerate(ranges):
                    values = (
                        self._lookup_scores(*self._lookup(wq[q]), b, self.inv_norm[piece])
                        if linear
                        else _product(wq[q], b)
                    )
                    best[j] = _choose(values, k, i, best[j], valid[q], rank)
                    del values
                del b
            for j, q in enumerate(ranges):
                ids[q] = best[j][0].download()
                if return_scores:
                    scores[q] = best[j][1].download()
            del best
        return (ids, scores) if return_scores else ids
