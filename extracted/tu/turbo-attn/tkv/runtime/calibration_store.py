# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Store model calibration runs, bases, and allocations in one file."

from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
import tempfile
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only
    from collections.abc import Iterable

    import torch

__all__ = [
    "HADAMARD_BASIS",
    "basis_key_for",
    "calibration_key",
    "empty_store",
    "encode_basis",
    "decode_basis",
    "basis_content_sha256",
    "coverage",
    "missing_cells",
    "has_calibration",
    "put_basis",
    "put_calibration",
    "merge_store",
    "load_store",
    "save_store",
    "update_store",
    "is_store",
    "install_basis",
    "put_allocations",
]

from tkv.bundle.model_geometry import MIN_STORE_VERSION  # noqa: E402
from tkv.bundle.schema import (  # noqa: E402
    SCHEMA_VERSION,  # noqa: E402  (leaf module)
    cell_widths,
    is_store,
)
from tkv.bundle.schema import entry_key as calibration_key  # noqa: E402

#: The basis key every store carries. The canonical Hadamard is derived from
#: the padded head dim, so it has no stored payload -- naming it is enough.
HADAMARD_BASIS = "hadamard"

#: How many hex characters of a basis sha256 go into its key. Long enough that
#: two bases of one model cannot collide in practice, short enough that the key
#: stays readable in a log line and in a config.
_KEY_SHA_CHARS = 10


def basis_key_for(kind: str, sha256: str | None = None) -> str:
    "Return the store key for a basis."
    if kind == HADAMARD_BASIS:
        return HADAMARD_BASIS
    if not sha256:
        raise ValueError(f"basis kind {kind!r} needs a sha256 to be keyed by")
    return f"{kind}:{sha256[:_KEY_SHA_CHARS]}"


def empty_store(model: dict[str, Any]) -> dict[str, Any]:
    "Create a store with the canonical Hadamard basis."
    return {
        "schema_version": SCHEMA_VERSION,
        "model": dict(model),
        "bases": {HADAMARD_BASIS: {"kind": HADAMARD_BASIS}},
        "calibrations": {},
    }


def basis_content_sha256(pre: dict[int, dict[str, torch.Tensor]]) -> str:
    "Compute a content hash for basis matrices."
    h = hashlib.sha256()
    for layer in sorted(pre, key=lambda x: int(x)):
        for side in sorted(pre[layer]):
            t = pre[layer][side]
            h.update(f"{int(layer)}/{side}/{tuple(t.shape)}".encode())
            h.update(t.detach().to("cpu").float().contiguous().numpy().tobytes())
    return h.hexdigest()


def encode_basis(
    pre: dict[int, dict[str, torch.Tensor]],
    *,
    kind: str = "oscar",
    spectra: dict | None = None,
    provenance: dict | None = None,
) -> tuple[str, dict[str, Any]]:
    "Encode a fitted basis and return its key and entry."
    sha = basis_content_sha256(pre)
    payload: dict[str, dict[str, dict[str, Any]]] = {}
    for layer in sorted(pre, key=lambda x: int(x)):
        cell: dict[str, dict[str, Any]] = {}
        for side in sorted(pre[layer]):
            t = pre[layer][side].detach().to("cpu").float().contiguous()
            cell[side] = {
                "shape": list(t.shape),
                "b64": base64.b64encode(t.numpy().tobytes()).decode("ascii"),
            }
        payload[str(int(layer))] = cell
    entry: dict[str, Any] = {
        "kind": kind,
        "sha256": sha,
        "dtype": "float32",
        "pre": payload,
    }
    if spectra:
        entry["spectra"] = spectra
    if provenance:
        entry["provenance"] = provenance
    return basis_key_for(kind, sha), entry


def decode_basis(entry: dict[str, Any]) -> dict[int, dict[str, torch.Tensor]]:
    "Decode a stored basis entry into rotation matrices."
    import numpy as np
    import torch

    if entry.get("kind") == HADAMARD_BASIS or "pre" not in entry:
        return {}
    dtype = entry.get("dtype", "float32")
    if dtype != "float32":
        raise ValueError(
            f"basis payload dtype {dtype!r} is not supported; a rotation is "
            f"stored fp32 because its eigenbasis is fit in fp64 and fp32 is "
            f"the narrowest form that does not move the served rotation."
        )
    out: dict[int, dict[str, torch.Tensor]] = {}
    for layer, cell in entry["pre"].items():
        per_side: dict[str, torch.Tensor] = {}
        for side, blob in cell.items():
            raw = base64.b64decode(blob["b64"])
            arr = np.frombuffer(raw, dtype="<f4").reshape(tuple(blob["shape"]))
            per_side[side] = torch.from_numpy(arr.copy())
        out[int(layer)] = per_side
    return out


