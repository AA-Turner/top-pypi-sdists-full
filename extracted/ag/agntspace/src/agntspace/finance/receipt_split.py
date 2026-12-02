"""Multi-receipt images — detect how many receipts one photo holds, and crop
each into its own image so the single-receipt pipeline reads them one by one.

The owner's 2026-08-16 photo: three receipts side by side, two merchants
(Ystad Skeppshandel #35355 + #35363, and Ystad kommun – Marina). The
extractor's schema is ONE receipt, so the model merged them into one draft
under one merchant with a ``totals_mismatch`` flag. Reading each receipt
individually is what a person expects ("that should be standard"), and it
composes: every re-read, merchant-binding, VAT and self-heal step then runs
per receipt for free, unchanged.

Two halves, deliberately separate:

* :func:`detect_regions` — ONE bounded vision call with a tiny schema
  ("how many receipts, and where"), prompt + thresholds from
  ``receipt-split/config/split.yaml`` (Rule 12). Returns a
  :class:`SplitDecision`: ``regions`` (normalised boxes) + ``confident``.
  Never raises; anything unusable is a decision to NOT split.
* :func:`crop_regions` — deterministic PIL cropping of those boxes out of
  the ORIGINAL bytes (rotation-aware: the box comes back in the image's
  own frame, and the single-receipt path already auto-orients each crop).

The engine never decides policy: ``min_confidence`` / ``min_receipts`` /
``max_receipts`` and the "uncertain → keep one draft, flag it, offer the
Split button" branch live in the caller (``ReceiptIngest``) reading the
YAML. A wrong guess must never cost a receipt, so an uncertain detection
is not a split.
"""

from __future__ import annotations

import base64
import io
import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

# The ONLY built-in prompt text, used when the YAML is unreadable. The
# shipped YAML carries the real one; this exists so a broken config degrades
# to "detection unavailable" (no split) rather than a crash.
_FALLBACK_PROMPT = (
    "Look at this photo. Count how many SEPARATE receipts or invoices it "
    "contains (a receipt is one printed slip with its own header and total; "
    "one long receipt folded or in several photos is still ONE). Reply with "
    "ONLY a JSON object: {\"count\": <int>, \"confidence\": <0.0-1.0>, "
    "\"regions\": [{\"x\": <0-1>, \"y\": <0-1>, \"w\": <0-1>, \"h\": <0-1>, "
    "\"label\": \"<merchant or blank>\"}]} where each region is a bounding "
    "box in fractions of the image width/height, one per receipt, tight "
    "around the slip. If there is exactly one receipt, count is 1 and "
    "regions holds one box. If unsure, lower confidence."
)


@dataclass(frozen=True)
class Region:
    """A normalised bounding box (fractions of width/height) + optional label."""

    x: float
    y: float
    w: float
    h: float
    label: str = ""

    def clamp(self) -> Region:
        x = min(max(self.x, 0.0), 1.0)
        y = min(max(self.y, 0.0), 1.0)
        w = min(max(self.w, 0.0), 1.0 - x)
        h = min(max(self.h, 0.0), 1.0 - y)
        return Region(x, y, w, h, self.label)

    @property
    def area(self) -> float:
        return max(self.w, 0.0) * max(self.h, 0.0)


@dataclass(frozen=True)
class SplitDecision:
    """What detection concluded. ``regions`` is empty when not splitting."""

    count: int
    confidence: float
    regions: tuple[Region, ...]
    confident: bool          # count >= min_receipts AND confidence >= min_confidence
    reason: str = ""         # why NOT confident / not split (for the audit flag detail)
    raw: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SplitConfig:
    # OFF by default: detection is an extra vision call on every image and a
    # behaviour change for every consumer of ``ingest()``. The SHIPPED YAML
    # turns it on; an engine with no readable config must not (the same rule
    # as name-match routing — a feature the config enables, never one the
    # engine assumes). This is also what keeps every stubbed-LLM ingest test
    # honest: their canned replies are consumed in order.
    enabled: bool = False
    min_receipts: int = 2
    max_receipts: int = 8
    min_confidence: float = 0.75
    min_region_area: float = 0.03      # a "receipt" smaller than 3% of the frame is noise
    pad_ratio: float = 0.03            # grow each crop by 3% of the box on every side
    # 4096, not 1024 (2026-08-16): a reasoning model spends the ceiling
    # THINKING before it emits a character, and a starved one returns an
    # EMPTY completion — measured on the owner's real photo as `no_json`,
    # which the pipeline read as "one receipt" and stayed silent. Same class
    # as receipt-ingest's per-band budget note. A ceiling costs nothing on
    # calls that never approach it.
    max_tokens: int = 4096
    # Consensus sampling (2026-08-16). One sample against a hard floor is a
    # coin-flip near the boundary: three identical calls on one real photo
    # answered 0.86 / no_json / 0.72. When the first sample says >= 2 but is
    # not confident (or failed to parse), take up to `max_samples`-1 more; if
    # two samples AGREE on the count and each clears `agree_min_confidence`,
    # that agreement is stronger evidence than any single self-reported number.
    max_samples: int = 2
    agree_min_confidence: float = 0.6
    model: str = ""                    # override; "" = provider default vision routing
    prompt: str = _FALLBACK_PROMPT


