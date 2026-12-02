# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Calibration store schema, accessors, and validators."

from __future__ import annotations

from collections.abc import Iterator, Mapping

#: THE calibration schema version -- one number, one format (the store).
#: Producers stamp it from this constant, never a literal; the runtime
#: requires exactly this value and refuses any other, naming the version it
#: found. There are no migrations: a file at an older version is regenerated.
#:
#: The value is the tkv MINOR release that introduced the format (0.57 -> 57),
#: so a file's version names the tkv it needs. It moves only when the format
#: does: a release that leaves it alone keeps the version, and every store
#: stays loadable. ``tests/test_schema_version_tracks_release.py`` records a
#: digest of this module's code per version, fails on a code change until the
#: version is bumped to the release it ships in, and refuses a version beyond
#: the next release.
SCHEMA_VERSION = 59

#: Name token for freshly-baked calibration files, e.g. ``model_v59.json``.
BUNDLE_VERSION_TOKEN = f"v{SCHEMA_VERSION}"

#: The two quantizer families an entry can hold.
QUANTIZERS = ("lloyd", "vq2")

#: Which codebook a cell serves: the data-fitted Lloyd-Max codebook (``fit``)
#: or the analytic Gaussian one (``analytic``), by lower pooled MSE.
SERVED_SOURCES = ("fit", "analytic")

#: Top-level keys of formats that no longer exist. A file carrying one is not
#: a store at this version, and the refusal names what it is.
RETIRED_TOP_LEVEL_KEYS = {
    "centroids": "a flat single-fit bundle; the one format is the per-model store",
    "per_channel_scales": "a flat single-fit bundle; scales live in each store entry",
    "byte_budget_table": "pre-solved allocations; smart-mix reads 'allocations'",
    "finalized": "there is no separate finalized stage",
    "marginals": "renamed measured_marginals, then retired",
    "measured_marginals": (
        "per-slot marginals an allocation was solved from at load; each calibrated "
        "budget's allocation is recorded in 'allocations' instead"
    ),
}

#: Retired keys inside an entry's ``calibration`` meta.
RETIRED_CALIBRATION_KEYS = {
    "drift_scales": (
        "stage-2 drift-scale search is retired; its scales were MULTIPLIED INTO "
        "the stored centroids, so a file carrying them serves scaled codebooks"
    ),
    "drift_scaled_K": "stage-2 bookkeeping for drift_scales",
    "weight_proxy": "Fisher weighting never ran",
}

SIDES = ("k", "v")


# ── keys and the codec rule ─────────────────────────────────────────────────


def entry_key(basis: str, quantizer: str) -> str:
    """The key a calibration entry is filed under: ``"<basis>/<quantizer>"``."""
    return f"{basis}/{quantizer}"


def is_store(raw: object) -> bool:
    """Whether ``raw`` has the store's shape."""
    return isinstance(raw, dict) and "bases" in raw and "calibrations" in raw


def bases(store: Mapping) -> list[str]:
    """Basis keys that at least one entry is filed under, sorted."""
    return sorted({e["basis"] for e in (store.get("calibrations") or {}).values()})


def codec_for_width(store: Mapping, basis: str, bits: int) -> str:
    "Selects the quantizer serving a width in a basis."
    from tkv.core import VQ2_SERVABLE_BIT_WIDTHS  # deferred: keeps this module a leaf

    cals = store.get("calibrations") or {}
    if int(bits) in VQ2_SERVABLE_BIT_WIDTHS and entry_key(basis, "vq2") in cals:
        return "vq2"
    return "lloyd"


def entry_for_width(store: Mapping, basis: str, bits: int) -> dict:
    """The entry that serves ``bits`` in ``basis``, or KeyError naming why not."""
    key = entry_key(basis, codec_for_width(store, basis, bits))
    entry = (store.get("calibrations") or {}).get(key)
    if entry is None:
        raise KeyError(
            f"{bits}-bit is served by entry {key!r}, which this store does not "
            f"have (it has {sorted(store.get('calibrations') or {})})"
        )
    return entry


def served_layers(store: Mapping) -> list[str]:
    """The full-attention layers the store serves, as strings, in order."""
    return [str(x) for x in (store.get("model") or {}).get("full_attention_layers") or []]


def layer_head_dim(store: Mapping, lid: str) -> int:
    """``lid``'s head dim: its own (mixed-dim models record it per layer in
    every entry), else the model's."""
    for entry in (store.get("calibrations") or {}).values():
        d = ((entry.get("layers") or {}).get(str(lid)) or {}).get("head_dim")
        if d:
            return int(d)
    return int(store["model"]["head_dim"])


