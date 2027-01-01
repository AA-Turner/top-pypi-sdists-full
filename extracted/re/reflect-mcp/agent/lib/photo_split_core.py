# <!-- @scry.entry
# id: code.photo-split-core~4e383660
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:photo-split", "photo-split", "topic:image-processing",
#        "image-processing", "drop-0269", "scope:agent-lib", "agent-lib",
#        "kind:code", "code", "connected-components", "gap-aware-cut"]
# summary: >
#   Procedural photo-box detection for scans holding several prints
#   (drop 0269 design section 3): 1000 px analysis copy, scanner white
#   from the border ring, ink mask with gradient edges, run-length
#   connected components in numpy + union-find, then a cut pass that
#   splits a merged box along a near-white band or a thin, tilted or
#   shadowed gap, then a seam pass that splits prints that touch along
#   the straight full-span step between them and rejoins slivers. trim()
#   drops blank margins, scraps and bare glass. A camera photo or screen
#   image is one box and is never cut or cropped. On a scan where the
#   scanner lid shows, photo_split_bed replaces the cut, seam and trim
#   passes, which remain for pages without one. Also: photo splitter,
#   scan split, merged prints, touching prints, butted edges, seam
#   detection, contact sheet grid, gap path, is_scan, reading order,
#   PIL numpy.
# rationale: >
#   The measured prototype merged two prints across a 15 px gap; the
#   cut pass recovers such merges without a paid vision call.
# applies: >
#   splitting a multi-photo scan, tuning how touching prints are told apart, detecting photo boxes on scanner
#   white, cutting a merged box along a white gap, cropping prints at
#   full resolution
# seeded_questions:
#   - "How does the drop-0269 splitter find photo boxes?"
#   - "How does the gap-aware cut pass split a merged box?"
#   - "photo split connected components numpy union-find"
#   - "why did two photos merge into one box"
#   - "How does the splitter separate prints that touch?"
#   - "seam pass straight edge between touching photos"
# implements:
#   - "design.drop-0269-photo-split~1f470546#3"
# @scry.entry.end -->
"""Procedural core of the drop-0269 photo splitter (design section 3).

bright_line() finds a thin gap between prints. is_scan() keeps camera
photos whole.

PIL + numpy only. analyze() finds photo boxes on the analysis copy;
cut_pass() splits merged boxes along near-white bands; seam_pass()
splits prints that touch, along their straight edge; trim() drops
blank margins; crops() cuts
each box from the full-resolution original with a 0.4% margin.
"""
import numpy as np
from PIL import Image

WORK = 1000          # long side of the analysis copy
DELTA = 12           # gray levels below scanner white = ink
EDGE = 10            # gradient magnitude that counts as a photo edge
MIN_AREA = 0.005     # component area fraction floor
MIN_SIDE = 0.08      # bbox side fraction floor
MARGIN = 0.004       # crop margin fraction
BAND_WHITE = 0.98    # near-white fraction a cut band must reach
BAND_MIN = 1         # min band thickness in analysis px (a 4 px gap at
                     # 3300 px is ~1 px after downscale + JPEG blur)
LINE_DELTA = 95      # a shadowed gap can be this far below scanner white
LINE_WHITE = 0.95    # share of a gap path that must be that bright
PART_INK = 0.02      # min dark-ink fraction each cut part must keep
# short, long side of letter and A4 scanner pages at 300 dpi
PAGE_SIZES = {(2550, 3300), (2480, 3508), (2550, 3509), (2544, 3504)}
SMALL_SIDE = 800     # a short side below this is no scanned page
TRIM_INK = 0.1       # a row/column this empty at a box edge is margin
PART_AREA = 0.2      # min fraction of the box each cut part must keep
                     # (a gap separates two prints, not a sliver)
SEAM_STEP = 14       # gray step across 4 half-res px that counts
SEAM_SHARE = 0.85    # share of the box's span a straight step must cover
SEAM_SLOPE = 0.02    # prints lie at most this far off square
SEAM_STANDS = 0.2    # and it must beat the typical column by this much
                     # (in gravel or leaves every column steps)
# shares of the page's long side (3300 px = 11 in at 300 dpi)
SEAM_PART = 950 / 3300   # a seam cut leaves no part narrower than this
SLIVER = 650 / 3300      # a narrower piece is no print
SCRAP = 250 / 3300       # a box this narrow is margin or shadow, dropped
BLANK = 0.03             # a box with less content than this is bare glass


