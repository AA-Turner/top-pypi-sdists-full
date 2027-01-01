# <!-- @scry.entry
# id: code.photo-split-bed~744d58a6
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:photo-split", "photo-split", "topic:image-processing",
#        "image-processing", "drop-0269", "scope:agent-lib", "agent-lib",
#        "kind:code", "code", "scanner-lid", "seam-detection"]
# summary: >
#   Photo boxes for scans where the scanner lid shows around the prints,
#   which is nearly all of drop 0269. The lid is found by the darkest
#   channel (flat 255 on one scanner setting, 245 to 255 on the other), so
#   pale skies and walls count as print and are not clipped. Prints that
#   touch are cut along a white gap or a straight edge, with the rounded
#   corner notches as evidence; a bare edge with neither must leave a full
#   print on each side. Also: photo splitter, clipped sky, touching prints,
#   butted prints, bed mask, border flood fill, notch, spot check, P14 to
#   P29, lid_share.
# rationale: >
#   The grey threshold of the core splitter read pale sky as scanner white
#   and clipped it, and left touching prints merged; the originator's spot
#   check of 2026-12-28 failed on both.
# applies: >
#   changing how drop-0269 pages are split, tuning lid or seam thresholds,
#   fixing a clipped or merged print
# seeded_questions:
#   - "Why was the sky clipped from the top of a scanned photo?"
#   - "How are touching prints separated on the scanner lid?"
#   - "photo split lid level min channel rounded corner notch"
# implements:
#   - "design.drop-0269-photo-split~1f470546#3"
# depends_on:
#   - "code.photo-split-core~4e383660"
# @scry.entry.end -->
"""Split a scan by where the scanner lid shows.

apply(scan, path) replaces the core's cut, seam and trim passes when the
lid is visible at the page's edge. Work is done at half resolution.
"""
import numpy as np
from PIL import Image

from agent.lib import photo_split_core as core

LID = 252         # darkest-channel level of a flat white lid
LID_SHARE = 0.05  # share of the page's edge that must show lid
# half-resolution pixels (300 dpi scans: 1 px here is 2 px on the page)
PIECE = 125       # a smaller cluster is a speck or a shadow
GROW = 80         # most a box is given back past a cut
NARROW = 300      # no print is narrower than this
SPAN = 300        # a seam is at least this long
BARE = 400        # least width of both sides of a cut on an edge alone
PRINTED = 0.08    # share of a box that must be darker than the lid


