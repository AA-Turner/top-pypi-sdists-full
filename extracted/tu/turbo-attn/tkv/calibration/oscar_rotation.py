# SPDX-License-Identifier: Apache-2.0
"Fit per-layer OSCAR rotation bases from attention statistics."

from __future__ import annotations

import hashlib
from typing import TYPE_CHECKING

import torch

from tkv.core import padded_dim
from tkv.oscar import bit_reversal_index

if TYPE_CHECKING:  # pragma: no cover - typing only
    from collections.abc import Iterable, Mapping

__all__ = [
    "OscarGramAccumulator",
    "eigenbasis_from_gram",
    "rotation_payload",
    "save_rotation",
    "rotation_sha256",
]

#: The sides a rotation is fit for. Fixed, not configurable: the runtime reads
#: ``pre["k"]`` / ``pre["v"]`` by name (``tkv.oscar.OscarTable``).
SIDES: tuple[str, str] = ("k", "v")


def eigenbasis_from_gram(gram: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    "Compute a permuted eigenbasis and normalized spectrum from a Gram matrix."
    pd = int(gram.shape[-1])
    sym = 0.5 * (gram + gram.T)
    evals, evecs = torch.linalg.eigh(sym)
    order = torch.argsort(evals, descending=True)
    basis = evecs[:, order]
    # ``dominant`` is per COLUMN (argmax over rows), so the element it names in
    # column j is ``basis[dominant[j], j]``. Pairing it the other way round
    # still pins a deterministic sign, but off an element that may be near
    # zero -- and the sign of a near-zero float is what differs between BLAS
    # builds, which is precisely the reproducibility this pin exists to give.
    dominant = torch.argmax(basis.abs(), dim=0)
    sign = torch.sign(basis[dominant, torch.arange(pd, device=basis.device)])
    sign[sign == 0] = 1.0
    basis = basis * sign.unsqueeze(0)
    spectrum = evals[order].clamp_min(0)
    spectrum = spectrum / spectrum.sum().clamp_min(1e-30)
    return basis[:, bit_reversal_index(pd).to(basis.device)], spectrum


class OscarGramAccumulator:
    "Accumulate per-layer, per-head key and value Gram matrices."

    def __init__(
        self,
        layer_ids: Iterable[int],
        *,
        n_kv_heads: int,
        head_dim: int,
        gqa_group: int,
        device: torch.device | str = "cpu",
    ) -> None:
        self.layer_ids = [int(i) for i in layer_ids]
        self.n_kv_heads = int(n_kv_heads)
        self.head_dim = int(head_dim)
        self.gqa_group = int(gqa_group)
        self.padded_dim = int(padded_dim(self.head_dim))
        self._device = torch.device(device)
        self._acc: dict[int, dict[str, torch.Tensor]] = {
            li: {
                side: torch.zeros(
                    self.n_kv_heads,
                    self.padded_dim,
                    self.padded_dim,
                    dtype=torch.float64,
                    device=self._device,
                )
                for side in SIDES
            }
            for li in self.layer_ids
        }
        self._tokens: dict[int, int] = dict.fromkeys(self.layer_ids, 0)

    @property
    def tokens_seen(self) -> Mapping[int, int]:
        """Tokens accumulated per layer. A layer at 0 was never observed."""
        return dict(self._tokens)

    def observe(
        self,
        layer_idx: int,
        query: torch.Tensor,
        attn_out: torch.Tensor,
    ) -> None:
        "Accumulate one attention call's statistics; tensors use (B, n_q_heads, L, D)."
        if layer_idx not in self._acc:
            raise KeyError(
                f"layer {layer_idx} was not declared to this accumulator "
                f"(declared: {self.layer_ids}). A layer that owns a KV cache "
                f"but was not declared would be silently dropped from the fit."
            )
        if query.shape != attn_out.shape:
            raise ValueError(
                f"layer {layer_idx}: query {tuple(query.shape)} and attn_out "
                f"{tuple(attn_out.shape)} must share (B, n_q, L, D); a mismatch "
                f"here means one of them is in the wrong layout."
            )
        # Move to the ACCUMULATOR's device, not the caller's. The Grams may
        # deliberately live on the host -- an in-process capture rides a live
        # serving engine whose card already holds the weights and KV pool -- so
        # a caller handing over CUDA activations must not be required to know
        # that. Doing it here is what makes the accumulator usable from both an
        # offline HF forward and a serving seam without either one guessing.
        q = query.detach().to(device=self._device, dtype=torch.float64)
        o = attn_out.detach().to(device=self._device, dtype=torch.float64)
        batch, n_q, seq, dim = q.shape
        acc = self._acc[layer_idx]
        for j in range(n_q):
            head = j // self.gqa_group
            qj = q[:, j].reshape(-1, dim)
            oj = o[:, j].reshape(-1, dim)
            acc["k"][head, :dim, :dim] += qj.T @ qj
            acc["v"][head, :dim, :dim] += oj.T @ oj
        self._tokens[layer_idx] += batch * seq

    def rotations(self) -> tuple[dict[int, dict[str, torch.Tensor]], dict[str, dict]]:
        "Return rotation bases and spectra; raises if any layer has no observations."
        empty = [li for li, n in self._tokens.items() if n == 0]
        if empty:
            raise RuntimeError(
                f"layers {empty} accumulated no tokens, so their Gram is zero and "
                f"its eigenbasis is an arbitrary frame. A rotation written from it "
                f"would serve and be silently meaningless for those layers. Check "
                f"that the capture hook fires for every KV-cache layer."
            )
        pre: dict[int, dict[str, torch.Tensor]] = {}
        spectra: dict[str, dict] = {}
        for li in self.layer_ids:
            pre[li] = {}
            for side in SIDES:
                mats = []
                spec = []
                for head in range(self.n_kv_heads):
                    basis, eigen = eigenbasis_from_gram(self._acc[li][side][head])
                    mats.append(basis.float().cpu())
                    spec.append(eigen.float().cpu())
                pre[li][side] = torch.stack(mats).contiguous()
                stacked = torch.stack(spec)
                spectra[f"L{li}_{side}"] = {
                    "top1_frac": float(stacked[:, 0].mean()),
                    "top16_frac": float(stacked[:, :16].sum(1).mean()),
                    "participation_ratio": float((1.0 / (stacked**2).sum(1)).mean()),
                }
        return pre, spectra


def rotation_payload(
    pre: dict[int, dict[str, torch.Tensor]],
    meta: dict,
) -> dict:
    """The on-disk structure :func:`tkv.oscar.load_rotation_file` reads."""
    return {"pre": pre, "meta": meta}


def save_rotation(path: str, pre: dict[int, dict[str, torch.Tensor]], meta: dict) -> str:
    "Save the rotation payload and return its SHA-256 digest."
    torch.save(rotation_payload(pre, meta), path)
    return rotation_sha256(path)


def rotation_sha256(path: str) -> str:
    """sha256 of a rotation file, as stamped into a bundle."""
    return hashlib.sha256(open(path, "rb").read()).hexdigest()
