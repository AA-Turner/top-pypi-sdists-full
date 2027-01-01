"""Universal Dual-Scale Posterior-3Di (256-VQ) & 64-D AA-Orthogonalized Fisher-Rao vMF Contextual Token Manifold (v2).

Zero-LUT compact architecture (`66 B/residue` query overhead, `6 B/residue` target store,
`0 B` global `(L, 256) + (L, 1024)` pre-expanded LUTs on Host or GPU):
  - All projection matrices, codebooks, Karlin-Altschul unit-root vMF parameters, and gapped
    extreme-value scale in `_data/univ_tok_p3_v2.npz` are fitted strictly unsupervised on
    >= 1,000 folded open Swiss-Prot proteins mechanically verified to have zero overlap
    (`< 30%` sequence identity and `0` >= 15-AA substrings) with open `SCOPe40` + `CATH40`.
  - Weight-preserving convex structural blend:
      `w_eff(i, j) = w_tok_star * phi_lin(c_Q(i)) * phi_lin(c_T(j))`
      `s_str(i, j) = (1 - w_eff) * (s_3Di_Bayes - b_3Di) + w_eff * (ell_vMF - b_tok)`
    preserving `100%` of `s_3Di_Bayes` whenever `w_eff == 0` (disordered loops or Pass-2 shadow codons).
  - Symmetric `0.05` nat/step (`0..12.75` nats) `uint8` token self-bias over the derived
    `MAT3DI_NATS` Karlin-Altschul window `half_w = 23` on both queries and targets.
"""
from __future__ import annotations
from ._device import backend, driver, inference, send as to_device

import math
from pathlib import Path
import numpy as np

from .dp import _TCONF_SQRT_LUT, compute_tok_self_bias_i8_cpu, derive_3di_ka_equilibrium
from .tables import AA_BG_PROBS, BLOSUM62_NATS, MAT3DI_NATS, PROF_3DI_SCALE

_DEFAULT_NPZ = Path(__file__).resolve().parent / "_data" / "univ_tok_dual_v3.npz"
_LEGACY_V2_NPZ = Path(__file__).resolve().parent / "_data" / "univ_tok_p3_v2.npz"

_EXP_PROF_LUT = np.array(
    [math.exp(float(b if b < 128 else b - 256) / float(PROF_3DI_SCALE)) for b in range(256)],
    dtype=np.float32,
)