def cell_widths(block: Mapping, side: str) -> list[int]:
    """Widths a layer block carries a codebook cell for on ``side``."""
    pre = f"{side}_bits_"
    return sorted(
        int(k[len(pre) :])
        for k, c in block.items()
        if k.startswith(pre) and isinstance(c, dict) and c.get("centroids")
    )


def widths_available(store: Mapping, basis: str, lid: str, side: str) -> list[int]:
    "Widths available for a layer and side in a basis."
    out = []
    for entry in (store.get("calibrations") or {}).values():
        if entry["basis"] != basis:
            continue
        block = (entry.get("layers") or {}).get(str(lid)) or {}
        for w in cell_widths(block, side):
            if codec_for_width(store, basis, w) == entry["quantizer"]:
                out.append(w)
    return sorted(set(out))


def cell(store: Mapping, basis: str, lid: str, side: str, bits: int) -> dict:
    """The codebook cell serving ``(lid, side)`` at ``bits``, from its entry."""
    entry = entry_for_width(store, basis, bits)
    block = (entry.get("layers") or {}).get(str(lid))
    got = (block or {}).get(f"{side}_bits_{int(bits)}")
    if not isinstance(got, dict) or not got.get("centroids"):
        raise KeyError(
            f"entry {entry_key(basis, entry['quantizer'])!r} has no {side}_bits_{bits} "
            f"cell for layer {lid}"
        )
    return got


def scales(store: Mapping, basis: str, lid: str, side: str, bits: int) -> list[float]:
    "Returns the per-channel pre-scales for the serving entry."
    entry = entry_for_width(store, basis, bits)
    vec = ((entry.get("per_channel_scales") or {}).get(side) or {}).get(str(lid))
    if vec is None:
        raise KeyError(
            f"entry {entry_key(basis, entry['quantizer'])!r} has no {side} "
            f"per_channel_scales for layer {lid}"
        )
    return vec


def iter_cells(store: Mapping) -> Iterator[tuple[str, str, str, dict]]:
    """``(entry key, layer, cell key, cell)`` for every codebook cell,
    including draft-head inline cells."""
    for key, entry in (store.get("calibrations") or {}).items():
        for lid, block in (entry.get("layers") or {}).items():
            for ck, c in block.items():
                if "_bits_" in ck and isinstance(c, dict) and c.get("centroids"):
                    yield key, str(lid), ck, c
        for spec in entry.get("draft_head_layers") or []:
            block = spec.get("centroids") if isinstance(spec, dict) else None
            for ck, c in (block or {}).items():
                if "_bits_" in ck and isinstance(c, dict) and c.get("centroids"):
                    yield key, f"draft_head {spec.get('pattern')!r}", ck, c


# ── validators ──────────────────────────────────────────────────────────────


def retired_key_violations(store: Mapping) -> list[str]:
    out = [f"{k}: {why}" for k, why in RETIRED_TOP_LEVEL_KEYS.items() if k in store]
    for key, entry in (store.get("calibrations") or {}).items():
        meta = entry.get("calibration")
        for k, why in RETIRED_CALIBRATION_KEYS.items():
            if isinstance(meta, dict) and k in meta:
                out.append(f"{key}: calibration.{k}: {why}")
    return out


def served_source_violations(store: Mapping) -> list[str]:
    """Every cell names which codebook it serves and, unless the pick was
    forced (``source_forced``), agrees with ``argmin(calib_mse, gauss_mse)``."""
    out: list[str] = []
    for key, lid, ck, c in iter_cells(store):
        src = c.get("served_source")
        where = f"{key} layer {lid} {ck}"
        if src not in SERVED_SOURCES:
            out.append(f"{where}: served_source={src!r}, expected one of {SERVED_SOURCES}")
            continue
        if c.get("source_forced"):
            continue
        cm, gm = c.get("calib_mse"), c.get("gauss_mse")
        if cm is None or gm is None:
            out.append(f"{where}: served_source={src!r} with no calib_mse/gauss_mse")
            continue
        expect = "analytic" if float(gm) < float(cm) else "fit"
        if src != expect:
            out.append(
                f"{where}: served_source={src!r} but calib_mse={cm:.6g} "
                f"gauss_mse={gm:.6g} select {expect!r}"
            )
    return out