def runs(mask_row):
    idx = np.flatnonzero(np.diff(np.concatenate(([0], mask_row.view(np.int8), [0]))))
    return list(zip(idx[::2], idx[1::2]))


def components(mask):
    """Run-length connected components, 8-connectivity, union-find."""
    h, w = mask.shape
    parent = []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    prev = []
    boxes = {}
    areas = {}
    for y in range(h):
        cur = []
        for x0, x1 in runs(mask[y]):
            lab = len(parent)
            parent.append(lab)
            cur.append((x0, x1, lab))
            boxes[lab] = [x0, y, x1, y + 1]
            areas[lab] = x1 - x0
            for px0, px1, plab in prev:
                if px0 < x1 and x0 < px1:
                    union(lab, plab)
        prev = cur
    out = {}
    for lab in range(len(parent)):
        r = find(lab)
        b = boxes[lab]
        if r not in out:
            out[r] = [b[0], b[1], b[2], b[3], 0]
        o = out[r]
        o[0] = min(o[0], b[0]); o[1] = min(o[1], b[1])
        o[2] = max(o[2], b[2]); o[3] = max(o[3], b[3])
        o[4] += areas[lab]
    return list(out.values())


def dilate(m, it=1):
    for _ in range(it):
        m2 = m.copy()
        m2[1:, :] |= m[:-1, :]; m2[:-1, :] |= m[1:, :]
        m2[:, 1:] |= m[:, :-1]; m2[:, :-1] |= m[:, 1:]
        m = m2
    return m


def _reading_order(boxes, H):
    boxes.sort(key=lambda b: (round(b[1] / (0.1 * H)), b[0]))
    return boxes


def is_scan(im):
    """False for a camera photo or a screen image: it is one picture,
    so it is never split or cropped. Scanner pages (letter or A4 at
    300 dpi) and files with no camera or screen marks are scans."""
    if tuple(sorted(im.size)) in PAGE_SIZES:
        return True
    if min(im.size) < SMALL_SIDE:
        return False
    make = str(im.getexif().get(0x010F, "")).strip("\x00 ")
    if make:
        return "EPSON" in make.upper()
    return round(float(im.info.get("dpi", (0, 0))[0])) not in (72, 96)


def analyze(path):
    """Find photo boxes. Returns dict with size, white, scale, gray,
    boxes (full-resolution coords, reading order) and whole (True for a
    picture that is not a scan: its one box is the full frame)."""
    with Image.open(path) as im:
        whole = not is_scan(im)
        im = im.convert("RGB")
        W, H = im.size
        full = np.asarray(im.convert("L"))
        scale = WORK / max(W, H)
        small = im.resize((max(1, round(W * scale)), max(1, round(H * scale))))
    g = np.asarray(small.convert("L"), dtype=np.float32)
    h, w = g.shape
    ring = np.concatenate([g[0:3, :].ravel(), g[-3:, :].ravel(),
                           g[:, 0:3].ravel(), g[:, -3:].ravel()])
    white = float(np.percentile(ring, 85))
    gy, gx = np.gradient(g)
    mag = np.hypot(gx, gy)
    mask = dilate((g < white - DELTA) | (mag > EDGE), 1)
    boxes = []
    for x0, y0, x1, y1, area in components(mask):
        if area < MIN_AREA * h * w:
            continue
        if (x1 - x0) < MIN_SIDE * w or (y1 - y0) < MIN_SIDE * h:
            continue
        boxes.append([x0 / scale, y0 / scale, x1 / scale, y1 / scale])
    merged = []
    for b in sorted(boxes, key=lambda b: -(b[2] - b[0]) * (b[3] - b[1])):
        for i, m in enumerate(merged):
            ix0, iy0 = max(b[0], m[0]), max(b[1], m[1])
            ix1, iy1 = min(b[2], m[2]), min(b[3], m[3])
            inter = max(0, ix1 - ix0) * max(0, iy1 - iy0)
            ab = (b[2] - b[0]) * (b[3] - b[1])
            am = (m[2] - m[0]) * (m[3] - m[1])
            if inter > 0.6 * min(ab, am):
                merged[i] = [min(b[0], m[0]), min(b[1], m[1]),
                             max(b[2], m[2]), max(b[3], m[3])]
                break
        else:
            merged.append(b)
    if whole:
        merged = [[0, 0, W, H]]
    return {"whole": whole, "size": (W, H), "white": white, "scale": scale, "gray": g,
            "full": full,
            "content": (g < white - 2 * DELTA) | (mag > EDGE),
            "boxes": _reading_order(merged, H)}