def put_basis(store: dict[str, Any], key: str, entry: dict[str, Any]) -> None:
    "Add a basis, rejecting conflicting content at its key."
    have = store.setdefault("bases", {}).get(key)
    if have is not None and have.get("sha256") != entry.get("sha256"):
        raise ValueError(
            f"basis {key!r} is already in this store with sha256 "
            f"{have.get('sha256')!r}, and the incoming one is "
            f"{entry.get('sha256')!r}. The key embeds the content hash, so "
            f"this can only happen if two producers hash differently -- "
            f"overwriting would silently move every calibration filed under "
            f"this key into a basis it was not fit in."
        )
    store["bases"][key] = entry


def put_calibration(
    store: dict[str, Any],
    *,
    basis: str,
    quantizer: str,
    layers: dict[str, dict[str, Any]],
    per_channel_scales: dict[str, Any],
    draft_head_layers: list | None = None,
    provenance: dict | None = None,
) -> str:
    "Merge calibration cells into the store and return the entry key."
    if basis not in store.get("bases", {}):
        raise KeyError(
            f"basis {basis!r} is not in this store (have: "
            f"{sorted(store.get('bases', {}))}). Add the basis before the "
            f"calibration fit in it, so an entry can never reference a basis "
            f"the file does not carry."
        )
    key = calibration_key(basis, quantizer)
    entry = store.setdefault("calibrations", {}).setdefault(
        key,
        {
            "basis": basis,
            "quantizer": quantizer,
            "per_channel_scales": {"k": {}, "v": {}},
            "layers": {},
        },
    )
    for side in ("k", "v"):
        entry["per_channel_scales"].setdefault(side, {}).update(per_channel_scales.get(side) or {})
    for lid, cells in layers.items():
        entry["layers"].setdefault(str(lid), {}).update(cells)
    if draft_head_layers is not None:
        entry["draft_head_layers"] = draft_head_layers
    if provenance is not None:
        entry.setdefault("provenance", []).append(provenance)
    return key


def coverage(store: dict[str, Any]) -> dict[str, dict[str, Any]]:
    "Report calibration coverage across layers."
    out: dict[str, dict[str, Any]] = {}
    for key, entry in (store.get("calibrations") or {}).items():
        layers = entry.get("layers") or {}
        per_side: dict[str, set[int] | None] = {"k": None, "v": None}
        for block in layers.values():
            for side in ("k", "v"):
                widths = set(cell_widths(block, side))
                per_side[side] = widths if per_side[side] is None else (per_side[side] & widths)
        out[key] = {
            "basis": entry.get("basis"),
            "quantizer": entry.get("quantizer"),
            "layers": sorted(int(x) for x in layers),
            "k_widths": sorted(per_side["k"] or ()),
            "v_widths": sorted(per_side["v"] or ()),
        }
    return out


def _required_widths(kind: str, bit_width: int) -> tuple[int, ...]:
    "Return required widths for a quantizer and requested width."
    if kind != "vq2":
        return (int(bit_width),)
    from tkv.core import VQ2_SERVABLE_BIT_WIDTHS

    return tuple(sorted(set(VQ2_SERVABLE_BIT_WIDTHS) | {int(bit_width)}))


def missing_cells(
    store: dict[str, Any],
    *,
    basis: str,
    quantizer: str,
    layer_ids: Iterable[int],
    k_bits: int,
    v_bits: int,
) -> list[str]:
    "Return missing calibration cells for the requested configuration."
    key = calibration_key(basis, quantizer)
    entry = (store.get("calibrations") or {}).get(key)
    if entry is None:
        return [f"no calibration {key!r} in this store"]
    widths = {
        "k": _required_widths(quantizer, int(k_bits)),
        "v": _required_widths(quantizer, int(v_bits)),
    }
    layers = entry.get("layers") or {}
    out: list[str] = []
    for lid in layer_ids:
        block = layers.get(str(int(lid)))
        if block is None:
            out.append(f"layer {lid}: absent")
            continue
        for side in ("k", "v"):
            have = set(cell_widths(block, side))
            for bw in widths[side]:
                if bw not in have:
                    out.append(f"layer {lid}: {side}_bits_{bw}")
    return out


def has_calibration(
    store: dict[str, Any],
    *,
    basis: str,
    quantizer: str,
    layer_ids: Iterable[int],
    k_bits: int,
    v_bits: int,
) -> bool:
    """Whether this store can serve this configuration with no further fitting."""
    return not missing_cells(
        store,
        basis=basis,
        quantizer=quantizer,
        layer_ids=layer_ids,
        k_bits=k_bits,
        v_bits=v_bits,
    )