def structure_violations(store: Mapping) -> list[str]:
    "Validates store structure, entries, bases, and layer coverage."
    from tkv.core import VQ2_SERVABLE_BIT_WIDTHS

    out: list[str] = []
    model = store.get("model")
    if not isinstance(model, dict):
        return ["no 'model' block"]
    for k in ("num_kv_heads", "head_dim", "full_attention_layers"):
        if model.get(k) in (None, ""):
            out.append(f"model.{k} is missing")
    have_bases = store.get("bases") or {}
    served = served_layers(store)
    for key, entry in (store.get("calibrations") or {}).items():
        q, b = entry.get("quantizer"), entry.get("basis")
        if q not in QUANTIZERS:
            out.append(f"{key}: quantizer {q!r} is not one of {QUANTIZERS}")
            continue
        if key != entry_key(b, q):
            out.append(f"{key}: filed under the wrong key (basis {b!r}, quantizer {q!r})")
        if b not in have_bases:
            out.append(f"{key}: names basis {b!r}, which the file does not carry")
        layers = entry.get("layers") or {}
        pcs = entry.get("per_channel_scales") or {}
        for lid in served:
            block = layers.get(lid)
            if not isinstance(block, dict):
                out.append(f"{key}: no block for served layer {lid}")
                continue
            for side in SIDES:
                if lid not in (pcs.get(side) or {}):
                    out.append(f"{key}: no {side} per_channel_scales for layer {lid}")
                if q != "vq2":
                    continue
                for bw in VQ2_SERVABLE_BIT_WIDTHS:
                    c = block.get(f"{side}_bits_{bw}")
                    vq = c.get("vq2_centroids") if isinstance(c, dict) else None
                    if not vq:
                        out.append(
                            f"{key} layer {lid}: {side}_bits_{bw} has no vq2_centroids "
                            f"(a vq2 entry carries the full {VQ2_SERVABLE_BIT_WIDTHS} ladder)"
                        )
                    elif len(vq) != 2 * 4**bw:
                        out.append(
                            f"{key} layer {lid} {side}_bits_{bw}: vq2_centroids has "
                            f"{len(vq)} floats, expected {2 * 4**bw}"
                        )
    return out


def store_problems(store: Mapping) -> list[str]:
    "Returns store-level format violations."
    from tkv.bundle.fingerprint import fingerprint_violations

    return (
        retired_key_violations(store)
        + structure_violations(store)
        + served_source_violations(store)
        + fingerprint_violations(store)
    )


def refuse_wrong_format(store: Mapping, path: str) -> None:
    """Raise unless ``store`` is a schema-:data:`SCHEMA_VERSION` calibration store."""
    got = store.get("schema_version") if isinstance(store, dict) else type(store).__name__
    if is_store(store) and got == SCHEMA_VERSION:
        return
    retired = retired_key_violations(store) if isinstance(store, dict) else []
    older = isinstance(got, int) and got < SCHEMA_VERSION
    raise RuntimeError(
        f"TKV calibration file {path} is not a schema-v{SCHEMA_VERSION} calibration "
        f"store (schema_version={got!r}"
        + (f"; {'; '.join(retired)}" if retired else "")
        + "). This runtime reads that one format ONLY and has no migrations: "
        "regenerate it with `python -m tkv.auto_calibrate --model <model> --output "
        "<file>` (add --smartmix for fractional TKV_BITS budgets)."
        + (f" A v{got} file predates v{SCHEMA_VERSION} and is never served." if older else "")
    )


def refuse_violations(problems: list[str], path: str) -> None:
    """Raise one error naming the first violations; a no-op for an empty list."""
    if not problems:
        return
    head = "\n  ".join(problems[:20])
    more = f"\n  ... and {len(problems) - 20} more" if len(problems) > 20 else ""
    raise RuntimeError(
        f"TKV calibration file {path} is stamped schema v{SCHEMA_VERSION} but violates "
        f"it ({len(problems)} problem(s)). Regenerate it with `python -m tkv.auto_calibrate` "
        f"(allocations: add --smartmix).\n  {head}{more}"
    )


def any_entry_scales(store: Mapping) -> Iterator[tuple[str, dict]]:
    "Yields each entry key and its per-channel scales."
    for key, entry in (store.get("calibrations") or {}).items():
        yield key, entry.get("per_channel_scales") or {}


__all__ = [
    "BUNDLE_VERSION_TOKEN",
    "QUANTIZERS",
    "RETIRED_CALIBRATION_KEYS",
    "RETIRED_TOP_LEVEL_KEYS",
    "SCHEMA_VERSION",
    "SERVED_SOURCES",
    "bases",
    "cell",
    "cell_widths",
    "codec_for_width",
    "entry_for_width",
    "entry_key",
    "is_store",
    "iter_cells",
    "layer_head_dim",
    "retired_key_violations",
    "scales",
    "served_layers",
    "served_source_violations",
    "structure_violations",
    "refuse_violations",
    "refuse_wrong_format",
    "store_problems",
    "widths_available",
]