def trim(scan):
    """Shrink each box past rows/columns that are almost all scanner
    white (specks and dilation leave blank margins), and drop a box
    that is a scrap or bare glass."""
    if scan["whole"]:
        return
    content, scale = scan["content"], scan["scale"]
    h, w = content.shape
    out = []
    for b in scan["boxes"]:
        x0, y0 = max(0, int(b[0] * scale)), max(0, int(b[1] * scale))
        x1, y1 = min(w, round(b[2] * scale)), min(h, round(b[3] * scale))
        rows = np.flatnonzero(content[y0:y1, x0:x1].mean(axis=1) >= TRIM_INK)
        cols = np.flatnonzero(content[y0:y1, x0:x1].mean(axis=0) >= TRIM_INK)
        if not rows.size or not cols.size:
            out.append(b)
            continue
        nb = [b[0], b[1], b[2], b[3]]
        if cols[0] > 0:
            nb[0] = (x0 + cols[0]) / scale
        if rows[0] > 0:
            nb[1] = (y0 + rows[0]) / scale
        if cols[-1] < x1 - x0 - 1:
            nb[2] = (x0 + cols[-1] + 1) / scale
        if rows[-1] < y1 - y0 - 1:
            nb[3] = (y0 + rows[-1] + 1) / scale
        out.append(nb)
    scrap = SCRAP * max(scan["size"])

    def inked(b):
        part = content[int(b[1] * scale):max(int(b[3] * scale), 1),
                       int(b[0] * scale):max(int(b[2] * scale), 1)]
        return part.size and part.mean() >= BLANK

    kept = [b for b in out
            if min(b[2] - b[0], b[3] - b[1]) >= scrap and inked(b)]
    scan["boxes"] = kept or out


def _bands(profile, lo, hi, min_len=BAND_MIN):
    """Interior runs of >=BAND_WHITE near-white rows/cols, both sides
    at least MIN_SIDE of the image side."""
    ok = profile >= BAND_WHITE
    return [(a, b) for a, b in runs(ok)
            if b - a >= min_len and a > lo and b < hi]


def _path_share(window):
    """Share of bright pixels on the brightest top-to-bottom path through
    a narrow window, moving at most one pixel sideways per row."""
    cost = (~window).astype(np.int32)
    acc = cost[0].copy()
    for row in cost[1:]:
        step = acc.copy()
        np.minimum(step[1:], acc[:-1], out=step[1:])
        np.minimum(step[:-1], acc[1:], out=step[:-1])
        acc = row + step
    return 1.0 - float(acc.min()) / len(cost)


def bright_line(region, white, floor=None):
    """The brightest gap crossing a region, allowing for a little tilt
    or waviness: (share, axis, position), with darker lines on both
    sides of it. axis 0 is a horizontal gap. share is 0 when no gap
    reaches floor (LINE_WHITE when not given)."""
    floor = LINE_WHITE if floor is None else floor
    bright = region >= white - LINE_DELTA
    best = (0.0, 0, 0)
    for axis in (0, 1):
        m = bright.T if axis == 0 else bright    # the gap runs down m
        n, width = m.shape
        if width < 240 or n < 120:
            continue
        # full resolution across the gap, every third row along it
        m = m[int(0.04 * n):n - int(0.04 * n):3]
        k = max(6, int(0.012 * width))
        cs = np.pad(np.cumsum(m, axis=1, dtype=np.int32), ((0, 0), (1, 0)))
        at = np.arange(width)
        wide = cs[:, np.minimum(at + k + 1, width)] > cs[:, np.maximum(at - k, 0)]
        reach = wide.mean(axis=0)                # upper bound for any path
        share = m.mean(axis=0)
        lo, hi = int(0.15 * width), int(0.85 * width)
        tried = []
        for i in lo + np.argsort(-share[lo:hi], kind="stable"):
            if len(tried) == 8:
                break
            if reach[i] < floor or any(abs(i - t) <= k for t in tried):
                continue
            tried.append(i)
            found = _path_share(m[:, i - k:i + k + 1])
            if found < floor or found <= best[0]:
                continue
            before = share[max(0, i - 5 * k):i - k]
            after = share[i + k + 1:i + 5 * k + 1]
            if before.min() < found - 0.3 and after.min() < found - 0.3:
                best = (found, axis, int(i))
    return best


