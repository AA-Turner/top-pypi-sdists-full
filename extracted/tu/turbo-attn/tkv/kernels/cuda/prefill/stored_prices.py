# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"""What the bf16 prefill's launches over stored keys cost on this card, for the choice in ``_stored_choice.h``.

Every price is the difference of launches that differ in one thing only: how far a group walks, whether it shares its
SM, or how often the card is filled."""

from __future__ import annotations

import logging
import math
import statistics
import time

import torch

from tkv.kernels.cuda.prefill import choice
from tkv.kernels.cuda.prefill.split_scratch import device_key
from tkv.version import get as tkv_version

logger = logging.getLogger(__name__)

#: Key tiles of the two walks a slope is taken over.
WALKS = (8, 64)
#: Parts of the two launches of one-tile walks that differ in how many of their groups have nothing to do.
EMPTY_PARTS = (8, 16)
MERGED_ROWS, MERGED_PARTS = (64, 1024), 4
#: A merge is measured at this many shares of the most partials a launch may take.
MERGE_POINTS = 4
DECODED_KEYS = (2048, 16384)
REPS, ROUNDS, ATTEMPTS = 3, 6, 3
#: Launches in a row, of which the mean is one time.
QUEUED = 4
#: Two medians in a row agree when no launch moved by more than this share and half a microsecond.
AGREE, AGREE_US = 0.05, 0.5
#: An idle card's clock rises while it works. It has risen once so many bursts in a row were no faster by this share.
BURST, STEADY, STEADY_SHARE, BURSTS = 32, 5, 0.005, 200

FORMS = ("plain", "in_loop")
FIELDS = tuple(
    [f"{form}.{f}" for form in FORMS for f in ("launch", "alone", "shared", "start", "empty")]
    + ["merge_launch", "merge_row", *(f"merge_live.{i}" for i in range(MERGE_POINTS)), "merge_step"]
    + ["decode_launch", "decode_key"]
)  # fmt: skip
PER_FORM = ("launch", "alone", "shared", "start", "empty")

#: None: this card was measured ATTEMPTS times and gave nothing usable.
_PRICES: dict[tuple, choice.StoredPrices | None] = {}


def key_of(
    *, device, num_q_heads, num_kv_heads, head_dim, k_bits, v_bits, k_pairs, v_pairs
) -> tuple:
    return (
        device_key(device), int(num_q_heads), int(num_kv_heads), int(head_dim), int(k_bits), int(v_bits),
        bool(k_pairs), bool(v_pairs),
    )  # fmt: skip


def slots_of(head_dim: int) -> dict[str, int]:
    """Work groups of each form that an SM holds at once."""
    return {"plain": 1 if head_dim == 512 else 2, "in_loop": 1}


def solve(us: dict, step: int, slots_by: dict[str, int]) -> dict[str, float]:
    """The prices, from the times of :func:`cells`, whose merges held ``step`` part rows and multiples of it."""
    lo, hi = WALKS
    out: dict[str, float] = {}
    for form, slots in slots_by.items():
        # By how often every slot is taken once: "alone" leaves an SM's second one empty.
        alone = (us[form, "alone", hi] - us[form, "alone", lo]) / (hi - lo)
        full = "shared" if slots > 1 else "alone"
        busy = (us[form, full, hi] - us[form, full, lo]) / (hi - lo)
        again = us[form, "twice", lo] - us[form, full, lo]
        start = max(0.0, again / busy - lo) if busy > 0 else 0.0
        out |= {
            f"{form}.alone": alone,
            f"{form}.shared": max(alone, busy),
            f"{form}.start": start,
            f"{form}.launch": max(0.0, us[form, full, lo] - busy * (lo + start)),
        }
        few, many = EMPTY_PARTS
        idle = (us[form, "empty", many] - us[form, "empty", few]) / (many - few)
        out[f"{form}.empty"] = max(0.0, idle / busy) if busy > 0 else 0.0
    for name, at, per in (
        ("merge", MERGED_ROWS, "merge_row"),
        ("decode", DECODED_KEYS, "decode_key"),
    ):
        slope = (us[name, at[1]] - us[name, at[0]]) / (at[1] - at[0])
        out[f"{name}_launch"], out[per] = max(0.0, us[name, at[0]] - slope * at[0]), slope
    more = 0.0
    for i in range(MERGE_POINTS):
        rows = step * (i + 1) / MERGED_PARTS
        more = max(more, us["live", i] - out["merge_launch"] - out["merge_row"] * rows)
        out[f"merge_live.{i}"] = more
    return out | {"merge_step": float(step)}


def refused(p: dict[str, float]) -> str | None:
    for f in FIELDS:
        if not math.isfinite(p[f]) or p[f] < 0:
            return f"{f} is {p[f]:.4g}"
    for f in ("plain.alone", "in_loop.alone", "merge_row", "merge_step", "decode_key"):
        if p[f] <= 0:
            return f"{f} is {p[f]:.4g}"
    return None


def prices_of(p: dict[str, float], head_dim: int) -> choice.StoredPrices:
    forms = [
        choice.StoredPrice(*(p[f"{form}.{f}"] for f in PER_FORM), slots, 1)
        for form, slots in slots_of(head_dim).items()
    ]
    live = tuple(p[f"merge_live.{i}"] for i in range(MERGE_POINTS))
    rest = (p[f] for f in ("merge_step", "decode_launch", "decode_key"))
    return choice.StoredPrices(*forms, p["merge_launch"], p["merge_row"], live, *rest)


def _fields(p: choice.StoredPrices) -> dict[str, float]:
    out = {f"{form}.{f}": getattr(getattr(p, form), f) for form in FORMS for f in PER_FORM}
    out |= {f"merge_live.{i}": us for i, us in enumerate(p.merge_live)}
    return {f: out[f] if f in out else getattr(p, f) for f in FIELDS}


def cells(key: tuple, step: int) -> dict:
    """The launches whose times :func:`solve` reads, warmed."""
    from tkv.kernels.cuda.prefill.bf16_stored import StoredRows
    from tkv.kernels.cuda.prefill.turbo_attn_bf16_paged import bf16_paged_prefill, default_tile
    from tkv.kernels.cuda_prefill_split_combine import prefill_split_combine

    dev, h_q, h_kv, d, k_bits, v_bits, k_pairs, v_pairs = key
    device, page = torch.device(dev), 16
    sms = torch.cuda.get_device_properties(device).multi_processor_count
    gqa, (tile_m, tile_n) = h_q // h_kv, default_tile(d)
    g = torch.Generator(device=device).manual_seed(0)
    keys = max(WALKS[1] * tile_n, DECODED_KEYS[1])
    pages, i32 = keys // page, {"device": device, "dtype": torch.int32}
    table = torch.arange(pages, **i32).view(1, -1)
    codes = [
        torch.randint(-(2**31), 2**31 - 1, (pages, page, h_kv, d * b // 32), generator=g, **i32)
        for b in (k_bits, v_bits)
    ]
    norms = [torch.ones(pages, page, h_kv, device=device, dtype=torch.bfloat16) for _ in codes]
    levels = [
        torch.linspace(-1, 1, 2 * 4**b if pairs else 1 << b, device=device)
        for b, pairs in ((k_bits, k_pairs), (v_bits, v_pairs))
    ]
    stored = StoredRows(*norms, *levels, k_bits, v_bits, k_pairs, v_pairs)
    room = [torch.zeros(keys, h_kv, d, device=device, dtype=torch.bfloat16) for _ in codes]

    def attend(form: str, groups: int, tiles: int, parts: int = 1):
        blocks = max(1, groups // h_kv)
        rows = blocks * tile_m // gqa  # the most that make no further block
        q = torch.randn(rows, h_q, d, device=device, dtype=torch.bfloat16, generator=g)
        at = {
            "cu_seqlens_q": torch.tensor([0, rows], **i32),
            "cu_seqlens_k": torch.tensor([0, tiles * tile_n], **i32),
            "causal": False,
        }
        if parts > 1:
            o = torch.empty(parts, *q.shape, device=device)
            at |= {"num_splits": parts, "partials": (o, torch.empty(o.shape[:3], device=device))}
        else:
            at["out"] = torch.empty_like(q)
        if form == "plain":
            return lambda: bf16_paged_prefill(q, *room, **at)
        return lambda: bf16_paged_prefill(q, *codes, block_table=table, stored=stored, **at)

    def merge(rows: int, live: bool):
        o = torch.randn(MERGED_PARTS, rows, h_q, d, device=device, generator=g)
        lse, out = (
            torch.zeros(o.shape[:3], device=device),
            torch.empty(rows, h_q, d, device=device).bfloat16(),
        )
        if not live:
            lse[1:] = -math.inf
        return lambda: prefill_split_combine(o, lse, out)

    def decode(count: int):
        q = torch.zeros(1, h_q, d, device=device, dtype=torch.bfloat16)
        cu_q, cu_k = torch.tensor([0, 1], **i32), torch.tensor([0, count], **i32)
        to = tuple(x[:count] for x in room)
        return lambda: bf16_paged_prefill(
            q,
            *codes,
            cu_seqlens_q=cu_q,
            cu_seqlens_k=cu_k,
            block_table=table,
            stored=stored,
            decode_to=to,
        )

    lo, hi = WALKS
    made = {}
    for form, slots in slots_of(d).items():
        for fill, groups in (("alone", sms), ("shared", 2 * sms), ("twice", 2 * slots * sms)):
            if fill != "shared" or slots > 1:
                made |= {
                    (form, fill, w): attend(form, groups, w)
                    for w in ((lo,) if fill == "twice" else (lo, hi))
                }
        made |= {(form, "empty", n): attend(form, slots * sms, 1, n) for n in EMPTY_PARTS}
    made |= {("merge", rows): merge(rows, live=False) for rows in MERGED_ROWS}
    made |= {
        ("live", i): merge(step * (i + 1) // MERGED_PARTS, live=True) for i in range(MERGE_POINTS)
    }
    made |= {("decode", count): decode(count) for count in DECODED_KEYS}
    for launch in made.values():
        launch()
    torch.cuda.synchronize(device)
    return made


def queued(launches: dict, device):
    """Time a launch as serving meets it: behind others that the host enqueued before the card began."""
    cycles = [2_000_000]

    def sample(name) -> float:
        for _ in range(4):
            torch.cuda.synchronize(device)
            torch.cuda._sleep(cycles[0])
            a, b = (torch.cuda.Event(enable_timing=True) for _ in "ab")
            a.record()
            for _ in range(QUEUED):
                launches[name]()
            b.record()
            late = a.query()
            b.synchronize()
            if not late:
                break
            cycles[0] = min(2 * cycles[0], 50_000_000)
        return a.elapsed_time(b) * 1000.0 / QUEUED

    return sample


def busy(launch, device) -> None:
    """Keep the card at work until its clock has risen: prices of a card that just woke are all too high."""
    best, same = math.inf, 0
    for _ in range(BURSTS):
        a, b = (torch.cuda.Event(enable_timing=True) for _ in "ab")
        a.record()
        for _ in range(BURST):
            launch()
        b.record()
        b.synchronize()
        us = a.elapsed_time(b)
        same = 0 if us < best * (1 - STEADY_SHARE) else same + 1
        best = min(best, us)
        if same == STEADY:
            return


def settle(sample, names) -> tuple[dict, bool]:
    """Each launch's median time, once a further round of all of them moved none."""
    seen: dict = {n: [] for n in names}
    before = None
    for _ in range(ROUNDS):
        for _ in range(REPS):
            for n in names:
                seen[n].append(sample(n))
        now = {n: statistics.median(t) for n, t in seen.items()}
        if before and all(abs(now[n] - t) <= AGREE * t + AGREE_US for n, t in before.items()):
            return now, True
        before = now
    return now, False