def load_split_config(skill_loader: Any) -> SplitConfig:
    """``receipt-split/config/split.yaml`` merged over defaults. Never raises;
    an unreadable file yields the defaults with the built-in prompt."""
    cfg = SplitConfig()
    if skill_loader is None:
        return cfg
    try:
        raw = skill_loader.load_skill_config_file("receipt-split", "split.yaml")
    except Exception:
        return cfg
    if not isinstance(raw, dict):
        return cfg
    block = raw.get("detection") if isinstance(raw.get("detection"), dict) else raw
    def _f(key: str, cur: float) -> float:
        try:
            v = float(block.get(key, cur))
        except (TypeError, ValueError):
            return cur
        return v if v >= 0 else cur
    def _i(key: str, cur: int) -> int:
        v = block.get(key, cur)
        return v if isinstance(v, int) and v > 0 else cur
    prompt = block.get("prompt")
    return SplitConfig(
        enabled=bool(block.get("enabled", cfg.enabled)),
        min_receipts=max(2, _i("min_receipts", cfg.min_receipts)),
        max_receipts=_i("max_receipts", cfg.max_receipts),
        min_confidence=min(1.0, _f("min_confidence", cfg.min_confidence)),
        min_region_area=_f("min_region_area", cfg.min_region_area),
        pad_ratio=_f("pad_ratio", cfg.pad_ratio),
        max_tokens=_i("max_tokens", cfg.max_tokens),
        max_samples=max(1, min(4, _i("max_samples", cfg.max_samples))),
        agree_min_confidence=min(1.0, _f("agree_min_confidence", cfg.agree_min_confidence)),
        model=str(block.get("model") or ""),
        prompt=prompt if isinstance(prompt, str) and prompt.strip() else cfg.prompt,
    )


# ── detection ────────────────────────────────────────────────────────


_JSON_OBJ = re.compile(r"\{.*\}", re.S)


def parse_detection(text: str, cfg: SplitConfig) -> SplitDecision:
    """Turn the model's reply into a decision. Pure; unit-testable.

    Everything that is not a clean, plausible answer is a decision NOT to
    split — with the reason recorded, because "why didn't it split?" is
    the question the user will ask (Rule 26).
    """
    m = _JSON_OBJ.search(text or "")
    if not m:
        return SplitDecision(1, 0.0, (), False, "no_json", {})
    try:
        data = json.loads(m.group(0))
    except ValueError:
        return SplitDecision(1, 0.0, (), False, "bad_json", {})
    if not isinstance(data, dict):
        return SplitDecision(1, 0.0, (), False, "bad_json", {})
    try:
        count = int(data.get("count") or 0)
    except (TypeError, ValueError):
        count = 0
    try:
        conf = float(data.get("confidence") or 0.0)
    except (TypeError, ValueError):
        conf = 0.0
    conf = min(max(conf, 0.0), 1.0)
    raw_regions = data.get("regions") if isinstance(data.get("regions"), list) else []
    regions: list[Region] = []
    for r in raw_regions:
        if not isinstance(r, dict):
            continue
        try:
            reg = Region(
                float(r.get("x", 0)), float(r.get("y", 0)),
                float(r.get("w", 0)), float(r.get("h", 0)),
                str(r.get("label") or "").strip(),
            ).clamp()
        except (TypeError, ValueError):
            continue
        if reg.area >= cfg.min_region_area:
            regions.append(reg)

    if count < cfg.min_receipts:
        return SplitDecision(max(count, 1), conf, (), False, "single_receipt", data)
    if count > cfg.max_receipts:
        return SplitDecision(count, conf, (), False, "too_many", data)
    if len(regions) != count:
        # The model said N but drew a different number of usable boxes —
        # cropping on that would either lose a receipt or split one in two.
        return SplitDecision(count, conf, (), False, "region_count_mismatch", data)
    if conf < cfg.min_confidence:
        return SplitDecision(count, conf, tuple(regions), False, "low_confidence", data)
    # Reading order: top-to-bottom, then left-to-right (row-major), so
    # "receipt 1 of 3" means what a person would point at first.
    ordered = sorted(regions, key=lambda r: (round(r.y, 1), r.x))
    return SplitDecision(count, conf, tuple(ordered), True, "", data)


_RETRYABLE_REASONS = frozenset({"no_json", "bad_json"})  # arch:deterministic — parse-failure vocabulary of parse_detection, structural


async def _detect_once(
    llm: Any, image: Any, cfg: SplitConfig, *, timeout_s: float,
) -> SplitDecision:
    """ONE vision call → decision. Never raises."""
    import asyncio

    try:
        resp = await asyncio.wait_for(
            llm.complete_vision(
                prompt=cfg.prompt, images=[image], max_tokens=cfg.max_tokens,
                temperature=0.0, model=cfg.model or None,
            ),
            timeout=timeout_s,
        )
    except Exception as exc:  # noqa: BLE001 — every failure is "don't split", by design
        log.info("receipt-split detection call failed: %s", type(exc).__name__)
        return SplitDecision(1, 0.0, (), False, f"call_failed:{type(exc).__name__}", {})
    return parse_detection(getattr(resp, "content", "") or "", cfg)


