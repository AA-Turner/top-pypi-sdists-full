# SPDX-License-Identifier: Apache-2.0
"""Hardware/kernel-invariant SKU-keyed lookup and shipped defaults for autotune tables.

Avoids brittle per-torch / per-commit fingerprint misses that force 25-40s boot
sweeps by keying persisted and shipped split/MTP tables on hardware and kernel
shape invariants ``(gpu_sku, num_sms, head_dim, gqa_ratio, k_bw, v_bw, block_m)``.
"""

from __future__ import annotations

import dataclasses
import functools
import json
import logging
import re
from pathlib import Path

from tkv.runtime._autotune_io import _atomic_write_text

logger = logging.getLogger(__name__)

_SKU_DEFAULTS_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "decode_tune" / "sku_defaults.json"
)
_SKU_CACHE_VERSION = 1


@dataclasses.dataclass(frozen=True)
class SkuTuneKey:
    """Hardware and kernel-shape invariants identifying a tuned split table."""

    gpu_sku: str
    sm_arch: str
    num_sms: int
    head_dim: int
    gqa_ratio: int
    k_bw: int
    v_bw: int
    block_m: int = 1
    sliding_window: int = 0
    loader: str = "tkv"

    def slug(self) -> str:
        """Filesystem-safe deterministic key string."""
        return (
            f"{self.gpu_sku}_sm{self.num_sms}_d{self.head_dim}_g{self.gqa_ratio}"
            f"_k{self.k_bw}v{self.v_bw}_m{self.block_m}_sw{self.sliding_window}_{self.loader}"
        )


def normalize_gpu_sku(
    device_name: str, capability: tuple[int, int] | None = None
) -> tuple[str, str]:
    """Return ``(gpu_sku, sm_arch)`` normalized from a CUDA device name and capability."""
    name = (device_name or "").strip().lower()
    sm_arch = f"sm_{capability[0]}{capability[1]}" if capability else ""
    if "4090" in name:
        return "rtx4090_sm89", sm_arch or "sm_89"
    if "5090" in name:
        return "rtx5090_sm120", sm_arch or "sm_120"
    if "h100" in name:
        return "h100_sm90", sm_arch or "sm_90"
    if "h200" in name:
        return "h200_sm90", sm_arch or "sm_90"
    if "b200" in name:
        return "b200_sm100", sm_arch or "sm_100"
    if "a100" in name:
        return "a100_sm80", sm_arch or "sm_80"
    if "l40s" in name:
        return "l40s_sm89", sm_arch or "sm_89"
    clean = re.sub(r"[^a-z0-9]+", "_", name).strip("_") or "unknown"
    if sm_arch and not clean.endswith(sm_arch.replace("_", "")):
        return f"{clean}_{sm_arch.replace('_', '')}", sm_arch
    return clean, sm_arch or "sm_0"