@torch.inference_mode(False)
@torch.no_grad()
def _measure(key: tuple) -> tuple[dict[str, float], str | None]:
    """One measurement, and why it cannot be used.

    A server asks under inference mode, whose tensors count no writes: tables would then be built, and read by the host,
    before every launch, and their time taken for the launch's."""
    from tkv.kernels.cuda.prefill.stored_scratch import limit_rows

    device = torch.device(key[0])
    most = limit_rows(device=device, num_q_heads=key[1], num_kv_heads=key[2], head_dim=key[3])
    step = max(1, most // (MERGE_POINTS * MERGED_PARTS)) * MERGED_PARTS
    launches = cells(key, step)
    busy(launches["in_loop", "alone", WALKS[1]], device)
    us, settled = settle(queued(launches, device), list(launches))
    found = solve(us, step, slots_of(key[3]))
    return found, refused(found) or (None if settled else f"no two of {ROUNDS} rounds agreed")


def prices(**geometry) -> choice.StoredPrices | None:
    """This card's prices, measured the first time they are asked for. None: no measurement was usable."""
    key = key_of(**geometry)
    if key in _PRICES:
        return _PRICES[key]
    for attempt in range(1, ATTEMPTS + 1):
        began = time.perf_counter()
        found, why = _measure(key)
        ms = (time.perf_counter() - began) * 1e3
        if why is None:
            break
        logger.warning(
            "bf16 prefill: prices of %s, measurement %d of %d: %s", key, attempt, ATTEMPTS, why
        )
    else:
        logger.error(
            "bf16 prefill: this card has no usable prices for %s. Each work group decodes its own keys.",
            key,
        )
        _PRICES[key] = None
        return None
    logger.info(
        "bf16 prefill: prices of %s in %.0f ms: %s",
        key,
        ms,
        {f: round(v, 4) for f, v in found.items()},
    )
    _PRICES[key] = prices_of(found, key[3])
    return _PRICES[key]


def export_prices() -> list[dict]:
    """What the next boot on this card reads instead of measuring."""
    out = []
    for key in sorted((k for k, p in _PRICES.items() if p is not None), key=repr):
        props = torch.cuda.get_device_properties(torch.device(key[0]))
        out.append(
            {"key": list(key), "device_name": props.name, "sm_count": props.multi_processor_count, "prices": _fields(_PRICES[key])}
        )  # fmt: skip
    return out


def import_prices(records) -> int:
    """Take :func:`export_prices`' records of this card. Returns how many; never raises."""
    taken = 0
    for r in records or ():
        try:
            key, found = tuple(r["key"]), {f: float(r["prices"][f]) for f in FIELDS}
            props = torch.cuda.get_device_properties(torch.device(key[0]))
            if (r["device_name"], r["sm_count"]) != (props.name, props.multi_processor_count):
                raise ValueError(f"measured on a {r['device_name']}")
            if (why := refused(found)) is not None:
                raise ValueError(why)
        except Exception as e:  # noqa: BLE001 -- a record is a saving, never a condition
            logger.warning("bf16 prefill: refusing a price record of tkv %s: %s", tkv_version(), e)
            continue
        if _PRICES.get(key) is None:
            _PRICES[key] = prices_of(found, key[3])
            taken += 1
    return taken