def _parts_ok(ink, at, axis, side):
    """Both sides of a cut hold enough of the box to be a print."""
    p1, p2 = (ink[:at], ink[at:]) if axis == 0 else (ink[:, :at], ink[:, at:])
    return all(p.size and p.shape[axis] >= MIN_SIDE * side
               and p.mean() >= PART_INK and p.size >= PART_AREA * ink.size
               for p in (p1, p2))


def _split_box(g, white, box, h, w, full, depth=0):
    """Cut one box along its widest qualifying near-white band."""
    x0, y0, x1, y1 = box
    if depth > 8 or x1 - x0 < 4 or y1 - y0 < 4:
        return [box]
    reg = g[y0:y1, x0:x1]
    nw = reg >= white - DELTA
    ink = reg < white - DELTA
    for axis in (0, 1):  # rows first, then columns
        prof = nw.mean(axis=1 - axis)
        lo, hi = (y0, y1) if axis == 0 else (x0, x1)
        side = h if axis == 0 else w
        best = None
        for a, b in _bands(prof, 0, hi - lo):
            ga, gb = lo + a, lo + b
            if ga - lo < MIN_SIDE * side or hi - gb < MIN_SIDE * side:
                continue
            if axis == 0:
                p1, p2 = ink[:a], ink[b:]
            else:
                p1, p2 = ink[:, :a], ink[:, b:]
            if p1.size == 0 or p2.size == 0:
                continue
            if p1.mean() < PART_INK or p2.mean() < PART_INK:
                continue
            total = ink.size
            if p1.size < PART_AREA * total or p2.size < PART_AREA * total:
                continue
            if best is None or (b - a) > (best[1] - best[0]):
                best = (a, b)
        if best is not None:
            a, b = best
            mid = lo + (a + b) // 2
            if axis == 0:
                top = [x0, y0, x1, mid]
                bot = [x0, mid, x1, y1]
            else:
                top = [x0, y0, mid, y1]
                bot = [mid, y0, x1, y1]
            return (_split_box(g, white, top, h, w, full, depth + 1)
                    + _split_box(g, white, bot, h, w, full, depth + 1))
    fy, fx = full.shape[0] / h, full.shape[1] / w
    share, axis, at = bright_line(
        full[int(y0 * fy):int(y1 * fy), int(x0 * fx):int(x1 * fx)], white)
    at = round(at / (fy if axis == 0 else fx))
    if share and _parts_ok(ink, at, axis, h if axis == 0 else w):
        if axis == 0:
            top, bot = [x0, y0, x1, y0 + at], [x0, y0 + at, x1, y1]
        else:
            top, bot = [x0, y0, x0 + at, y1], [x0 + at, y0, x1, y1]
        return (_split_box(g, white, top, h, w, full, depth + 1)
                + _split_box(g, white, bot, h, w, full, depth + 1))
    return [box]


def cut_pass(scan):
    """Gap-aware second pass: split merged boxes along near-white
    bands. Returns the number of cuts made; updates scan['boxes']."""
    if scan["whole"]:
        return 0
    g, white, scale = scan["gray"], scan["white"], scan["scale"]
    h, w = g.shape
    H = scan["size"][1]
    out = []
    cuts = 0
    for b in scan["boxes"]:
        ab = [max(0, int(b[0] * scale)), max(0, int(b[1] * scale)),
              min(w, int(b[2] * scale)), min(h, int(b[3] * scale))]
        parts = _split_box(g, white, ab, h, w, scan["full"])
        cuts += len(parts) - 1
        out.extend([[p[0] / scale, p[1] / scale, p[2] / scale, p[3] / scale]
                    for p in parts])
    scan["boxes"] = _reading_order(out, H)
    return cuts


