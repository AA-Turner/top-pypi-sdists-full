"""Columnar spherical reductions in canonical per-locus seed order."""
from __future__ import annotations
import math
import numpy as np


def canonical(starts, d0, d1, weight, eligible):
    """Per row and digest, take the first occurrence of the greatest weight."""
    row = np.repeat(np.arange(len(starts)-1), np.diff(starts))
    pos = np.flatnonzero(eligible)
    ix = pos[np.lexsort((-weight[pos], d1[pos], d0[pos], row[pos]))]
    prev, cur = ix[:-1], ix[1:]
    first = ((row[prev] != row[cur]) | (d0[prev] != d0[cur]) | (d1[prev] != d1[cur]))
    keep = ix[np.r_[True, first][:len(ix)]]
    return row[keep], keep


def tiles(row, n, dim):
    """Group by actual row width; no artificial zero seeds enter a sum.

    Bound each stack by the storage of a square projection, or one full
    locus if larger. This only partitions independent rows.
    """
    count = np.bincount(row, minlength=n)
    ptr = np.cumsum(count) - count
    order = np.argsort(count, kind='stable')
    for width, size in zip(*np.unique(count, return_counts=True)):
        idx, order = order[:size], order[size:]
        if not width:
            continue
        batch = max(1, dim*dim // (width * max(dim, width)))
        shift = np.arange(width)
        for a in range(0, size, batch):
            ids = idx[a:a+batch]
            yield ids, ptr[ids, None] + shift


def apply_tiles(owner, n, dim, apply):
    """Run independent loci, not slices of the feature dimension.

    Each worker has one tile, all writes are to disjoint output rows,
    and a tile uses the same BLAS shapes as the serial iteration.
    """
    from concurrent.futures import ThreadPoolExecutor
    from ._host_arrays import lib
    count = getattr(lib, 'omp_get_max_threads', None)
    workers = max(1, count()) if count is not None else 1
    policy = np.geterr()
    if workers == 1 or np.geterrcall() is not None:
        for work in tiles(owner, n, dim):
            apply(*work)
        return
    with ThreadPoolExecutor(max_workers=workers) as pool:
        def run(chunk):
            with np.errstate(**policy):
                apply(*chunk)
        # Consume at most one round of work per worker. Do not retain
        # every slot table in the host queue for very large alignments.
        from itertools import islice
        chunks = iter(tiles(owner, n, dim))
        while batch := list(islice(chunks, workers)):
            list(pool.map(run, batch))


def prototypes(starts, weights, inverse, d0, d1, matrix, maximum):
    """Sparse spherical-Henikoff prototype slots, major axis first."""
    n, dim = len(starts)-1, matrix.shape[1]
    owner, ix = canonical(starts, d0[inverse], d1[inverse], weights, weights > 1e-6)
    keep = np.zeros(len(ix), dtype=bool)
    def eligible_rows(_, slot):
        u = matrix[inverse[ix[slot]]].astype(np.float64)
        norms = np.linalg.norm(u, axis=-1)
        keep[slot] = np.isfinite(norms) & (norms > 1e-6)
    apply_tiles(owner, n, dim, eligible_rows)
    owner, ix = owner[keep], ix[keep]
    k = min(maximum, np.bincount(owner).max(initial=0))
    vectors = np.full((k, n), -1, dtype=np.int64)
    charges = np.zeros((k, n), dtype=np.float32)
    def construct(rows, slot):
        selected = ix[slot]
        ids, mass = inverse[selected], weights[selected]
        u = matrix[ids].astype(np.float64)
        sim = np.maximum(0., u @ u.swapaxes(1, 2))
        den = np.maximum(1., np.sum(sim * sim, axis=-1))
        quality = np.rint((mass / den) * 1e12)
        # Rows are already in ascending digest order. Stable ties keep it.
        rank = np.argsort(-quality, axis=1, kind='stable')[:, :k]
        order = np.take_along_axis(ids, rank, axis=1)
        scale = np.take_along_axis(mass, rank, axis=1) / np.maximum(1e-8, mass.max(axis=1))[:,None]
        used = order.shape[1]
        vectors[:used, rows] = order.T
        charges[:used, rows] = np.sqrt(scale.T)
    apply_tiles(owner, n, dim, construct)
    return vectors, charges


def query_rows(barycenter, matrix, indices, scales):
    """Represent a locus/slot by a column in the unique query bank.

    Selection is over target rows, not a dense slot × locus × feature tensor.
    Keep the reference first byte-identical occurrence in slot-major order,
    including distinct signed zeros. No hashing is assumed collision-free.
    """
    n, dim = barycenter.shape
    slots = indices.shape[0]
    if slots == 0:
        return barycenter, None, None
    charges = np.concatenate((np.ones(n, np.float32), scales.reshape(-1)))
    present = np.flatnonzero(indices.ravel() >= 0)
    # A repeated target may have different masses at different loci.
    # Only its lookup is shared; its coefficient stays in the slot.
    ids, first, expansion = np.unique(indices.ravel()[present], return_index=True, return_inverse=True)
    rank = np.argsort(first)
    key = np.empty_like(rank)
    key[rank] = np.arange(len(rank))
    points = np.empty((n+len(rank), dim), np.float32)
    points[:n] = barycenter
    np.take(matrix, ids[rank], axis=0, out=points[n:])
    active = np.flatnonzero(np.linalg.norm(points, axis=1) > 1e-6)
    if not len(active):
        full = np.zeros((len(charges), dim), np.float32)
        full[:n] = barycenter
        full[n+present] = matrix[indices.ravel()[present]]
        return full, charges, np.arange(len(charges), dtype=np.int64)
    seen = {}
    remap = np.full(len(points), -1, dtype=np.int64)
    unique = []
    for r in active:
        raw = points[r].tobytes()
        row = seen.setdefault(raw, len(seen))
        remap[r] = row
        if row == len(unique):
            unique.append(r)
    source = np.full(len(charges), -1, dtype=np.int64)
    source[:n] = remap[:n]
    source[n+present] = remap[n+key[expansion.reshape(-1)]]
    return points[unique], charges, source


def norms(x):
    # A single-vector norm is BLAS dot, unlike NumPy's axis reduction.
    return np.sqrt(np.fromiter((v.dot(v) for v in x), dtype=np.float64, count=len(x)))


def profile(starts, block, target, weight, digests):
    d0 = np.empty(len(target), np.uint64)
    d1 = np.empty_like(d0)
    for b in np.unique(block):
        a = np.flatnonzero(block == b)
        d0[a], d1[a] = digests[b][0][target[a]], digests[b][1][target[a]]
    owner, take = canonical(starts, d0, d1, weight, np.isfinite(weight) & (weight > 1e-9))
    return owner, block[take], target[take], weight[take]


def layers(plan, databases, models, cal):
    """Whiten precisely the unique subject set, in increasing local-id order."""
    owner, blocks, targets, weights = plan
    inv = np.empty(len(targets), np.intp)
    phi = np.ones(len(targets), np.float64)
    length = np.empty(len(targets), np.float64)
    mats = [[] for _ in models]
    base = 0
    for b in np.unique(blocks):
        a = np.flatnonzero(blocks == b)
        t = targets[a]
        ids, pos = np.unique(t, return_inverse=True)
        inv[a] = base + pos.reshape(-1)
        base += len(ids)
        view = databases[0].blocks[b]
        gate = view.get_target_fold_gate(cal) if getattr(view, 'has_tok_store', False) else None
        if gate is not None:
            phi[a] = gate[t]
        length[a] = view.t_offsets[t+1] - view.t_offsets[t]
        for out, db, model in zip(mats, databases, models):
            out.append(model.whiten_targets_by_idx(db.blocks[b], ids, device='cpu'))
    def stack(xs, model):
        if not xs:
            return np.empty((0, model.dim), dtype=np.float32)
        return xs[0] if len(xs) == 1 else np.concatenate(xs)
    return [stack(xs, model) for xs, model in zip(mats, models)], inv, phi, length


def _weighted(sums):
    # Python uses compensated summation on some platforms. Keep the
    # interpreter's scalar sum, including its version-dependent rounding.
    return np.fromiter(map(sum, sums.tolist()), np.float64, count=len(sums))


def whitened(owner, weights, inv, phi, length, vectors, queries, valid, confidence, sizes, mu, cal, *, frame=False):
    """Return the ordered direction sums and the four normalization terms.

    Each BLAS product has exactly the same dimensions and operand strides
    as its per-locus counterpart. No padding, lower-rank approximation, or
    cross-locus reduction. If there are two depths their *Gram matrices*
    are averaged before taking the positive part.
    """
    n, dim = queries[0].shape
    reliability = np.where(valid & np.isfinite(confidence),
                           np.clip((confidence - mu) / max(1e-6, cal-mu), 0., 1.), 0.)
    v = vectors[0]
    eligible = np.isfinite(v).all(axis=1)
    for i in range(0, len(v), dim):
        eligible[i:i+dim] &= norms(v[i:i+dim].astype(np.float64)) > 1e-6
    effective = weights * phi
    ok = eligible[inv] & np.isfinite(phi) & np.isfinite(length) & np.isfinite(effective) & (effective > 1e-12)
    owner, inv, phi, length, effective = (a[ok] for a in (owner, inv, phi, length, effective))
    mapped = [np.array(x, dtype=np.float32, copy=True) for x in queries]
    gate, span = reliability.copy(), sizes.copy()
    mass = np.zeros(n, np.float64)
    sq_total = np.zeros_like(mass)
    def direction(rows, loc):
        ids = inv[loc]
        sim = None
        for table in vectors:
            u = table[ids].astype(np.float64)
            gram = u @ u.swapaxes(1,2)
            sim = gram if sim is None else .5 * (sim + gram)
        positive = np.maximum(0., sim)
        red = np.maximum(1., np.sum(positive * positive, axis=-1))
        w = effective[loc] / red
        ws = _weighted(w)
        wg = _weighted(w * phi[loc])
        wl = _weighted(w * length[loc])
        phi0 = reliability[rows]
        total = phi0 + ws
        ratio = phi0 / total
        theta = w / total[:,None]
        sq = ratio * ratio
        for j in range(theta.shape[1]):
            sq += theta[:,j] * theta[:,j]
        mass[rows], sq_total[rows] = ws, sq
        for depth, (table, query, out) in enumerate(zip(vectors, queries, mapped)):
            v0 = np.where(valid[rows,None], query[rows].astype(np.float64), 0.)
            acc = ratio[:,None] * v0
            # Addition in ascending digest order, not a tree reduction.
            for j in range(ids.shape[1]):
                acc += theta[:,j,None] * table[ids[:,j]]
            rn = norms(acc)
            live = rn > 1e-12
            if frame:
                # The per-frame estimator returns a null direction on
                # cancellation. The protein estimator retains its query
                # direction at the final layer, not at the middle layer.
                live &= np.isfinite(rn) & (sq > 1e-18)
            if depth or frame:
                out[rows[~live]] = 0.
            out[rows[live]] = acc[live] / rn[live,None]
            if not depth:
                coh = np.where(live, np.minimum(1., rn), 0.)
                gamma = np.where(live & (sq > 1e-18), np.minimum(1., rn / np.sqrt(sq)), 0.)
                gate[rows] = np.minimum(1., gamma * ((phi0*phi0 + wg) / total))
                span[rows] += coh * (1.-ratio) * np.maximum(0., wl/ws - sizes[rows])
    apply_tiles(owner, n, dim, direction)
    return mapped, gate, span, mass, sq_total


def raw(plan, database, model, query, lengths, confidence, cal, mu):
    """Decode ordered product codes once per worker and normalize each query."""
    from ._host_arrays import raw_moments
    n, dim = query.shape
    owner, blocks, targets, weights = plan
    if not len(owner):
        return query.copy(), lengths.copy(), confidence.copy()
    ptr = np.r_[np.int64(0), np.cumsum(np.bincount(owner, minlength=n), dtype=np.int64)]
    codes = None
    phi = np.ones(len(targets), np.float64)
    size = np.empty(len(targets), np.float64)
    for b in np.unique(blocks):
        bb = database.blocks[b]
        table = getattr(bb, 't_pq', None)
        cb = getattr(bb, 'pq_centroids', None)
        if table is None or cb is None or table.ndim != 2 or table.dtype != np.uint8:
            return None
        if codes is None:
            book = cb
            codes = np.empty((len(owner), table.shape[1]), np.uint8)
        elif table.shape[1] != codes.shape[1] or not np.array_equal(book, cb):
            return None
        sel = np.flatnonzero(blocks == b)
        t = targets[sel]
        codes[sel] = table[t]
        gate = bb.get_target_fold_gate(cal) if getattr(bb, 'has_tok_store', False) else None
        if gate is not None:
            phi[sel] = gate[t]
        size[sel] = bb.t_offsets[t+1] - bb.t_offsets[t]
    moments = raw_moments(ptr, codes, book, weights, phi, size)
    if moments is None or moments[0].shape[1] != dim:
        return None
    acc, stats = moments
    mean = np.asarray(model.mu_raw_np, dtype=np.float64)
    out = np.array(query, copy=True)
    span = lengths.copy()
    gate = confidence.copy()
    if not (math.isfinite(cal) and math.isfinite(mu) and np.isfinite(mean).all()):
        return out, span, gate
    q = np.ascontiguousarray(query, dtype=np.float64)
    has = np.isfinite(q).all(axis=1) & (norms(q) > 1e-6)
    den = max(1e-6, cal-mu)
    p = np.where(has, np.clip((confidence-mu) / den, 0., 1.), 0.)
    mass, weighted, extent, squares = stats.T
    total = mass + p
    ok = (np.isfinite(lengths) & np.isfinite(confidence) & np.isfinite(total)
          & (total > 1e-9) & np.isfinite(mass) & (mass > 1e-9))
    denominator = np.where(ok, total, 1.)
    share = p / denominator
    centered = q - mean
    radius = norms(centered)
    good = has & np.isfinite(radius) & (radius > 1e-8)
    centered[~good] = 0.
    centered /= np.where(good, radius, 1.)[:,None]
    direction = acc / denominator[:,None]
    direction[has] += share[has,None] * centered[has]
    norm = norms(direction)
    sq = share*share + squares / (denominator*denominator)
    ok &= np.isfinite(norm)
    cancelled = (norm <= 1e-12) | (sq <= 1e-18)
    gate[ok & cancelled] = mu
    ok &= ~cancelled
    gamma = np.minimum(1., norm / np.sqrt(np.where(ok, sq, 1.)))
    direction /= np.where(ok, norm, 1.)[:,None]
    updated = mu + np.minimum(1., gamma * ((p*p+weighted)/denominator)) * den
    longer = np.maximum(0., extent / np.where(ok, mass, 1.) - lengths)
    effective = lengths + np.minimum(1., norm) * (1.-share) * longer
    ok &= np.isfinite(updated) & np.isfinite(effective) & np.isfinite(direction).all(axis=1)
    out[ok] = (mean + direction[ok]).astype(np.float32)
    span[ok] = effective[ok]
    gate[ok] = updated[ok]
    return out, span, gate

def windows(records, digests):
    """Collapse repeated digests per translated window in the reference order."""
    indptr = np.r_[0, np.cumsum([len(row) for row in records], dtype=np.int64)]
    slots = np.empty(indptr[-1], dtype=[('block', '<i4'), ('target', '<i4'), ('weight', '<f8')])
    for i, row in enumerate(records):
        slots[indptr[i]:indptr[i+1]] = [s[1:] for s in row]
    return profile(indptr, slots['block'], slots['target'], slots['weight'], digests)


def white_frames(plan, seed_map, query, valid, sizes, confidence, mu, cal):
    """One depth, not a dual-depth protein Gram average.

    Keep the original whitening population (including seeds on windows
    that weren't updated). Only references to its output are compacted.
    """
    owner, block, target, weights = plan
    out = np.array(query, dtype=np.float32, copy=True)
    span = sizes.copy()
    conf = confidence.copy()
    if not len(owner):
        return out, span, conf
    keys, inv = np.unique((block.astype(np.int64) << 32) | target, return_inverse=True)
    inv = inv.reshape(-1)
    entries = [seed_map.get((k >> 32, k & 0xffffffff)) for k in keys.tolist()]
    missing = np.array([e is None for e in entries], dtype=bool)
    x = np.empty((len(entries), query.shape[1]), np.float32)
    phi = np.empty(len(entries), np.float64)
    length = np.empty_like(phi)
    for i, ent in enumerate(entries):
        if ent is not None:
            x[i], phi[i], length[i] = ent
        else:
            x[i], phi[i], length[i] = 0., 0., 0.
    ok = ~missing[inv]
    active = np.isfinite(sizes) & np.isfinite(confidence) & math.isfinite(mu) & math.isfinite(cal)
    ok &= active[owner]
    # Invalid input only changes the confidence if there were eligible seeds.
    invalid = owner[~active[owner]]
    span[invalid] = np.where(np.isfinite(sizes[invalid]), sizes[invalid], 0.)
    conf[invalid] = mu
    if not np.any(ok):
        return out, span, conf
    indices = inv[ok]
    mapped, gate, extent, mass, _ = whitened(
        owner[ok], weights[ok], indices, phi[indices], length[indices], [x], [query],
        valid, confidence, sizes, mu, cal, frame=True)
    retain = mass > 1e-9
    out[retain] = mapped[0][retain]
    conf[retain] = mu + gate[retain] * max(1e-6, cal-mu)
    span[retain] = extent[retain]
    return out, span, conf


def update_frames(jobs, spans, digests, raw_layers, seed_maps, cal, mu, scalar):
    """Apply raw and standardized observations to their original output slots.

    Each job has one dominant frame. The midpoint and terminal layers share
    its ordered records, but not their own redundancy matrices. A repaired
    observation may also have a distinct unrounded standardized confidence.
    """
    if not jobs:
        return
    slot, frame, confidence, white_conf, records, raw_out, white_out, projected, conf_out = zip(*jobs)
    plan = windows(records, digests)
    sizes = np.asarray([spans[i] / 3. for i in slot], dtype=np.float64)
    confidence = np.asarray(confidence, dtype=np.float64)
    white_conf = np.asarray(white_conf, dtype=np.float64)
    for depth, (db, model) in enumerate(raw_layers):
        if db is None or model is None:
            continue
        obs = np.stack([v[depth][d] for v, d in zip(raw_out, frame)])
        estimate = raw(plan, db, model, obs, sizes, confidence, cal, mu)
        if estimate is None:
            estimate = list(zip(*(scalar(q, float(size), float(cf), rec, db, model, cal, mu)
                for q, size, cf, rec in zip(obs, sizes, confidence, records))))
        vectors, lengths, weights = estimate
        for i, d in enumerate(frame):
            raw_out[i][depth][d] = vectors[i]
        if depth == 0:
            final_length, final_conf = lengths, weights
        if projected[0][depth] is not None:
            q = np.stack([a[depth][0] for a in projected])
            valid = np.asarray([a[depth][1] for a in projected], dtype=bool)
            mapped, extent, conf = white_frames(plan, seed_maps[depth], q, valid, sizes, white_conf, mu, cal)
            for i, d in enumerate(frame):
                white_out[i][depth][d] = mapped[i]
            if depth == 0:
                final_length, final_conf = extent, conf
    for i, d in enumerate(frame):
        conf_out[i][d] = final_conf[i]
        spans[slot[i]] = max(spans[slot[i]], int(round(3. * final_length[i])))