def merge_store(base: dict[str, Any], incoming: dict[str, Any]) -> dict[str, Any]:
    "Merge bases, calibrations, and allocations into the base store."
    from tkv.bundle.fingerprint import FINGERPRINT_KEY, adopt_fingerprint

    adopt_fingerprint(base, (incoming.get("model") or {}).get(FINGERPRINT_KEY))
    for key, entry in (incoming.get("bases") or {}).items():
        put_basis(base, key, entry)
    for entry in (incoming.get("calibrations") or {}).values():
        put_calibration(
            base,
            basis=entry["basis"],
            quantizer=entry["quantizer"],
            layers=entry.get("layers") or {},
            per_channel_scales=entry.get("per_channel_scales") or {},
            draft_head_layers=entry.get("draft_head_layers"),
        )
        merged = base["calibrations"][calibration_key(entry["basis"], entry["quantizer"])]
        # The fit's own record (corpus, runs, tokens, seeding, derived scale
        # exponents) describes the cells it just wrote, so the incoming one
        # replaces the old; dropping it would leave the cells with no record
        # of how they were fit.
        if entry.get("calibration") is not None:
            merged["calibration"] = entry["calibration"]
        for prov in entry.get("provenance") or []:
            merged.setdefault("provenance", []).append(prov)
    for basis, table in (incoming.get("allocations") or {}).items():
        put_allocations(base, basis=basis, table=table)
    return base


def load_store(path: str) -> dict[str, Any]:
    """Read a store at the one schema version, refusing any other shape or version."""
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    got = raw.get("schema_version") if isinstance(raw, dict) else type(raw).__name__
    if not is_store(raw) or got != SCHEMA_VERSION:
        if isinstance(got, int) and got > SCHEMA_VERSION:
            hint = (
                "It was written by a newer turbo-attn than this one; upgrade "
                "turbo-attn rather than regenerating it."
            )
        elif isinstance(got, int) and got < MIN_STORE_VERSION:
            hint = (
                f"This runtime accepts v{MIN_STORE_VERSION} or later only: recalibrate "
                f"with `python -m tkv.auto_calibrate`, or use a v{MIN_STORE_VERSION}+ store."
                + (
                    " A v57 or v58 store, whose codebooks the bumps left unchanged, can "
                    "instead be re-stamped with scripts/restamp_store.py."
                    if got in (57, 58)
                    else ""
                )
            )
        elif isinstance(got, int):
            hint = (
                "There are no migrations: regenerate it. Only a v57 or v58 "
                "store, whose codebooks the bump left unchanged, can instead "
                "be re-stamped with scripts/restamp_store.py."
            )
        else:
            hint = "There are no migrations: regenerate it."
        raise ValueError(
            f"{path} is not a schema-v{SCHEMA_VERSION} calibration store "
            f"(schema_version={got!r}). {hint}"
        )
    return raw


def save_store(path: str, store: dict[str, Any]) -> None:
    "Write a store atomically."
    directory = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".calstore-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(store, fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def update_store(path: str, model: dict[str, Any], mutate) -> dict[str, Any]:
    "Update a store under an exclusive lock and return it."
    import fcntl

    directory = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(directory, exist_ok=True)
    lock_path = f"{path}.lock"
    with open(lock_path, "a+", encoding="utf-8") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
        try:
            store = load_store(path) if os.path.exists(path) else empty_store(model)
            mutate(store)
            save_store(path, store)
            return store
        finally:
            fcntl.flock(lock.fileno(), fcntl.LOCK_UN)


def install_basis(store: dict[str, Any], basis: str) -> str | None:
    "Install a store basis for serving and return its hash."
    from tkv.oscar import set_oscar_table

    bases = store.get("bases") or {}
    entry = bases.get(basis)
    if entry is None:
        raise KeyError(f"basis {basis!r} is not in this store (have {sorted(bases)})")
    if entry.get("kind") == HADAMARD_BASIS:
        set_oscar_table(None)
        return None
    sha = entry["sha256"]
    set_oscar_table(decode_basis(entry), meta={"sha256": sha, "source": f"store:{basis}"})
    return sha


# ── smart-mix allocations ────────────────────────────────────────────────────


def put_allocations(store: dict[str, Any], *, basis: str, table: dict[str, Any]) -> None:
    "Replace the allocation table for a basis."
    if basis not in (store.get("bases") or {}):
        raise KeyError(f"allocations name basis {basis!r}, which this store lacks")
    store.setdefault("allocations", {})[basis] = table