def _join_slivers(boxes, floor):
    """Rejoin a piece too narrow to be a print with the neighbour it
    lines up with (a gap cut that went through a picture)."""
    boxes = [list(b) for b in boxes]
    near = 0.12 * floor
    while True:
        for i, a in enumerate(boxes):
            if min(a[2] - a[0], a[3] - a[1]) >= floor:
                continue
            found = []
            for j, b in enumerate(boxes):
                for lo, hi, plo, phi in ((0, 2, 1, 3), (1, 3, 0, 2)):
                    gap = max(a[plo], b[plo]) - min(a[phi], b[phi])
                    if (j != i and abs(a[lo] - b[lo]) < 2 * near
                            and abs(a[hi] - b[hi]) < 2 * near
                            and -near < gap < near):
                        found.append((gap, j))
            if found:
                j = min(found)[1]
                b = boxes[j]
                boxes[j] = [min(a[0], b[0]), min(a[1], b[1]),
                            max(a[2], b[2]), max(a[3], b[3])]
                del boxes[i]
                break
        else:
            return boxes


def _seam(region, lo, hi):
    """(share, column) of the straightest near-vertical step in columns
    [lo, hi): the share of rows that change brightness there."""
    h, w = region.shape
    hit = np.zeros((h, w), dtype=bool)
    hit[:, 2:-2] = np.abs(region[:, 4:] - region[:, :-4]) > SEAM_STEP
    hit = hit | np.roll(hit, 1, 1) | np.roll(hit, -1, 1)
    rows = np.arange(h)
    cols = np.arange(lo, hi)
    best = (0.0, -1)
    for slope in np.linspace(-SEAM_SLOPE, SEAM_SLOPE, 17):
        off = np.rint((rows - h / 2) * slope).astype(int)
        at = np.clip(cols[None, :] + off[:, None], 0, w - 1)
        share = hit[rows[:, None], at].mean(axis=0)
        i = int(share.argmax())
        if (share[i] > best[0]
                and share[i] - float(np.median(share)) >= SEAM_STANDS):
            best = (float(share[i]), int(cols[i]))
    return best


def _split_seams(a, box, part, depth=0):
    x0, y0, x1, y1 = box
    region = a[y0:y1, x0:x1]
    best = None
    for axis, arr in enumerate((region, region.T)):
        span, n = arr.shape
        if n >= 2 * part and span >= 0.8 * part:
            share, at = _seam(arr, part, n - part + 1)
            if share >= SEAM_SHARE and (best is None or share > best[0]):
                best = (share, at, axis)
    if best is None or depth > 6:
        return [box]
    _, at, axis = best
    halves = ([[x0, y0, x0 + at, y1], [x0 + at, y0, x1, y1]] if axis == 0
              else [[x0, y0, x1, y0 + at], [x0, y0 + at, x1, y1]])
    return [q for p in halves for q in _split_seams(a, p, part, depth + 1)]


def seam_pass(scan):
    """Third pass, after cut_pass(): rejoin slivers, then split prints
    that touch along the straight edge between them. Returns the change
    in the number of boxes; updates scan['boxes']."""
    if scan["whole"]:
        return 0
    W, H = scan["size"]
    before = len(scan["boxes"])
    half = Image.fromarray(scan["full"]).resize((W // 2, H // 2))
    a = np.asarray(half, dtype=np.float32)
    part = int(SEAM_PART * max(W, H) / 2)
    out = []
    for b in _join_slivers(scan["boxes"], SLIVER * max(W, H)):
        at = [max(0, int(b[0] / 2)), max(0, int(b[1] / 2)),
              min(W // 2, int(b[2] / 2)), min(H // 2, int(b[3] / 2))]
        out.extend([[2 * v for v in q] for q in _split_seams(a, at, part)])
    scan["boxes"] = _reading_order(out, H)
    return len(out) - before


def crops(path, scan):
    """Crop each box from the full-resolution original, 0.4% margin."""
    W, H = scan["size"]
    mx, my = MARGIN * W, MARGIN * H
    with Image.open(path) as im:
        for x0, y0, x1, y1 in scan["boxes"]:
            yield im.crop((max(0, int(x0 - mx)), max(0, int(y0 - my)),
                           min(W, int(x1 + mx)), min(H, int(y1 + my))))