class UniversalTokenManifold:
    """Device-cached zero-LUT dual-scale posterior-3Di + 64-D vMF contextual token manifold."""

    def __init__(self, npz_path: str | Path = _DEFAULT_NPZ):
        p = Path(npz_path)
        self.npz_path = p
        d = np.load(p, allow_pickle=False)
        self.format_id = str(d["format_id"].item()) if "format_id" in d.files else "univ_tok_p3_v2"
        self.is_dual_depth = ("mu_aa_mid" in d.files and "W_tok_mid" in d.files)
        self.model_sha256 = str(d["model_sha256"].item()) if "model_sha256" in d.files else ""
        self.mu_aa = np.ascontiguousarray(d["mu_aa"], dtype=np.float32)            # (22, 1024)
        self.W_tok = np.ascontiguousarray(d["W_tok"], dtype=np.float32)            # (1024, 48) or (1024, 64)
        self.mu_aa_mid = np.ascontiguousarray(d["mu_aa_mid"], dtype=np.float32) if self.is_dual_depth else None
        self.W_tok_mid = np.ascontiguousarray(d["W_tok_mid"], dtype=np.float32) if self.is_dual_depth else None
        self.hidden_dim = int(self.W_tok.shape[0])
        self.pq_cb = np.ascontiguousarray(d["pq_cb"], dtype=np.float32)            # (4, 256, 16)
        self.cb_i8 = np.ascontiguousarray(d["cb_i8"], dtype=np.int8)               # (4, 256, 16)
        self.cb_i8_scale = float(d["cb_i8_scale"])
        c256_f16 = np.ascontiguousarray(d["c256_f16"], dtype=np.float16)           # (256, 20)
        self.c256_f32 = np.ascontiguousarray(c256_f16.astype(np.float32))          # (256, 20)
        self.c256_sqrt = np.ascontiguousarray(np.sqrt(np.maximum(0.0, self.c256_f32)), dtype=np.float32)
        self.c256_sq_norm2 = np.ascontiguousarray(np.sum(self.c256_sqrt ** 2, axis=1), dtype=np.float32)
        self.pq_cb_norm2 = np.ascontiguousarray(np.sum(self.pq_cb ** 2, axis=2), dtype=np.float32)  # (4, 256)

        self.kappa_star = float(d["kappa_star"])
        self.psi_star = float(d["psi_star"])
        self.mu_conf_rev = float(d["mu_conf_rev"])
        self.w_tok_star = float(d["w_tok_star"])
        self.w_3di_star = float(1.0 - self.w_tok_star)
        self.gapped_lam_scale = float(d["gapped_lam_scale"]) if "gapped_lam_scale" in d.files else 1.0
        self.gapped_corrob_scale = float(d["gapped_corrob_scale"]) if "gapped_corrob_scale" in d.files else self.gapped_lam_scale

        # Exact float32 scale factors for int8 x int8 dot products:
        # Query z_i8 in [-127, 127] (scale 127.0), Target cb_i8 in [-127, 127] (scale cb_i8_scale)
        self.kappa_over_q_cb = float(np.float32(self.kappa_star / (127.0 * self.cb_i8_scale)))
        self.kappa_over_q_q = float(np.float32(self.kappa_star / (127.0 * 127.0)))
        self.kappa_over_cb_cb = float(np.float32(self.kappa_star / (self.cb_i8_scale * self.cb_i8_scale)))

        _, _, self.half_w_ka = derive_3di_ka_equilibrium(MAT3DI_NATS)
        self.exp_prof_lut = _EXP_PROF_LUT
        self.aa_bg = np.ascontiguousarray(AA_BG_PROBS[:20], dtype=np.float32)
        b62_p = np.exp(BLOSUM62_NATS[:20, :20].astype(np.float64)) * self.aa_bg[None, :]
        b62_p /= b62_p.sum(axis=-1, keepdims=True)
        self.b62_probs = np.ascontiguousarray(b62_p, dtype=np.float32)
        self._dev_cache: dict[str, dict[str, torch.Tensor]] = {}

    def bind_evo_priors(self, aa_bg: np.ndarray, b62_probs: np.ndarray) -> None:
        self.aa_bg = np.ascontiguousarray(aa_bg[:20], dtype=np.float32)
        self.b62_probs = np.ascontiguousarray(b62_probs[:20, :20], dtype=np.float32)
        self._dev_cache.clear()

    def supports_runner(self, runner) -> bool:
        return (
            runner is not None
            and int(getattr(runner, "hidden_size", 0)) == self.hidden_dim
            and getattr(runner, "arch", "prostt5_enc") == "prostt5_enc"
        )

    def _dev_tensors(self, dev) -> dict:
        key = (type(dev), str(dev))
        dt = self._dev_cache.get(key)
        if dt is None:
            dt = {
                "mu_aa": to_device(self.mu_aa, dev),
                "W_tok": to_device(self.W_tok, dev),
                **(
                    {
                        "mu_aa_mid": to_device(self.mu_aa_mid, dev),
                        "W_tok_mid": to_device(self.W_tok_mid, dev),
                        "W_tok_32": to_device(np.ascontiguousarray(self.W_tok[:, :32]), dev),
                        "W_tok_16": to_device(np.ascontiguousarray(self.W_tok[:, 32:]), dev),
                    }
                    if self.is_dual_depth else {}
                ),
                "pq_cb": to_device(self.pq_cb, dev),
                "pq_cb_n2": to_device(self.pq_cb_norm2, dev),
                "c256_sq": to_device(self.c256_sqrt, dev),
                "c256_n2": to_device(self.c256_sq_norm2, dev),
                "d_cb_i8": to_device(self.cb_i8, dev).contiguous(),
                "d_c256_f32": to_device(self.c256_f32, dev).contiguous(),
                "d_exp_prof_lut": to_device(self.exp_prof_lut, dev).contiguous(),
                "aa_bg_log": to_device(np.log(np.maximum(1e-12, self.aa_bg)), dev),
                "b62_probs": to_device(self.b62_probs, dev),
                "b62_nats": to_device(np.ascontiguousarray(BLOSUM62_NATS[:20, :20], dtype=np.float32), dev),
            }
            self._dev_cache[key] = dt
        return dt

    def phi_t_lut8(self, c_cal: float) -> np.ndarray:
        denom = max(0.05, float(c_cal) - self.mu_conf_rev)
        t_c = _TCONF_SQRT_LUT.astype(np.float64) ** 2
        lut = np.clip((t_c - self.mu_conf_rev) / denom, 0.0, 1.0).astype(np.float32)
        lut[0] = 1.0  # legacy unpacked target flag 0 -> full confidence
        return np.ascontiguousarray(lut, dtype=np.float32)

    def phi_u8_from_conf(self, conf: np.ndarray, c_cal: float, enc_mask: np.ndarray | None = None) -> np.ndarray:
        denom = max(0.05, float(c_cal) - self.mu_conf_rev)
        cf = np.asarray(conf, dtype=np.float32)
        cf = np.where(np.isfinite(cf), cf, np.float32(0.0))
        phi = np.clip((cf - np.float32(self.mu_conf_rev)) / np.float32(denom), 0.0, 1.0)
        if enc_mask is not None:
            phi = np.where(enc_mask > 0, phi, np.float32(0.0))
        return np.clip(np.rint(phi * np.float32(255.0)), 0.0, 255.0).astype(np.uint8)

    @inference
    def project_batch_on_device(
        self,
        h_f: torch.Tensor,         # (B, L, 1024) float32 or bfloat16
        p3_f: torch.Tensor,        # (B, L, 20) float32
        aa_idx_t: torch.Tensor,    # (B, L) long/int in 0..21
        need_query_z_i8: bool = True,
        need_target_codes: bool = True,
        *,
        h_mid_f: torch.Tensor | None = None,
        pssm_f: torch.Tensor | None = None,
        c_cal: float = 0.6901,
        _scratch=None,
    ):
        """Project ProstT5 hidden states & 3Di posteriors directly on device in-flight.

        Uses fixed-order row-local CUDA assignment (`_assignment.nearest` + `_assignment.project_linear`
        on power-of-two blocks `16`, `32`, `16`) so every persisted token code is 100% invariant to
        batch height, multi-GPU sharding, and block partitioning.
        """
        import torch
        dev = h_f.device
        dt = self._dev_tensors(dev)
        B, L, D = h_f.shape
        N = B * L
        want_sym_pssm = bool(need_query_z_i8 and self.is_dual_depth and pssm_f is not None)
        if N == 0:
            z_u8 = torch.empty((B, L), dtype=torch.uint8, device=dev)
            z_i32 = torch.empty((B, L), dtype=torch.int32, device=dev)
            z_i8 = torch.empty((B, L, 64), dtype=torch.int8, device=dev) if need_query_z_i8 else None
            if want_sym_pssm:
                z_20 = torch.empty((B, L, 20), dtype=torch.int8, device=dev)
                return (z_u8, z_i32, z_i8, z_20, z_20) if need_target_codes else (None, None, z_i8, z_20, z_20)
            return (z_u8, z_i32, z_i8) if need_target_codes else (None, None, z_i8)

        q_dm_i8 = None
        q_dp_i8 = None
        if want_sym_pssm:
            p3_raw = p3_f.reshape(N, 20).float()
            ps_raw = pssm_f.reshape(N, 20).float()
            aa_flat_q = aa_idx_t.reshape(N)
            valid_row = (aa_flat_q >= 0) & (aa_flat_q < 20) & torch.isfinite(p3_raw).all(dim=-1) & torch.isfinite(ps_raw).all(dim=-1)
            aa_19 = torch.where(valid_row, aa_flat_q, torch.zeros_like(aa_flat_q)).clamp(0, 19).long()
            ps_clean = torch.where(valid_row.unsqueeze(1), ps_raw, 0.0)
            p_evo = torch.softmax(ps_clean + dt["aa_bg_log"], dim=-1)
            p_b62 = dt["b62_probs"].index_select(0, aa_19)
            p_post = 0.5 * p_b62 + 0.5 * p_evo
            dm_q = (torch.log(p_post.clamp_min(1e-5)) - dt["aa_bg_log"]) - dt["b62_nats"].index_select(0, aa_19)
            dp_q = p_post - p_b62
            v_2d = valid_row.unsqueeze(1)
            dm_sc = torch.where(v_2d, (32.0 * dm_q).nan_to_num(0.0, posinf=0.0, neginf=0.0), 0.0).clamp(-127.0, 127.0)
            dp_sc = torch.where(v_2d, (127.0 * dp_q).nan_to_num(0.0, posinf=0.0, neginf=0.0), 0.0).clamp(-127.0, 127.0)
            q_dm_i8 = torch.round(dm_sc).to(torch.int8).view(B, L, 20)
            q_dp_i8 = torch.round(dp_sc).to(torch.int8).view(B, L, 20)

        aa_cl = aa_idx_t.reshape(N).clamp(0, 21).long()
        if _scratch is None:
            hc = dt["mu_aa"].index_select(0, aa_cl)
        else:
            hc = _scratch.view(N, D)
            torch.index_select(dt["mu_aa"], 0, aa_cl, out=hc)
        torch.sub(h_f.reshape(N, D), hc, out=hc)
        assign = None
        proj_fn = None
        if dev.type == "cuda":
            from .quantize import _cuda_assignment
            assign = _cuda_assignment()
            if assign is not None:
                from . import _assignment
                proj_fn = getattr(_assignment, "project_linear", None)

        if self.is_dual_depth and h_mid_f is not None:
            hc_m = dt["mu_aa_mid"].index_select(0, aa_cl)
            torch.sub(h_mid_f.reshape(N, D), hc_m, out=hc_m)
            z12 = proj_fn(hc_m, dt["W_tok_mid"]) if proj_fn is not None else (hc_m @ dt["W_tok_mid"])
            del hc_m
            z12_u = z12 / torch.linalg.norm(z12, dim=1, keepdim=True).clamp_min(1e-8)
            if proj_fn is not None:
                z24 = torch.cat([proj_fn(hc, dt["W_tok_32"]), proj_fn(hc, dt["W_tok_16"])], dim=1)
            else:
                z24 = hc @ dt["W_tok"]
            z24_u = z24 / torch.linalg.norm(z24, dim=1, keepdim=True).clamp_min(1e-8)
            c_fixed = math.sqrt(0.75)  # exact sqrt(48 / 64): 3 of 4 PQ4 bytes
            s_fixed = 0.5              # exact sqrt(16 / 64): 1 of 4 PQ4 bytes
            z_q = torch.cat([s_fixed * z12_u, c_fixed * z24_u], dim=1)
            z_i8 = torch.round((z_q * 127.0).nan_to_num(0.0, posinf=0.0, neginf=0.0).clamp(-127.0, 127.0)).to(torch.int8).view(B, L, 64) if need_query_z_i8 else None
            if not need_target_codes:
                return (None, None, z_i8, q_dm_i8, q_dp_i8) if want_sym_pssm else (None, None, z_i8)
            # Non-inflating window foldability damping on target PQ4 Byte 0 (100% row-local -> 1b == 4b == --resume!):
            valid_m = (aa_idx_t < 20).to(torch.float32)
            p3_b = p3_f.reshape(B, L, 20).nan_to_num(0.05, posinf=0.05, neginf=0.05).clamp_min(1e-9)
            p3_b = p3_b / p3_b.sum(dim=-1, keepdim=True).clamp_min(1e-9)
            cf_b = (1.0 + (p3_b * torch.log(p3_b)).sum(dim=-1) / math.log(20.0)).clamp(0.0, 1.0)
            v_cnt = valid_m.sum(dim=1, keepdim=True)
            mc_b = torch.where(v_cnt > 0, (cf_b * valid_m).sum(dim=1, keepdim=True) / v_cnt.clamp_min(1.0), torch.zeros_like(v_cnt))
            phi_b = ((mc_b - float(self.mu_conf_rev)) / max(0.05, float(c_cal) - float(self.mu_conf_rev))).clamp(0.0, 1.0)
            s_row = (s_fixed * phi_b).expand(B, L).reshape(N, 1)
            z = torch.cat([s_row * z12_u, c_fixed * z24_u], dim=1)
        else:
            if self.is_dual_depth:
                # Fallback only if caller omitted h_mid_f: zero L12 byte, fixed sqrt(3)/2 L24 bytes
                z24 = (torch.cat([proj_fn(hc, dt["W_tok_32"]), proj_fn(hc, dt["W_tok_16"])], dim=1)
                       if proj_fn is not None else (hc @ dt["W_tok"]))
                z24_u = z24 / torch.linalg.norm(z24, dim=1, keepdim=True).clamp_min(1e-8)
                z = torch.cat([torch.zeros((N, 16), dtype=z24_u.dtype, device=dev), math.sqrt(0.75) * z24_u], dim=1)
            else:
                z = proj_fn(hc, dt["W_tok"]) if proj_fn is not None else (hc @ dt["W_tok"])
                z = z / torch.linalg.norm(z, dim=1, keepdim=True).clamp_min(1e-8)
            z_i8 = torch.round((z * 127.0).nan_to_num(0.0, posinf=0.0, neginf=0.0).clamp(-127.0, 127.0)).to(torch.int8).view(B, L, 64) if need_query_z_i8 else None
            if not need_target_codes:
                return (None, None, z_i8, q_dm_i8, q_dp_i8) if want_sym_pssm else (None, None, z_i8)

        sp3 = torch.sqrt(p3_f.reshape(N, 20).nan_to_num(0.05, posinf=0.05, neginf=0.05).clamp_min(0.0))
        if assign is not None:
            p3_vq = assign(sp3, dt["c256_sq"].unsqueeze(0), dt["c256_n2"].unsqueeze(0)).reshape(B, L)
            pq_u8 = assign(z, dt["pq_cb"], dt["pq_cb_n2"]).to(torch.int32)
            pq_u32 = (
                pq_u8[:, 0]
                | (pq_u8[:, 1] << 8)
                | (pq_u8[:, 2] << 16)
                | ((pq_u8[:, 3] & 0xFF) << 24)
            ).view(B, L)
        else:
            d2_p3 = dt["c256_n2"].unsqueeze(0) - 2.0 * (sp3 @ dt["c256_sq"].T)
            p3_vq = torch.argmin(d2_p3, dim=1).to(torch.uint8).view(B, L)
            pq_u32 = torch.zeros((N,), dtype=torch.int32, device=dev)
            for m in range(4):
                zm = z[:, m * 16 : (m + 1) * 16]
                cb_m = dt["pq_cb"][m]
                d2_m = dt["pq_cb_n2"][m].unsqueeze(0) - 2.0 * (zm @ cb_m.T)
                cm = torch.argmin(d2_m, dim=1).to(torch.int32)
                if m == 3:
                    pq_u32 = pq_u32 | ((cm & 0xFF) << 24)
                else:
                    pq_u32 = pq_u32 | (cm << (8 * m))
            pq_u32 = pq_u32.view(B, L)

        return (p3_vq, pq_u32, z_i8, q_dm_i8, q_dp_i8) if want_sym_pssm else (p3_vq, pq_u32, z_i8)

    def compute_target_tok_bias_u8(
        self,
        t_offsets: np.ndarray,
        t_aa_flat: np.ndarray,
        t_tok_pq4: np.ndarray,
    ) -> np.ndarray:
        return compute_tok_self_bias_i8_cpu(
            t_offsets, t_aa_flat, None, t_tok_pq4, self.cb_i8,
            self.kappa_over_cb_cb, self.half_w_ka, stride=1,
        )

    def wq_lut8(self, c_cal: float) -> np.ndarray:
        c_cal_eff = max(0.1, float(c_cal))
        lut_vals = np.clip((_TCONF_SQRT_LUT.astype(np.float64) ** 2) / c_cal_eff, 0.0, 1.0).astype(np.float32)
        lut_vals[0] = 1.0
        return lut_vals

    def build_query_buffers(
        self,
        s_offsets: np.ndarray,
        q_aa_flat: np.ndarray,
        q_conf_flat: np.ndarray,
        q_z_i8_flat: np.ndarray,
        c_cal: float,
        q_stride: int = 1,
        q_enc_mask: np.ndarray | None = None,
        q_dm_i8_flat: np.ndarray | None = None,
        q_dp_i8_flat: np.ndarray | None = None,
        damp_pssm_by_mol_fold: bool = True,
        q_dm_raw_i8_flat: np.ndarray | None = None,
        q_dp_raw_i8_flat: np.ndarray | None = None,
        in_place_z: bool = False,
    ) -> dict[str, np.ndarray | float]:
        """Build compact `66 B/res` (+ optional `40 B/res` symmetric 20-AA PP) query buffers."""
        from .dp import _DUAL_LIB

        s_off_c = np.ascontiguousarray(s_offsets, dtype=np.int64)
        aa_c = np.ascontiguousarray(q_aa_flat, dtype=np.uint8)
        cf_c = np.ascontiguousarray(q_conf_flat, dtype=np.float32)
        enc_c = np.ascontiguousarray(q_enc_mask, dtype=np.uint8) if q_enc_mask is not None else None
        qz_in = np.ascontiguousarray(q_z_i8_flat, dtype=np.int8)
        Ns = max(0, len(s_off_c) - 1)
        tot_r = len(aa_c)

        has_pp = (q_dm_i8_flat is not None and q_dp_i8_flat is not None)
        do_z_damp = bool(self.is_dual_depth and len(qz_in) > 0 and qz_in.shape[1] == 64)
        do_sym_cpp = bool(has_pp and damp_pssm_by_mol_fold and tot_r > 0)

        phi_mol_seq: np.ndarray | None = None
        qdm_out: np.ndarray | None = None
        qdp_out: np.ndarray | None = None
        qdm_raw_save: np.ndarray | None = q_dm_raw_i8_flat
        qdp_raw_save: np.ndarray | None = q_dp_raw_i8_flat

        if (do_z_damp or do_sym_cpp) and Ns > 0 and _DUAL_LIB is not None and hasattr(_DUAL_LIB, "parallax_mol_damp_and_sym_pp_cpp"):
            qz = (qz_in if (in_place_z and qz_in.flags.writeable) else np.empty_like(qz_in)) if do_z_damp else qz_in
            phi_mol_seq = np.zeros(Ns, dtype=np.float32) if do_z_damp else np.ones(Ns, dtype=np.float32)
            wq_lut = np.ascontiguousarray(self.wq_lut8(c_cal), dtype=np.float32)
            if do_sym_cpp:
                dm_raw_c = np.ascontiguousarray(q_dm_i8_flat, dtype=np.int8)
                dp_raw_c = np.ascontiguousarray(q_dp_i8_flat, dtype=np.int8)
                qdm_raw_save = dm_raw_c
                qdp_raw_save = dp_raw_c
                qdm_out = np.empty((tot_r, 20), dtype=np.int8)
                qdp_out = np.empty((tot_r, 20), dtype=np.int8)
            else:
                dm_raw_c = None
                dp_raw_c = None
            _DUAL_LIB.parallax_mol_damp_and_sym_pp_cpp(
                int(Ns),
                s_off_c.ctypes.data,
                aa_c.ctypes.data,
                cf_c.ctypes.data,
                enc_c.ctypes.data if enc_c is not None else 0,
                qz_in.ctypes.data if len(qz_in) > 0 else 0,
                qz.ctypes.data if len(qz) > 0 else 0,
                phi_mol_seq.ctypes.data,
                dm_raw_c.ctypes.data if dm_raw_c is not None else 0,
                dp_raw_c.ctypes.data if dp_raw_c is not None else 0,
                qdm_out.ctypes.data if qdm_out is not None else 0,
                qdp_out.ctypes.data if qdp_out is not None else 0,
                wq_lut.ctypes.data,
                float(self.mu_conf_rev),
                float(max(0.1, float(c_cal))),
                int(self.half_w_ka),
                int(q_stride),
                int(do_z_damp),
                int(do_sym_cpp),
            )
        else:
            qz = qz_in
            if do_z_damp:
                qz, phi_mol_seq = self._apply_query_mol_fold_damping(
                    s_off_c, aa_c, cf_c, qz_in, float(c_cal), int(q_stride), enc_c, return_phi_mol=True,
                )

        q_phi_u8 = self.phi_u8_from_conf(cf_c, c_cal, enc_mask=enc_c)
        q_tb_u8 = compute_tok_self_bias_i8_cpu(
            s_off_c, aa_c, qz, None, self.cb_i8,
            self.kappa_over_q_q, self.half_w_ka, stride=int(q_stride),
        )
        if enc_c is not None:
            q_tb_u8 = np.where(enc_c > 0, q_tb_u8, np.uint8(0))
        out_b: dict[str, np.ndarray | float] = {
            "q_z_i8": qz,
            "q_phi_u8": q_phi_u8,
            "q_tok_bias_u8": q_tb_u8,
            "cb_i8": self.cb_i8,
            "c256_f32": self.c256_f32,
            "exp_prof_lut": self.exp_prof_lut,
            "phi_t_lut8": self.phi_t_lut8(c_cal),
            "w_tok": float(self.w_tok_star),
            "kappa_over_denom": float(self.kappa_over_q_cb),
            "psi_tok": float(self.psi_star),
        }
        if has_pp:
            if qdm_out is None or qdp_out is None:
                qdm_in = np.ascontiguousarray(q_dm_i8_flat, dtype=np.int8)
                qdp_in = np.ascontiguousarray(q_dp_i8_flat, dtype=np.int8)
                if damp_pssm_by_mol_fold:
                    qdm_raw_save = qdm_in
                    qdp_raw_save = qdp_in
                    if tot_r > 0:
                        qdm_out, qdp_out = self._finalize_sym_pp_python(
                            s_off_c, aa_c, cf_c, qdm_in, qdp_in, float(c_cal), int(q_stride), enc_c, phi_mol_seq,
                        )
                    else:
                        qdm_out, qdp_out = qdm_in, qdp_in
                else:
                    qdm_out = qdm_in
                    qdp_out = qdp_in
                    inv_m = (aa_c >= 20)
                    if enc_c is not None:
                        inv_m = inv_m | (enc_c == 0)
                    if np.any(inv_m):
                        qdm_out = qdm_out.copy()
                        qdp_out = qdp_out.copy()
                        qdm_out[inv_m] = 0
                        qdp_out[inv_m] = 0
            out_b["q_dm_i8"] = qdm_out
            out_b["q_dp_i8"] = qdp_out
            if qdm_raw_save is not None and qdp_raw_save is not None:
                out_b["q_dm_raw_i8"] = np.ascontiguousarray(qdm_raw_save, dtype=np.int8)
                out_b["q_dp_raw_i8"] = np.ascontiguousarray(qdp_raw_save, dtype=np.int8)
        return out_b

    def _dedrift_query_pssm_local_window(
        self,
        s_offsets: np.ndarray,
        q_aa_flat: np.ndarray,
        qdm: np.ndarray,
        qdp: np.ndarray,
        q_stride: int,
        q_enc_mask: np.ndarray | None,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Exact int64-prefix-sum symmetric leave-one-out [-half_w_ka, +half_w_ka] (excluding i) de-drifting."""
        dm_f, dp_f = self._dedrift_query_pssm_local_window_f32(s_offsets, q_aa_flat, qdm, qdp, q_stride, q_enc_mask)
        return (
            np.clip(np.rint(dm_f), -127.0, 127.0).astype(np.int8),
            np.clip(np.rint(dp_f), -127.0, 127.0).astype(np.int8),
        )

    def _dedrift_query_pssm_local_window_f32(
        self,
        s_offsets: np.ndarray,
        q_aa_flat: np.ndarray,
        qdm: np.ndarray,
        qdp: np.ndarray,
        q_stride: int,
        q_enc_mask: np.ndarray | None,
    ) -> tuple[np.ndarray, np.ndarray]:
        hw = max(1, int(self.half_w_ka))
        step = 1 if int(q_stride) == 1 else 3
        tot = len(q_aa_flat)
        dm_out = np.zeros((tot, 20), dtype=np.float32)
        dp_out = np.zeros((tot, 20), dtype=np.float32)
        valid_all = (q_aa_flat < 20)
        if q_enc_mask is not None:
            valid_all = valid_all & (q_enc_mask > 0)
        Ns = len(s_offsets) - 1
        for si in range(Ns):
            s0, s1 = int(s_offsets[si]), int(s_offsets[si + 1])
            if s1 <= s0:
                continue
            n_ph = 1 if step == 1 else 3
            for ph in range(n_ph):
                sl = slice(s0 + ph, s1, step)
                v_p = valid_all[sl]
                m = len(v_p)
                if m == 0 or not np.any(v_p):
                    continue
                vi64 = v_p.astype(np.int64)[:, None]
                dmi64 = qdm[sl].astype(np.int64) * vi64
                dpi64 = qdp[sl].astype(np.int64) * vi64
                cs_v = np.zeros((m + 1, 1), dtype=np.int64)
                cs_dm = np.zeros((m + 1, 20), dtype=np.int64)
                cs_dp = np.zeros((m + 1, 20), dtype=np.int64)
                np.cumsum(vi64, axis=0, out=cs_v[1:])
                np.cumsum(dmi64, axis=0, out=cs_dm[1:])
                np.cumsum(dpi64, axis=0, out=cs_dp[1:])
                idx = np.arange(m, dtype=np.int64)
                lo = np.maximum(0, idx - hw)
                hi = np.minimum(m, idx + hw + 1)
                cnt = ((cs_v[hi] - cs_v[lo]) - vi64).astype(np.float32)
                has_nb = (cnt > 0.0) & v_p[:, None]
                safe_cnt = np.where(cnt > 0.0, cnt, 1.0)
                shrink = np.where(has_nb, cnt / (cnt + 1.0), 0.0)
                nb_dm = ((cs_dm[hi] - cs_dm[lo]) - dmi64).astype(np.float32) / safe_cnt
                nb_dp = ((cs_dp[hi] - cs_dp[lo]) - dpi64).astype(np.float32) / safe_cnt
                dm_c = dmi64.astype(np.float32) - shrink * np.maximum(0.0, nb_dm)
                dp_c = dpi64.astype(np.float32) - shrink * nb_dp
                dm_out[sl] = np.where(v_p[:, None], dm_c, 0.0)
                dp_out[sl] = np.where(v_p[:, None], dp_c, 0.0)
        return dm_out, dp_out

    def _finalize_sym_pp_python(
        self,
        s_offsets: np.ndarray,
        q_aa_flat: np.ndarray,
        q_conf_flat: np.ndarray,
        qdm_raw: np.ndarray,
        qdp_raw: np.ndarray,
        c_cal: float,
        q_stride: int,
        q_enc_mask: np.ndarray | None,
        phi_mol_seq: np.ndarray | None,
    ) -> tuple[np.ndarray, np.ndarray]:
        dm_dd, dp_dd = self._dedrift_query_pssm_local_window_f32(s_offsets, q_aa_flat, qdm_raw, qdp_raw, q_stride, q_enc_mask)
        tot = len(q_aa_flat)
        valid = (q_aa_flat < 20)
        if q_enc_mask is not None:
            valid = valid & (q_enc_mask > 0)
        cf = np.asarray(q_conf_flat, dtype=np.float32)
        cf_clean = np.where(np.isfinite(cf), np.clip(cf, 0.0, 1.0), np.float32(0.0))
        c_code = 1 + np.rint(np.clip(cf_clean * 6.0, 0.0, 6.0)).astype(np.int32)
        wq = self.wq_lut8(c_cal)[c_code]
        if phi_mol_seq is not None and len(phi_mol_seq) == len(s_offsets) - 1:
            row_phi = np.repeat(phi_mol_seq.astype(np.float32), np.diff(s_offsets))
        else:
            row_phi = np.ones(tot, dtype=np.float32)
        alpha_q = np.where(valid, row_phi * wq, np.float32(0.0))
        inv_n = (1.0 / np.sqrt(1.0 + alpha_q * alpha_q)).astype(np.float32)
        cq = (alpha_q * inv_n)[:, None]
        ct_m1 = (inv_n - 1.0)[:, None]
        aq_2d = alpha_q[:, None]
        eye_qa = (np.arange(20, dtype=np.uint8)[None, :] == np.minimum(19, q_aa_flat)[:, None]).astype(np.float32)
        dm_sc = np.where(alpha_q[:, None] > 0.0, cq * dm_dd, 0.0)
        dp_sc = np.where(alpha_q[:, None] > 0.0, aq_2d * dp_dd + 127.0 * ct_m1 * eye_qa, 0.0)
        return (
            np.clip(np.rint(dm_sc), -127.0, 127.0).astype(np.int8),
            np.clip(np.rint(dp_sc), -127.0, 127.0).astype(np.int8),
        )

    def _apply_query_mol_fold_damping(
        self,
        s_offsets: np.ndarray,
        q_aa_flat: np.ndarray,
        q_conf_flat: np.ndarray,
        qz_in: np.ndarray,
        c_cal: float,
        q_stride: int,
        q_enc_mask: np.ndarray | None,
        return_phi_mol: bool = False,
    ):
        out = np.array(qz_in, dtype=np.int8, copy=True)
        zf = out.astype(np.float32)
        zf = np.where(np.isfinite(zf), zf, np.float32(0.0))
        cf_all = np.asarray(q_conf_flat, dtype=np.float64)
        cf_fin = np.isfinite(cf_all)
        denom = max(0.05, float(c_cal) - float(self.mu_conf_rev))
        c_fixed = math.sqrt(0.75)
        w_seg = max(1, int(self.half_w_ka))
        Ns = len(s_offsets) - 1
        phi_arr = np.zeros(Ns, dtype=np.float32)
        for si in range(Ns):
            s0, s1 = int(s_offsets[si]), int(s_offsets[si + 1])
            if s1 <= s0:
                continue
            if q_stride == 1:
                valid = (q_aa_flat[s0:s1] < 20) & cf_fin[s0:s1]
                if q_enc_mask is not None:
                    valid = valid & (q_enc_mask[s0:s1] > 0)
                mc = float(np.mean(cf_all[s0:s1][valid])) if np.any(valid) else 0.0
            else:
                mc = 0.0
                for ph in range(3):
                    sl_p = slice(s0 + ph, s1, 3)
                    aa_p = q_aa_flat[sl_p]
                    if len(aa_p) == 0:
                        continue
                    valid_p = (aa_p < 20) & cf_fin[sl_p]
                    if q_enc_mask is not None:
                        valid_p = valid_p & (q_enc_mask[sl_p] > 0)
                    if not np.any(valid_p):
                        continue
                    cf_p = cf_all[sl_p]
                    pad_v = np.empty(len(valid_p) + 2, dtype=bool)
                    pad_v[0] = False
                    pad_v[1:-1] = valid_p
                    pad_v[-1] = False
                    edges = np.flatnonzero(pad_v[1:] != pad_v[:-1])
                    for r0, r1 in zip(edges[0::2], edges[1::2]):
                        run_len = int(r1 - r0)
                        if run_len <= 0:
                            continue
                        vals_r = cf_p[r0:r1]
                        if run_len <= w_seg:
                            w_eff = min(len(aa_p), w_seg)
                            if run_len <= w_eff:
                                mc_r = float(np.sum(vals_r)) / float(max(1, w_eff))
                            else:
                                mc_r = float(np.mean(vals_r))
                        else:
                            cs_r = np.empty(run_len + 1, dtype=np.float64)
                            cs_r[0] = 0.0
                            np.cumsum(vals_r, out=cs_r[1:])
                            mc_r = float(np.max((cs_r[w_seg:] - cs_r[:-w_seg]) / float(w_seg)))
                        if mc_r > mc:
                            mc = mc_r
            phi_m = float(np.clip((mc - float(self.mu_conf_rev)) / denom, 0.0, 1.0))
            phi_arr[si] = phi_m
            s_w = 0.5 * phi_m
            z12 = zf[s0:s1, :16]
            z24 = zf[s0:s1, 16:]
            n12 = np.linalg.norm(z12, axis=1, keepdims=True)
            n24 = np.linalg.norm(z24, axis=1, keepdims=True)
            has_r = (n12 + n24).squeeze(-1) > 1e-3
            if np.any(has_r):
                z12_u = np.where(n12 > 1e-4, z12 / np.maximum(1e-4, n12), 0.0)
                z24_u = np.where(n24 > 1e-4, z24 / np.maximum(1e-4, n24), 0.0)
                z_new = np.concatenate([s_w * z12_u, c_fixed * z24_u], axis=1)
                z_new = np.where(np.isfinite(z_new), z_new, 0.0)
                out[s0:s1][has_r] = np.clip(np.rint(z_new[has_r] * 127.0), -127.0, 127.0).astype(np.int8)
        return (out, phi_arr) if return_phi_mol else out

    def attach_to_q_gpu(
        self,
        q_gpu: dict | None,
        q_tok: dict | None,
        dev: torch.device,
        *,
        reuse_dm_dp: bool = False,
    ) -> None:
        if q_gpu is None or q_tok is None:
            return
        dt = self._dev_tensors(dev)
        xp = backend(dev)
        q_gpu["q_z_i8"] = (q_tok["q_z_i8"] if xp.cuda is driver
                           else xp.from_numpy(q_tok["q_z_i8"]))
        q_gpu["q_phi_u8"] = to_device(q_tok["q_phi_u8"], dev, non_blocking=True)
        q_gpu["q_tok_bias_u8"] = to_device(q_tok["q_tok_bias_u8"], dev, non_blocking=True)
        if q_tok.get("q_dm_i8") is not None and q_tok.get("q_dp_i8") is not None:
            if not reuse_dm_dp or "q_dm_i8" not in q_gpu or q_gpu["q_dm_i8"].shape != q_tok["q_dm_i8"].shape:
                q_gpu["q_dm_i8"] = to_device(q_tok["q_dm_i8"], dev, non_blocking=True)
            if not reuse_dm_dp or "q_dp_i8" not in q_gpu or q_gpu["q_dp_i8"].shape != q_tok["q_dp_i8"].shape:
                q_gpu["q_dp_i8"] = to_device(q_tok["q_dp_i8"], dev, non_blocking=True)
        q_gpu["_tok_cb_i8"] = dt["d_cb_i8"]
        q_gpu["_tok_c256_f32"] = dt["d_c256_f32"]
        q_gpu["_tok_exp_prof_lut"] = dt["d_exp_prof_lut"]
        q_gpu["_tok_meta"] = {
            "phi_t_lut8": q_tok["phi_t_lut8"],
            "exp_prof_lut": q_tok["exp_prof_lut"],
            "w_tok": float(q_tok["w_tok"]),
            "kappa_over_denom": float(q_tok["kappa_over_denom"]),
            "psi_tok": float(q_tok["psi_tok"]),
        }
        q_gpu["_host_tok"] = q_tok


_CACHED_TOK_MANIFOLD: UniversalTokenManifold | None = None
_TOK_TRIED = False


def load_default_token_manifold() -> UniversalTokenManifold | None:
    global _CACHED_TOK_MANIFOLD, _TOK_TRIED
    if _TOK_TRIED:
        return _CACHED_TOK_MANIFOLD
    _TOK_TRIED = True
    if _DEFAULT_NPZ.is_file():
        try:
            _CACHED_TOK_MANIFOLD = UniversalTokenManifold(_DEFAULT_NPZ)
        except Exception:
            _CACHED_TOK_MANIFOLD = None
    return _CACHED_TOK_MANIFOLD


_CACHED_LEGACY_TOK_MANIFOLD: UniversalTokenManifold | None = None
_LEGACY_TOK_TRIED = False


def load_legacy_token_manifold() -> UniversalTokenManifold | None:
    global _CACHED_LEGACY_TOK_MANIFOLD, _LEGACY_TOK_TRIED
    if _LEGACY_TOK_TRIED:
        return _CACHED_LEGACY_TOK_MANIFOLD
    _LEGACY_TOK_TRIED = True
    if _LEGACY_V2_NPZ.is_file():
        try:
            _CACHED_LEGACY_TOK_MANIFOLD = UniversalTokenManifold(_LEGACY_V2_NPZ)
        except Exception:
            _CACHED_LEGACY_TOK_MANIFOLD = None
    return _CACHED_LEGACY_TOK_MANIFOLD