def sku_key_for(wrapper, kv_cache, *, block_m: int = 1) -> SkuTuneKey | None:
    """Build a :class:`SkuTuneKey` from a decode wrapper and KV cache tensor."""
    try:
        import torch

        dev = kv_cache.device
        dev_name = torch.cuda.get_device_name(dev)
        cap = None
        try:
            cap = tuple(int(x) for x in torch.cuda.get_device_capability(dev))
        except Exception:
            cap = None
        gpu_sku, sm_arch = normalize_gpu_sku(dev_name, cap)
        core = wrapper._core
        h_kv = int(getattr(core, "_num_kv_heads", 0) or 0)
        h_q = int(getattr(core, "_num_q_heads", 0) or getattr(core, "_num_qo_heads", 0) or 0)
        gqa = (h_q // h_kv) if (h_kv > 0 and h_q > 0 and h_q % h_kv == 0) else 0
        sw = 1 if int(getattr(core, "_sliding_window", 0) or 0) > 0 else 0
        loader = str(getattr(core, "_decode_loader", "tkv"))
        return SkuTuneKey(
            gpu_sku=gpu_sku,
            sm_arch=sm_arch,
            num_sms=int(getattr(wrapper, "_num_sms", 0) or 0),
            head_dim=int(getattr(core, "_head_size", 0) or 0),
            gqa_ratio=gqa,
            k_bw=int(getattr(core, "_k_bw", 0) or 0),
            v_bw=int(getattr(core, "_v_bw", 0) or 0),
            block_m=int(block_m),
            sliding_window=sw,
            loader=loader,
        )
    except Exception:
        return None


def _sku_disk_path(key: SkuTuneKey) -> Path:
    from tkv.runtime import _autotune_cache

    prefix = "sku-splits" if key.block_m == 1 else "sku-mtp"
    return _autotune_cache._AUTOTUNE_DISK_DIR / f"{prefix}-{key.slug()}.json"


def _parse_splits_table(raw_table: dict) -> dict[tuple[int, int], tuple[str, int, int, int, int]]:
    out: dict[tuple[int, int], tuple[str, int, int, int, int]] = {}
    for k, v in (raw_table or {}).items():
        if isinstance(k, str) and ":" in k and isinstance(v, (list, tuple)) and len(v) == 5:
            bs, ks = k.split(":", 1)
            out[(int(bs), int(ks))] = (str(v[0]), int(v[1]), int(v[2]), int(v[3]), int(v[4]))
    return out


def _parse_mtp_table(raw_table: dict) -> dict[tuple[int, int], tuple[int, int]]:
    out: dict[tuple[int, int], tuple[int, int]] = {}
    for k, v in (raw_table or {}).items():
        if isinstance(k, str) and ":" in k and isinstance(v, (list, tuple)) and len(v) == 2:
            bs, ks = k.split(":", 1)
            out[(int(bs), int(ks))] = (int(v[0]), int(v[1]))
    return out


@functools.cache
def _load_shipped_defaults(path: str = str(_SKU_DEFAULTS_PATH)) -> dict:
    p = Path(path)
    if not p.is_file():
        return {"splits": [], "mtp": []}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        logger.debug("tkv sku-autotune: failed to read %s", p, exc_info=True)
        return {"splits": [], "mtp": []}


def _entry_matches(entry: dict, key: SkuTuneKey) -> bool:
    sku_match = entry.get("sku") == key.gpu_sku or (
        bool(key.sm_arch) and entry.get("sm_arch") == key.sm_arch
    )
    if not sku_match:
        return False
    if int(entry.get("num_sms", 0)) not in (0, key.num_sms):
        return False
    if int(entry.get("head_dim", 0)) != key.head_dim:
        return False
    entry_gqa = int(entry.get("gqa_ratio", 0))
    if entry_gqa not in (0, key.gqa_ratio):
        return False
    if int(entry.get("k_bw", 0)) != key.k_bw or int(entry.get("v_bw", 0)) != key.v_bw:
        return False
    if int(entry.get("sliding_window", 0)) != key.sliding_window:
        return False
    if str(entry.get("loader", "tkv")) != key.loader:
        return False
    if key.block_m > 1 and int(entry.get("block_m", 1)) != key.block_m:
        return False
    return True


def _adapt_to_legal(
    table: dict[tuple[int, int], tuple[str, int, int, int, int]], legal: set | None
) -> dict[tuple[int, int], tuple[str, int, int, int, int]]:
    """Filter or adapt SKU table entries to the live wrapper's legal ladder."""
    if not legal:
        return dict(table)
    out: dict[tuple[int, int], tuple[str, int, int, int, int]] = {}
    for cell, cfg in table.items():
        if cfg in legal:
            out[cell] = cfg
            continue
        # Match same (kind, splits, tile_tokens) if only min_blocks or hpw differs.
        kind, sp, tt, mb, hpw = cfg
        alt = [c for c in legal if c[0] == kind and c[1] == sp and c[2] == tt]
        if alt:
            alt.sort(key=lambda c: (abs(c[4] - hpw), abs(c[3] - mb)))
            out[cell] = alt[0]
    return out


def lookup_sku_splits_table(
    key: SkuTuneKey | None,
    *,
    legal: set | None = None,
) -> tuple[dict[tuple[int, int], tuple[str, int, int, int, int]], str] | None:
    """Return ``(table, source)`` from SKU-keyed disk cache or shipped defaults."""
    if key is None:
        return None
    from tkv.runtime import _autotune_cache

    # 1. Writable or baked SKU-keyed disk cache (survives torch/commit changes).
    disk_path = _autotune_cache._readable_table_path(_sku_disk_path(key))
    if disk_path is not None:
        try:
            raw = json.loads(disk_path.read_text(encoding="utf-8"))
            if int(raw.get("version", 0)) == _SKU_CACHE_VERSION:
                parsed = _adapt_to_legal(_parse_splits_table(raw.get("table") or {}), legal)
                if parsed:
                    return parsed, "sku-disk"
        except Exception:
            logger.debug("tkv sku-autotune: disk read failed for %s", disk_path, exc_info=True)

    # 2. Shipped hardware defaults (exact gqa_ratio preferred over wildcard 0).
    shipped = _load_shipped_defaults().get("splits") or []
    matches = [e for e in shipped if _entry_matches(e, key)]
    if not matches:
        return None
    matches.sort(
        key=lambda e: (e.get("sku") == key.gpu_sku, int(e.get("gqa_ratio", 0)) == key.gqa_ratio),
        reverse=True,
    )
    parsed = _adapt_to_legal(_parse_splits_table(matches[0].get("table") or {}), legal)
    return (parsed, "sku-shipped") if parsed else None


def save_sku_splits_table(
    key: SkuTuneKey | None,
    table: dict[tuple[int, int], tuple[str, int, int, int, int]],
) -> None:
    """Persist a swept single-token split table under its hardware-invariant SKU key."""
    if key is None or not table:
        return
    try:
        payload = json.dumps(
            {
                "version": _SKU_CACHE_VERSION,
                "sku_key": dataclasses.asdict(key),
                "table": {
                    f"{int(k[0])}:{int(k[1])}": [v[0], *(int(x) for x in v[1:5])]
                    for k, v in table.items()
                },
            },
            indent=2,
        )
        _atomic_write_text(_sku_disk_path(key), payload)
    except Exception:
        logger.debug("tkv sku-autotune: failed to save %s", key, exc_info=True)


def lookup_sku_mtp_table(
    key: SkuTuneKey | None,
) -> tuple[dict[tuple[int, int], tuple[int, int]], str] | None:
    """Return ``(table, source)`` for an MTP verify shape from SKU disk cache or shipped defaults."""
    if key is None or key.block_m <= 1:
        return None
    from tkv.runtime import _autotune_cache

    disk_path = _autotune_cache._readable_table_path(_sku_disk_path(key))
    if disk_path is not None:
        try:
            raw = json.loads(disk_path.read_text(encoding="utf-8"))
            if int(raw.get("version", 0)) == _SKU_CACHE_VERSION:
                parsed = _parse_mtp_table(raw.get("table") or {})
                if parsed:
                    return parsed, "sku-disk"
        except Exception:
            logger.debug("tkv sku-autotune: mtp disk read failed for %s", disk_path, exc_info=True)

    shipped = _load_shipped_defaults().get("mtp") or []
    matches = [e for e in shipped if _entry_matches(e, key)]
    if not matches:
        return None
    matches.sort(
        key=lambda e: (e.get("sku") == key.gpu_sku, int(e.get("gqa_ratio", 0)) == key.gqa_ratio),
        reverse=True,
    )
    parsed = _parse_mtp_table(matches[0].get("table") or {})
    return (parsed, "sku-shipped") if parsed else None


def save_sku_mtp_table(
    key: SkuTuneKey | None,
    table: dict[tuple[int, int], tuple[int, int]],
) -> None:
    """Persist a swept MTP split table under its hardware-invariant SKU key."""
    if key is None or key.block_m <= 1 or not table:
        return
    try:
        payload = json.dumps(
            {
                "version": _SKU_CACHE_VERSION,
                "sku_key": dataclasses.asdict(key),
                "table": {
                    f"{int(k[0])}:{int(k[1])}": [int(v[0]), int(v[1])] for k, v in table.items()
                },
            },
            indent=2,
        )
        _atomic_write_text(_sku_disk_path(key), payload)
    except Exception:
        logger.debug("tkv sku-autotune: failed to save mtp %s", key, exc_info=True)