async def detect_regions(
    llm: Any, image_bytes: bytes, media_type: str, cfg: SplitConfig, *,
    timeout_s: float = 60.0,
) -> SplitDecision:
    """Detect with up to ``cfg.max_samples`` calls. Never raises: any failure
    is ``confident=False`` with a reason, so the caller keeps today's
    one-draft behaviour.

    Sampling policy (2026-08-16, measured on a real photo that answered
    0.86 / no_json / 0.72 across three identical calls):

    * A parse failure (``no_json`` / ``bad_json``) or a call failure is a
      RETRY, not a verdict — the model said nothing, so nothing was decided.
    * A confident first sample is final.
    * A first sample that says ``>= min_receipts`` but is not confident takes
      one more sample; if the two AGREE on ``count`` and each clears
      ``agree_min_confidence``, the best sample's regions win and the
      decision is confident by CONSENSUS (``raw["consensus"]``). Two
      independent readings agreeing is stronger evidence than one
      self-reported number clearing a threshold.
    * The returned decision always carries the HIGHEST count any sample
      claimed (``raw["suspected_count"]``), so the caller can flag "several
      receipts?" even when the final sample failed — a hint that was seen
      must not be lost to a later empty reply.
    """
    from agntspace.llm.base import ImageContent

    if llm is None:
        return SplitDecision(1, 0.0, (), False, "no_llm", {})
    image = ImageContent(
        base64_data=base64.b64encode(image_bytes).decode("ascii"),
        media_type=media_type,
    )
    samples: list[SplitDecision] = []
    budget = max(1, cfg.max_samples)
    while len(samples) < budget:
        d = await _detect_once(llm, image, cfg, timeout_s=timeout_s)
        samples.append(d)
        if d.confident:
            break
        failed = d.reason in _RETRYABLE_REASONS or d.reason.startswith("call_failed")
        # Continue only when there is something to resolve: a failed read, or
        # a >= 2 claim that did not clear the floor. A clean "one receipt" is
        # a verdict — do not spend a second call on it.
        if not failed and d.count < cfg.min_receipts:
            break

    suspected = max((s.count for s in samples), default=1)
    final = samples[-1]
    if final.confident:
        return _with_suspected(final, suspected)

    claims = [
        s for s in samples
        if s.count >= cfg.min_receipts and s.regions and s.reason == "low_confidence"
        and s.confidence >= cfg.agree_min_confidence
    ]
    if len(claims) >= 2 and len({s.count for s in claims}) == 1:
        best = max(claims, key=lambda s: s.confidence)
        log.info(
            "receipt-split: consensus split — %d samples agree on count=%d (conf %s)",
            len(claims), best.count, ", ".join(f"{s.confidence:.2f}" for s in claims),
        )
        return SplitDecision(
            best.count, best.confidence, best.regions, True, "",
            {**best.raw, "consensus": [s.confidence for s in claims]},
        )
    return _with_suspected(final, suspected)


def _with_suspected(d: SplitDecision, suspected: int) -> SplitDecision:
    """Attach the highest count any sample claimed, so a hint survives a
    later failed sample. Pure."""
    if suspected <= max(d.count, 1):
        return d
    return SplitDecision(
        d.count, d.confidence, d.regions, d.confident, d.reason,
        {**d.raw, "suspected_count": suspected},
    )


# ── cropping ─────────────────────────────────────────────────────────


def crop_regions(
    image_bytes: bytes, regions: tuple[Region, ...] | list[Region], *,
    pad_ratio: float = 0.03, fmt: str = "JPEG",
) -> list[bytes]:
    """Crop each region out of the ORIGINAL pixels. Deterministic.

    Boxes are in the image's own frame (whatever its rotation), padded by
    ``pad_ratio`` of the box on each side and clamped to the image, so a
    slightly-tight box does not clip a total row. EXIF orientation is
    honoured first so a phone photo's box means what the model saw.
    Returns one encoded image per region, same order.
    """
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(image_bytes)) as im:
        im = ImageOps.exif_transpose(im) or im
        if im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
        W, H = im.size
        out: list[bytes] = []
        for r in regions:
            r = r.clamp()
            px, py = r.w * pad_ratio, r.h * pad_ratio
            left = int(max(0.0, r.x - px) * W)
            top = int(max(0.0, r.y - py) * H)
            right = int(min(1.0, r.x + r.w + px) * W)
            bottom = int(min(1.0, r.y + r.h + py) * H)
            if right - left < 8 or bottom - top < 8:
                # Degenerate box — emit nothing rather than a 1-px "receipt";
                # the caller counts crops and refuses to split on a shortfall.
                continue
            crop = im.crop((left, top, right, bottom))
            buf = io.BytesIO()
            crop.save(buf, format=fmt, quality=92)
            out.append(buf.getvalue())
        return out