def lid_level(dark):
    """The darkest value the lid shows at the page's edge."""
    my, mx = max(1, dark.shape[0] // 30), max(1, dark.shape[1] // 30)
    ring = np.concatenate([dark[:my].ravel(), dark[-my:].ravel(),
                           dark[:, :mx].ravel(), dark[:, -mx:].ravel()])
    lid = ring[ring >= 235]
    # a flat lid stays strict even when a pale print reaches the edge
    if not lid.size or np.median(lid) >= 254:
        return LID
    return min(LID, int(np.percentile(lid, 2)) - 1)


def _labels(mask, reach):
    """Runs of True pixels grouped into connected pieces: a list of
    pieces, each a list of (row, start, end). reach is 1 to also join
    runs that only meet at a corner."""
    parent, found = [], []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    previous = []
    for y in range(mask.shape[0]):
        current = []
        for x0, x1 in core.runs(mask[y]):
            label = len(parent)
            parent.append(label)
            current.append((x0, x1, label))
            found.append((y, x0, x1))
            for p0, p1, other in previous:
                if p0 < x1 + reach and x0 < p1 + reach:
                    a, b = find(label), find(other)
                    if a != b:
                        parent[b] = a
        previous = current
    pieces = {}
    for label, run in enumerate(found):
        pieces.setdefault(find(label), []).append(run)
    return list(pieces.values())


def lid_mask(white):
    """White that reaches the page's edge; white inside a print is not lid."""
    h, w = white.shape
    lid = np.zeros_like(white)
    for piece in _labels(white, 1):
        if any(y in (0, h - 1) or x0 == 0 or x1 == w for y, x0, x1 in piece):
            for y, x0, x1 in piece:
                lid[y, x0:x1] = True
    return lid


def clusters(fg, floor=PIECE):
    """Connected pieces of print: (x0, y0, x1, y1) and the mask within."""
    out = []
    for piece in _labels(fg, 0):
        x0 = min(r[1] for r in piece)
        x1 = max(r[2] for r in piece)
        y0 = piece[0][0]
        y1 = max(r[0] for r in piece) + 1
        if min(x1 - x0, y1 - y0) < floor:
            continue
        mask = np.zeros((y1 - y0, x1 - x0), dtype=bool)
        for y, a, b in piece:
            mask[y - y0, a - x0:b - x0] = True
        out.append(((x0, y0, x1, y1), mask))
    return out


def _notch(open_, col):
    """How far the outline dips into the top edge at col: the mark two
    rounded corners leave where prints meet."""
    top = open_[:80]
    depth = np.where(top.all(axis=0), len(top), np.argmin(top, axis=0))
    at = depth[max(0, col - 12):col + 13]
    near = np.concatenate([depth[max(0, col - 60):max(0, col - 15)],
                           depth[col + 16:col + 61]])
    if not at.size or not near.size:
        return 0.0
    return float(at.max() - np.median(near))


def _measure(open_, gray):
    """For every column: the share of rows with a straight step, the share
    with lid near it, and the rows that have print on both sides."""
    h, n = open_.shape
    fg = ~open_
    hit = np.zeros((h, n), dtype=bool)
    hit[:, 1:-2] = np.abs(gray[:, 3:] - gray[:, :-3]) > core.SEAM_STEP
    hit = hit | np.roll(hit, 1, 1) | np.roll(hit, -1, 1)
    at = np.arange(n)
    both = fg[:, np.maximum(at - 9, 0)] & fg[:, np.minimum(at + 9, n - 1)]
    rows_both = both.sum(axis=0)
    count = np.maximum(rows_both, 1)
    rows = np.arange(h)
    step = np.zeros(n)
    for slope in np.linspace(-core.SEAM_SLOPE, core.SEAM_SLOPE, 9):
        off = np.rint((rows - h / 2) * slope).astype(int)
        cols = np.clip(at[None, :] + off[:, None], 0, n - 1)
        step = np.maximum(step, (hit[rows[:, None], cols] & both).sum(axis=0)
                          / count)
    total = np.pad(np.cumsum(open_, axis=1, dtype=np.int32), ((0, 0), (1, 0)))
    wide = total[:, np.minimum(at + 6, n)] > total[:, np.maximum(at - 5, 0)]
    reach = (wide & both).sum(axis=0) / count
    step[rows_both < SPAN] = 0
    reach[rows_both < SPAN] = 0
    return step, reach, both


def _is_seam(gap, step, stand, notches, narrow_side):
    low, high = sorted(notches)
    return (gap >= 0.6
            or (step >= 0.75 and stand >= 0.3 and (high >= 8 or gap >= 0.15))
            or (low >= 10 and step >= 0.6 and stand >= 0.3)
            or (low >= 6 and step >= 0.6 and stand >= 0.4)
            # an edge with no notch and no gap may be inside a picture, so
            # both sides must be a full print wide
            or (narrow_side >= BARE and ((step >= 0.95 and stand >= 0.25)
                                         or (step >= 0.92 and stand >= 0.3)
                                         or (step >= 0.83 and stand >= 0.55))))


def _seams(open_, gray):
    """(score, column) of each place a vertical cut may go."""
    h, n = open_.shape
    if n < 2 * NARROW or h < SPAN:
        return []
    step, reach, both = _measure(open_, gray)
    typical = float(np.median(step[NARROW:n - NARROW + 1]))
    # the straightest edges and the whitest gaps, tried separately so that
    # one kind cannot crowd out the other
    picks = []
    for score in (step, reach):
        near = []
        for c in NARROW + np.argsort(-score[NARROW:n - NARROW], kind="stable"):
            if len(near) == 5:
                break
            if not any(abs(c - t) <= 20 for t in near):
                near.append(int(c))
        picks += near
    out, tried = [], []
    for c in picks:
        if any(abs(c - t) <= 6 for t in tried):
            continue
        tried.append(c)
        rows = both[:, c]
        if rows.sum() < SPAN:
            continue
        gap = (core._path_share(open_[rows, c - 5:c + 6])
               if reach[c] > 0.15 else 0.0)
        value = float(step[c])
        stand = value - typical
        notches = (_notch(open_, c), _notch(open_[::-1], c))
        if _is_seam(gap, value, stand, notches, min(c, n - c)):
            out.append((gap + value + stand + min(max(notches), 40) / 40, c))
    return out


def _cut(mask, gray, x, y, depth=0):
    """Leaf boxes of one cluster, cutting at its best seam first."""
    rows = np.flatnonzero(mask.mean(axis=1) >= 0.03) if mask.size else []
    cols = np.flatnonzero(mask.mean(axis=0) >= 0.03) if mask.size else []
    if not len(rows) or not len(cols):
        return []
    y0, y1, x0, x1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
    mask, gray = mask[y0:y1, x0:x1], gray[y0:y1, x0:x1]
    x, y = x + x0, y + y0
    found = [(score, 0, c) for score, c in _seams(~mask, gray)]
    found += [(score, 1, c) for score, c in _seams(~mask.T, gray.T)]
    if not found or depth > 6:
        return [[x, y, x + mask.shape[1], y + mask.shape[0]]]
    _, axis, at = max(found)
    if axis == 0:
        halves = [(mask[:, :at], gray[:, :at], x, y),
                  (mask[:, at:], gray[:, at:], x + at, y)]
    else:
        halves = [(mask[:at], gray[:at], x, y),
                  (mask[at:], gray[at:], x, y + at)]
    out = []
    for part, part_gray, px, py in halves:
        for (a0, b0, a1, b1), piece in clusters(part):
            out += _cut(piece, part_gray[b0:b1, a0:a1], px + a0, py + b0,
                        depth + 1)
    return out


def _grow(boxes, fg):
    """Prints are not aligned, so a cut across a whole cluster can take a
    strip off a neighbour. Give each box back the print just outside it."""
    taken = np.zeros_like(fg)
    for x0, y0, x1, y1 in boxes:
        taken[y0:y1, x0:x1] = True
    h, w = fg.shape
    for box in boxes:
        for side, step in ((0, -1), (1, -1), (2, 1), (3, 1)):
            for _ in range(GROW):
                x0, y0, x1, y1 = box
                line = box[side] + (step if step < 0 else 0)
                if not 0 <= line < (w if side % 2 == 0 else h):
                    break
                at = ((slice(y0, y1), line) if side % 2 == 0
                      else (line, slice(x0, x1)))
                if (fg[at] & ~taken[at]).mean() < 0.5:
                    break
                taken[at] = True
                box[side] += step


def apply(scan, path):
    """Set scan['boxes'] from the lid. False, with the scan untouched, for
    a camera photo or a scanner page that shows no lid."""
    if scan["whole"]:
        return False
    with Image.open(path) as im:
        im = im.convert("RGB")
        dark = np.asarray(im).min(axis=2)
        W, H = im.size
        h, w = H // 2, W // 2
        gray = np.asarray(im.convert("L").resize((w, h)), dtype=np.float32)
    level = lid_level(dark)
    even = dark[:h * 2, :w * 2]
    # any lid pixel of the four keeps a gap one page pixel wide
    white = (even >= level).reshape(h, 2, w, 2).any(axis=(1, 3))
    ring = np.concatenate([white[:3].ravel(), white[-3:].ravel(),
                           white[:, :3].ravel(), white[:, -3:].ravel()])
    if ring.mean() < LID_SHARE:
        if tuple(sorted((W, H))) in core.PAGE_SIZES:
            return False
        # not a whole page and no lid at its edge: one print fills the file
        scan["boxes"] = [[0.0, 0.0, float(W), float(H)]]
        return True
    fg = ~lid_mask(white)
    boxes = []
    for (x0, y0, x1, y1), mask in clusters(fg):
        boxes += _cut(mask, gray[y0:y1, x0:x1], x0, y0)
    _grow(boxes, fg)
    half = even[::2, ::2]

    def printed(b):
        part = half[b[1]:b[3], b[0]:b[2]]
        return (min(b[2] - b[0], b[3] - b[1]) >= PIECE
                and (part < level - 10).mean() >= PRINTED)

    boxes = [[float(min(v * 2, limit)) for v, limit in zip(b, (W, H, W, H))]
             for b in boxes if printed(b)]
    if not boxes:
        return False
    scan["boxes"] = core._reading_order(boxes, H)
    return True
