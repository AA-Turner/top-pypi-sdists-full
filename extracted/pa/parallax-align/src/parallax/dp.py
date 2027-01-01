"""PARALLAX v0.8 Unified 2-Strand Native 3-Phase Frameshift + Stop-Codon-Tolerant Smith-Waterman DP.
Supports bidirectional 3Di compositional bias (query + target, 1 B/res) across:
  1) __half2 packed CUDA warp-shuffle dual-channel kernel (`libparallax_cuda.so`) on NVIDIA GPUs
  2) 32-wide AVX-512 int16 OpenMP dual-channel kernel (`libparallax_fast.{so,dylib}`) with portable OpenMP fallback
  3) Portable Numba parallel CPU fallback
"""

from __future__ import annotations
from ._device import backend, driver, fetch as to_host, send as to_device

import math
from .tables import PROF_3DI_SCALE
import ctypes
from pathlib import Path
from typing import NamedTuple
import numpy as np

_TCONF_SQRT_LUT = np.array([1.0, 0.0, 0.40824829, 0.57735027, 0.70710678, 0.81649658, 0.91287093, 1.0], dtype=np.float32)
from ._fallback import njit, prange


_KA_3DI_EQ_CACHE: dict[bytes, tuple[np.ndarray, float, int]] = {}


def derive_3di_ka_equilibrium(m3di: np.ndarray) -> tuple[np.ndarray, float, int]:
    """Solve the unique Karlin-Altschul stationary equilibrium pi0 of a 20x20 structural
    substitution matrix M via exp(lambda0 * M) @ pi0 = 1, pi0 > 0, sum(pi0) = 1.
    Returns (pi0_f64, mu0 = pi0^T M pi0, half_w = max(1, round(exp(H(pi0)) / H_rel(M, lam0, pi0)))).
    100% matrix-intrinsic (zero database or block dependence -> exact 1b == Nb invariance
    and zero self-cancellation on 1-protein tblastn or homogeneous coiled-coil targets).
    """
    m_f32 = np.ascontiguousarray(m3di[:20, :20], dtype=np.float32)
    key = m_f32.tobytes()
    cached = _KA_3DI_EQ_CACHE.get(key)
    if cached is not None:
        return cached

    m64 = m_f32.astype(np.float64)
    ones = np.ones(20, dtype=np.float64)
    pi0 = None
    lam_m64 = None
    max_diag = float(np.max(np.diag(m64))) if bool(np.isfinite(m64).all()) else 0.0
    if bool(np.isfinite(m64).all()) and float(np.min(m64)) < 0.0 < max_diag:
        # Normalize M by max(diag(M)) so the positive-cone bracket is 100% invariant to M -> c*M for all c > 0!
        m_norm = m64 / max_diag
        lo_b = None
        hi_b = None
        for g_u in (0.1, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0, 32.0):
            try:
                pg = np.linalg.solve(np.exp(np.clip(g_u * m_norm, -50.0, 50.0)), ones)
                pos_g = bool(np.all(pg > 0.0))
                s_g = float(np.sum(pg)) if pos_g else -1.0
            except np.linalg.LinAlgError:
                pos_g = False
                s_g = -1.0
            if pos_g and s_g > 1.0:
                lo_b = g_u
            elif lo_b is not None and pos_g and s_g <= 1.0:
                hi_b = g_u
                break
        if lo_b is not None and hi_b is not None:
            lo, hi = lo_b, hi_b
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                try:
                    p_try = np.linalg.solve(np.exp(np.clip(mid * m_norm, -50.0, 50.0)), ones)
                    if np.all(p_try > 0.0) and float(np.sum(p_try)) > 1.0:
                        lo = mid
                    else:
                        hi = mid
                except np.linalg.LinAlgError:
                    hi = mid
            try:
                lam_u = 0.5 * (lo + hi)
                p_sol = np.linalg.solve(np.exp(np.clip(lam_u * m_norm, -50.0, 50.0)), ones)
                if np.all(p_sol > 0.0) and abs(float(np.sum(p_sol)) - 1.0) < 1e-6:
                    pi0 = p_sol / float(np.sum(p_sol))
                    lam_m64 = lam_u * m_norm
            except np.linalg.LinAlgError:
                pi0 = None

    if pi0 is None:
        pi0 = np.full(20, 0.05, dtype=np.float64)

    pi0_c = np.ascontiguousarray(pi0, dtype=np.float64)
    mu0 = float(pi0_c @ m64 @ pi0_c)
    # Zero-constant scale-invariant Karlin-Altschul characteristic window:
    # N_eff(pi0) / H_rel(M, lam0, pi0) = round(22.6347) = 23 on MAT3DI_NATS (invariant to M -> c*M for all c > 0).
    n_eff = math.exp(-float(np.sum(pi0_c * np.log(np.maximum(1e-15, pi0_c)))))
    if lam_m64 is not None:
        q_ka = (pi0_c[:, None] * pi0_c[None, :]) * np.exp(np.clip(lam_m64, -50.0, 50.0))
        h_rel = max(1e-12, float(np.sum(q_ka * lam_m64)))
        half_w = max(1, int(round(n_eff / h_rel)))
    else:
        half_w = max(1, int(round(n_eff)))
    res = (pi0_c, mu0, half_w)
    if len(_KA_3DI_EQ_CACHE) < 16:
        _KA_3DI_EQ_CACHE[key] = res
    return res

# Prior total concentration alpha0 = sum(pi0) = 1.0 under unit-sample Dirichlet(1 * pi0) prior
_COMP_BIAS_PRIOR_MASS = 1.0


@njit(parallel=True, cache=True)
def _comp_bias_hard_nb(
    q_offsets: np.ndarray, q_aa_flat: np.ndarray, q_3di_flat: np.ndarray,
    m3di: np.ndarray, mu_glob: float, alpha0: float, half_win: int, q_stride: int,
) -> np.ndarray:
    Ns = q_offsets.shape[0] - 1
    bias = np.zeros(q_3di_flat.shape[0], dtype=np.float32)
    step = 1 if q_stride == 1 else 3
    n_ph = 1 if step == 1 else 3
    min_l = 6 if step == 1 else 15
    for si in prange(Ns):
        qs = q_offsets[si]; qe = q_offsets[si + 1]; L = qe - qs
        if L < min_l: continue
        for ph in range(n_ph):
            n_f = L if step == 1 else ((L - ph + 2) // 3)
            if n_f < 6: continue
            for idx in range(n_f):
                pos = qs + ph + step * idx
                if q_aa_flat[pos] >= 20: continue
                s_i = int(q_3di_flat[pos])
                if s_i >= 20: continue
                lo = max(0, idx - half_win); hi = min(n_f, idx + half_win + 1)
                acc = 0.0; cnt = 0
                for k in range(lo, hi):
                    if k == idx: continue
                    pk = qs + ph + step * k
                    s_k = int(q_3di_flat[pk])
                    if q_aa_flat[pk] < 20 and s_k < 20:
                        acc += float(m3di[s_i, s_k]); cnt += 1
                if cnt >= 4:
                    excess = acc / float(cnt) - mu_glob
                    if excess > 1e-12:
                        bias[pos] = np.float32((float(cnt) / (float(cnt) + alpha0)) * excess)
    return bias


@njit(parallel=True, cache=True)
def _comp_bias_prof_nb(
    q_offsets: np.ndarray, q_aa_flat: np.ndarray, q_3di_flat: np.ndarray,
    q_prof_flat: np.ndarray, pi0_f64: np.ndarray, mu_glob: float,
    inv_prof_scale: float, alpha0: float, half_win: int, q_stride: int,
) -> np.ndarray:
    Ns = q_offsets.shape[0] - 1
    bias = np.zeros(q_3di_flat.shape[0], dtype=np.float32)
    step = 1 if q_stride == 1 else 3
    n_ph = 1 if step == 1 else 3
    min_l = 6 if step == 1 else 15
    for si in prange(Ns):
        qs = q_offsets[si]; qe = q_offsets[si + 1]; L = qe - qs
        if L < min_l: continue
        for ph in range(n_ph):
            n_f = L if step == 1 else ((L - ph + 2) // 3)
            if n_f < 6: continue
            for idx in range(n_f):
                pos = qs + ph + step * idx
                if q_aa_flat[pos] >= 20: continue
                s_i = int(q_3di_flat[pos])
                if s_i >= 20: continue
                lo = max(0, idx - half_win); hi = min(n_f, idx + half_win + 1)
                acc = 0.0; cnt = 0
                for k in range(lo, hi):
                    if k == idx: continue
                    pk = qs + ph + step * k
                    s_k = int(q_3di_flat[pk])
                    if q_aa_flat[pk] < 20 and s_k < 20:
                        acc += float(q_prof_flat[pos, s_k]) * inv_prof_scale
                        cnt += 1
                if cnt >= 4:
                    row_bg = 0.0
                    for b in range(20):
                        row_bg += pi0_f64[b] * (float(q_prof_flat[pos, b]) * inv_prof_scale)
                    mu0 = row_bg if row_bg > mu_glob else mu_glob
                    excess = acc / float(cnt) - mu0
                    if excess > 1e-12:
                        bias[pos] = np.float32((float(cnt) / (float(cnt) + alpha0)) * excess)
    return bias


@njit(parallel=True, cache=True)
def _comp_target_bias_u8_nb(
    t_offsets: np.ndarray, t_aa_flat: np.ndarray, t_3di_flat: np.ndarray,
    m3di: np.ndarray, mu_glob: float, alpha0: float, half_win: int,
) -> np.ndarray:
    Nt = t_offsets.shape[0] - 1
    out = np.zeros(t_3di_flat.shape[0], dtype=np.uint8)
    for ti in prange(Nt):
        ts = t_offsets[ti]; te = t_offsets[ti + 1]; L = te - ts
        if L < 6: continue
        for idx in range(L):
            pos = ts + idx
            if t_aa_flat[pos] >= 20: continue
            s_i = int(t_3di_flat[pos]) & 0x1F
            if s_i >= 20: continue
            lo = max(0, idx - half_win); hi = min(L, idx + half_win + 1)
            acc = 0.0; cnt = 0
            for k in range(lo, hi):
                if k == idx: continue
                pk = ts + k
                s_k = int(t_3di_flat[pk]) & 0x1F
                if t_aa_flat[pk] < 20 and s_k < 20:
                    acc += float(m3di[s_i, s_k]); cnt += 1
            if cnt >= 4:
                excess = acc / float(cnt) - mu_glob
                if excess > 1e-12:
                    shrink = float(cnt) / (float(cnt) + alpha0)
                    q = int(np.rint(shrink * excess * 50.0))
                    out[pos] = 255 if q > 255 else q
    return out


def compute_3di_comp_bias_cpu(
    q_offsets: np.ndarray,
    q_aa_flat: np.ndarray,
    q_3di_flat: np.ndarray,
    m3di: np.ndarray,
    q_stride: int = 3,
    q_3di_prof_flat: np.ndarray | None = None,
) -> np.ndarray:
    """Matrix-intrinsic Karlin-Altschul equilibrium local 3Di compositional bias."""
    pi0_f64, mu_glob, half_w = derive_3di_ka_equilibrium(m3di)
    alpha0 = float(_COMP_BIAS_PRIOR_MASS)
    if (
        q_3di_prof_flat is not None
        and q_3di_prof_flat.ndim == 2
        and q_3di_prof_flat.shape == (len(q_3di_flat), 20)
    ):
        return _comp_bias_prof_nb(
            q_offsets, q_aa_flat, q_3di_flat,
            np.ascontiguousarray(q_3di_prof_flat, dtype=np.int8),
            pi0_f64, mu_glob, 1.0 / float(PROF_3DI_SCALE), alpha0, half_w, q_stride,
        )
    return _comp_bias_hard_nb(q_offsets, q_aa_flat, q_3di_flat, m3di, mu_glob, alpha0, half_w, q_stride)


def compute_target_3di_bias_u8(
    t_offsets: np.ndarray,
    t_aa_flat: np.ndarray,
    t_3di_flat: np.ndarray,
    m3di: np.ndarray,
) -> np.ndarray:
    """Target-side matrix-intrinsic Karlin-Altschul equilibrium local 3Di compositional bias (uint8, 0.02 nats/unit)."""
    _, mu_glob, half_w = derive_3di_ka_equilibrium(m3di)
    return _comp_target_bias_u8_nb(t_offsets, t_aa_flat, t_3di_flat, m3di, mu_glob, float(_COMP_BIAS_PRIOR_MASS), half_w)


_ONES_8 = np.ones(8, dtype=np.float32)
_EMPTY_PROF = np.empty((0, 20), dtype=np.int8)


@njit(fastmath=False, cache=True)
def fsw3_score_pair_numba(
    q_aa, q_3di, q_alpha, q_bias, t_aa, t_3di, t_rvq, t_bias_u8, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, reverse_target, q_stride=3, q_3di_prof=_EMPTY_PROF, rvq_lut=_ONES_8,
) -> float:
    Lq = q_aa.shape[0]; Lt = t_aa.shape[0]
    qs_step = 1 if q_stride == 1 else 3
    if Lq < qs_step or Lt < 1: return 0.0
    has_tb = t_bias_u8.shape[0] == Lt
    H = np.zeros((8, Lt + 1), dtype=np.float32)
    I_buf = np.full((8, Lt + 1), -1e9, dtype=np.float32)
    best = 0.0

    taa = np.empty(Lt, dtype=np.uint8); t3d = np.empty(Lt, dtype=np.uint8); tbi = np.zeros(Lt, dtype=np.float32)
    r0 = np.empty(Lt, dtype=np.uint8); r1 = np.empty(Lt, dtype=np.uint8)
    r2 = np.empty(Lt, dtype=np.uint8); r3 = np.empty(Lt, dtype=np.uint8)
    for j in range(Lt):
        tj = (Lt - 1 - j) if reverse_target else j
        taa[j] = t_aa[tj]; t3d[j] = t_3di[tj]
        if has_tb: tbi[j] = float(t_bias_u8[tj]) * 0.02
        rc = int(t_rvq[tj])
        r0[j] = rc & 15; r1[j] = (rc >> 4) & 15; r2[j] = (rc >> 8) & 15; r3[j] = (rc >> 12) & 15

    for i in range(Lq):
        cur = i & 7; im2 = (i - 2) & 7; im3 = (i - qs_step) & 7; im4 = (i - 4) & 7
        has_m2 = (qs_step == 3 and i >= 2); has_m3 = (i >= qs_step); has_m4 = (qs_step == 3 and i >= 4)
        aa = int(q_aa[i]); q3 = int(q_3di[i]) & 0x1F
        al = q_alpha[i]; one_m_al = 1.0 - al; qbi = q_bias[i]
        has_prof = q_3di_prof.shape[0] == Lq
        E = -1e9; H[cur, 0] = 0.0; I_buf[cur, 0] = -1e9
        for j in range(1, Lt + 1):
            jm1 = j - 1
            ta = int(taa[jm1])
            if aa == 20 or ta == 20:
                s_ij = stop_pen
            elif aa >= 20 or ta >= 20:
                s_ij = -0.25
            else:
                rg = float(rvq_lut[(int(t3d[jm1]) >> 5) & 7])
                s_evo = b62[ta, aa] + rg * (
                    rvq_cb[0, r0[jm1], aa] + rvq_cb[1, r1[jm1], aa]
                    + rvq_cb[2, r2[jm1], aa] + rvq_cb[3, r3[jm1], aa]
                )
                if al > 0.0:
                    t3_raw = int(t3d[jm1]); t3_s = t3_raw & 0x1F
                    al_eff = min(1.0, al * float(_TCONF_SQRT_LUT[(t3_raw >> 5) & 7]))
                    s3_v = ((float(q_3di_prof[i, t3_s]) * 0.0625) if has_prof else (float(m3di[q3, t3_s]) if q3 < 20 else 0.0)) if t3_s < 20 else 0.0
                    bi = (0.5 * (qbi + tbi[jm1])) if has_tb else qbi
                    s_ij = (1.0 - al_eff) * s_evo + al_eff * (s3_v - bi)
                else:
                    s_ij = s_evo

            prev_m = 0.0
            if has_m3 and H[im3, jm1] > prev_m: prev_m = H[im3, jm1]
            if has_m2 and H[im2, jm1] - fs > prev_m: prev_m = H[im2, jm1] - fs
            if has_m4 and H[im4, jm1] - fs > prev_m: prev_m = H[im4, jm1] - fs
            m_val = prev_m + s_ij
            e_open = H[cur, jm1] - go; e_ext = E - ge
            E = e_open if e_open > e_ext else e_ext
            if has_m3:
                i_open = H[im3, j] - go; i_ext = I_buf[im3, j] - ge
                i_val = i_open if i_open > i_ext else i_ext
            else: i_val = -1e9
            I_buf[cur, j] = i_val
            h_val = 0.0
            if m_val > h_val: h_val = m_val
            if E > h_val: h_val = E
            if i_val > h_val: h_val = i_val
            H[cur, j] = h_val
            if h_val > best: best = h_val
    return best


@njit(parallel=True, fastmath=False, cache=True)
def fsw3_score_batch_numba(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, reverse_target, q_stride=3, q_3di_prof_flat=_EMPTY_PROF, rvq_lut=_ONES_8,
) -> np.ndarray:
    P = pair_q_idx.shape[0]
    scores = np.empty(P, dtype=np.float32)
    has_tb = t_bias_flat.shape[0] == t_aa_flat.shape[0]
    has_prof = q_3di_prof_flat.shape[0] == q_aa_flat.shape[0]
    empty_tb = np.empty(0, dtype=np.uint8)
    empty_pr = np.empty((0, 20), dtype=np.int8)
    for k in prange(P):
        qi = pair_q_idx[k]; ti = pair_t_idx[k]
        qs = q_offsets[qi] + pair_q_off[k]; qe = qs + pair_q_len[k]
        ts = t_offsets[ti]; te = t_offsets[ti + 1]
        tb_s = t_bias_flat[ts:te] if has_tb else empty_tb
        pr_s = q_3di_prof_flat[qs:qe] if has_prof else empty_pr
        scores[k] = fsw3_score_pair_numba(
            q_aa_flat[qs:qe], q_3di_flat[qs:qe], q_alpha_flat[qs:qe], q_bias_flat[qs:qe],
            t_aa_flat[ts:te], t_3di_flat[ts:te], t_rvq_flat[ts:te], tb_s,
            rvq_cb, b62, m3di, go, ge, fs, stop_pen, reverse_target, q_stride, pr_s, rvq_lut,
        )
    return scores


@njit(fastmath=False, cache=True)
def _fsw3_tb_forward_range_numba(
    i_begin, i_end, Lt, qs_step,
    q_aa, q_3di, q_alpha, q_bias, t_aa, t_3di, r0, r1, r2, r3, t_bias_u8, has_tb,
    rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_3di_prof, has_prof, rvq_lut, _tconf_lut,
    H_ring, I_ring, write_bt, bt_strip, ckpt_stride, ckpt_H, ckpt_I, track_best, best_in, bi_in, bj_in,
):
    best = best_in; bi = bi_in; bj = bj_in
    for i in range(i_begin, i_end):
        if ckpt_stride > 0 and ((i - i_begin) % ckpt_stride) == 0:
            slot = (i - i_begin) // ckpt_stride
            ckpt_H[slot, :, :] = H_ring
            ckpt_I[slot, :, :] = I_ring
        cur = i & 7; im2 = (i - 2) & 7; im3 = (i - qs_step) & 7; im4 = (i - 4) & 7
        H_ring[cur, 0] = 0.0; I_ring[cur, 0] = -1e9
        if write_bt:
            bt_strip[i - i_begin, 0] = 0
        E_prev = np.float32(-1e9)
        H_prev = np.float32(0.0)
        aa = int(q_aa[i]); q3 = int(q_3di[i]) & 0x1F
        al = q_alpha[i]; qbi = q_bias[i]
        for j in range(1, Lt + 1):
            jm1 = j - 1
            ta = int(t_aa[jm1])
            if aa == 20 or ta == 20:
                s_ij = np.float32(stop_pen)
            elif aa >= 20 or ta >= 20:
                s_ij = np.float32(-0.25)
            else:
                rg = np.float32(rvq_lut[(int(t_3di[jm1]) >> 5) & 7])
                s_evo = np.float32(b62[ta, aa]) + rg * (
                    np.float32(rvq_cb[0, r0[jm1], aa]) + np.float32(rvq_cb[1, r1[jm1], aa])
                    + np.float32(rvq_cb[2, r2[jm1], aa]) + np.float32(rvq_cb[3, r3[jm1], aa])
                )
                if al > 0.0:
                    t3_raw = int(t_3di[jm1]); t3_s = t3_raw & 0x1F
                    al_eff = min(np.float32(1.0), np.float32(al) * np.float32(_tconf_lut[(t3_raw >> 5) & 7]))
                    s3_v = (np.float32(float(q_3di_prof[i, t3_s]) * 0.0625) if has_prof else (np.float32(m3di[q3, t3_s]) if q3 < 20 else np.float32(0.0))) if t3_s < 20 else np.float32(0.0)
                    bi_v = np.float32(0.5) * (np.float32(qbi) + np.float32(t_bias_u8[jm1]) * np.float32(0.02)) if has_tb else np.float32(qbi)
                    s_ij = (np.float32(1.0) - al_eff) * s_evo + al_eff * (s3_v - bi_v)
                else:
                    s_ij = s_evo
            prev_m = np.float32(0.0); m_src = 1
            if i >= qs_step and H_ring[im3, jm1] > prev_m:
                prev_m = H_ring[im3, jm1]; m_src = 1
            if qs_step == 3 and i >= 2:
                v2 = H_ring[im2, jm1] - np.float32(fs)
                if v2 > prev_m:
                    prev_m = v2; m_src = 2
            if qs_step == 3 and i >= 4:
                v4 = H_ring[im4, jm1] - np.float32(fs)
                if v4 > prev_m:
                    prev_m = v4; m_src = 3
            m_val = prev_m + s_ij
            e_open = H_prev - np.float32(go); e_ext = E_prev - np.float32(ge)
            if e_ext > e_open:
                e_val = e_ext; e_ext_bit = 0x08
            else:
                e_val = e_open; e_ext_bit = 0x00
            E_prev = e_val
            i_ext_bit = 0x00
            if i >= qs_step:
                i_open = H_ring[im3, j] - np.float32(go); i_ext = I_ring[im3, j] - np.float32(ge)
                if i_ext > i_open:
                    i_val = i_ext; i_ext_bit = 0x10
                else:
                    i_val = i_open
            else:
                i_val = np.float32(-1e9)
            I_ring[cur, j] = i_val
            h_val = np.float32(0.0); code = 0
            if m_val > h_val:
                h_val = m_val; code = m_src
            if e_val > h_val:
                h_val = e_val; code = 4
            if i_val > h_val:
                h_val = i_val; code = 5
            H_ring[cur, j] = h_val; H_prev = h_val
            if write_bt:
                bt_strip[i - i_begin, j] = np.uint8(code | e_ext_bit | i_ext_bit)
            if track_best and h_val > best:
                best = h_val; bi = i; bj = j
    return best, bi, bj


@njit(fastmath=False, cache=True)
def fsw3_traceback_pair_numba(
    q_aa, q_3di, q_alpha, q_bias, t_aa, t_3di, t_rvq, t_bias_u8, rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_stride=3, q_3di_prof=_EMPTY_PROF, rvq_lut=_ONES_8,
    hsp_counts=np.empty(0, dtype=np.float32),
):
    Lq = q_aa.shape[0]; Lt = t_aa.shape[0]
    qs_step = 1 if q_stride == 1 else 3
    if Lq < qs_step or Lt < 1:
        return 0.0, 0, 0, 0, 0, 0, 0, 0, 0, 0
    has_tb = t_bias_u8.shape[0] == Lt
    has_prof = q_3di_prof.shape[0] == Lq
    r0 = (t_rvq & 0xF).astype(np.uint8); r1 = ((t_rvq >> 4) & 0xF).astype(np.uint8)
    r2 = ((t_rvq >> 8) & 0xF).astype(np.uint8); r3 = ((t_rvq >> 12) & 0xF).astype(np.uint8)

    TB_STRIP = 128
    TB_SUPER = 4096
    H_ring = np.zeros((8, Lt + 1), dtype=np.float32)
    I_ring = np.full((8, Lt + 1), -1e9, dtype=np.float32)
    single = Lq <= (TB_SUPER // TB_STRIP) * 64  # plain byte table while it is no larger than the inner checkpoints
    strip_rows = Lq if single else TB_STRIP
    bt_strip = np.zeros((strip_rows, Lt + 1), dtype=np.uint8)

    if single:
        dummy_ck = np.empty((1, 8, Lt + 1), dtype=np.float32)
        best, bi, bj = _fsw3_tb_forward_range_numba(
            0, Lq, Lt, qs_step, q_aa, q_3di, q_alpha, q_bias, t_aa, t_3di, r0, r1, r2, r3, t_bias_u8, has_tb,
            rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_3di_prof, has_prof, rvq_lut, _TCONF_SQRT_LUT,
            H_ring, I_ring, True, bt_strip, 0, dummy_ck, dummy_ck, True, np.float32(0.0), 0, 0,
        )
        outer_H = dummy_ck; outer_I = dummy_ck
    else:
        n_outer = (Lq + TB_SUPER - 1) // TB_SUPER
        outer_H = np.empty((n_outer, 8, Lt + 1), dtype=np.float32)
        outer_I = np.empty((n_outer, 8, Lt + 1), dtype=np.float32)
        best, bi, bj = _fsw3_tb_forward_range_numba(
            0, Lq, Lt, qs_step, q_aa, q_3di, q_alpha, q_bias, t_aa, t_3di, r0, r1, r2, r3, t_bias_u8, has_tb,
            rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_3di_prof, has_prof, rvq_lut, _TCONF_SQRT_LUT,
            H_ring, I_ring, False, bt_strip, TB_SUPER, outer_H, outer_I, True, np.float32(0.0), 0, 0,
        )
    if best <= 0.0 or bj == 0:
        return 0.0, 0, 0, 0, 0, 0, 0, 0, 0, 0

    n_in_alloc = 1 if single else min(TB_SUPER // TB_STRIP, (Lq + TB_STRIP - 1) // TB_STRIP)
    inner_H = np.empty((n_in_alloc, 8, Lt + 1), dtype=np.float32)
    inner_I = np.empty((n_in_alloc, 8, Lt + 1), dtype=np.float32)
    loaded_super = 0 if single else -1
    loaded_strip = 0 if single else -1
    strip_i0 = 0

    ci, cj = bi, bj
    q_end = bi; t_end = bj - 1; q_start = bi; t_start = bj - 1
    alen = 0; n_ident = 0; n_mismatch = 0; n_gapopen = 0; n_fs = 0; state = 0
    do_hc = hsp_counts.shape[0] >= 1
    max_hsp = (min(Lq, Lt) + 1) if do_hc else 1
    h_qa = np.empty(max_hsp, dtype=np.uint8)
    h_ta = np.empty(max_hsp, dtype=np.uint8)
    h_dv = np.empty(max_hsp, dtype=np.float32)
    n_hsp = 0
    while ci >= 0 and cj >= 1:
        if not single:
            sup = ci // TB_SUPER
            stp = (ci - sup * TB_SUPER) // TB_STRIP
            if sup != loaded_super:
                sup_i0 = sup * TB_SUPER
                sup_i1 = min(bi + 1, sup_i0 + TB_SUPER)
                H_ring[:, :] = outer_H[sup, :, :]
                I_ring[:, :] = outer_I[sup, :, :]
                _fsw3_tb_forward_range_numba(
                    sup_i0, sup_i1, cj, qs_step, q_aa, q_3di, q_alpha, q_bias, t_aa, t_3di, r0, r1, r2, r3, t_bias_u8, has_tb,
                    rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_3di_prof, has_prof, rvq_lut, _TCONF_SQRT_LUT,
                    H_ring, I_ring, False, bt_strip, TB_STRIP, inner_H, inner_I, False, np.float32(0.0), 0, 0,
                )
                loaded_super = sup
                loaded_strip = -1
            if stp != loaded_strip:
                strip_i0 = sup * TB_SUPER + stp * TB_STRIP
                strip_i1 = min(bi + 1, strip_i0 + TB_STRIP)
                H_ring[:, :] = inner_H[stp, :, :]
                I_ring[:, :] = inner_I[stp, :, :]
                _fsw3_tb_forward_range_numba(
                    strip_i0, strip_i1, cj, qs_step, q_aa, q_3di, q_alpha, q_bias, t_aa, t_3di, r0, r1, r2, r3, t_bias_u8, has_tb,
                    rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_3di_prof, has_prof, rvq_lut, _TCONF_SQRT_LUT,
                    H_ring, I_ring, True, bt_strip, 0, inner_H, inner_I, False, np.float32(0.0), 0, 0,
                )
                loaded_strip = stp
        packed = int(bt_strip[ci - strip_i0, cj])
        if state == 0:
            code = packed & 0x07
            if code == 0:
                break
            if code <= 3:
                q_start = ci; t_start = cj - 1; alen += 1
                qa_c = int(q_aa[ci]); ta_c = int(t_aa[cj - 1])
                if qa_c == ta_c and qa_c < 20:
                    n_ident += 1
                else:
                    n_mismatch += 1
                if do_hc and n_hsp < max_hsp:
                    if qa_c == 20 or ta_c == 20:
                        sub_c = np.float32(stop_pen)
                    elif qa_c < 20 and ta_c < 20:
                        rg = rvq_lut[(int(t_3di[cj - 1]) >> 5) & 7]
                        rsum = (
                            np.float32(rvq_cb[0, r0[cj - 1], qa_c]) + np.float32(rvq_cb[1, r1[cj - 1], qa_c])
                            + np.float32(rvq_cb[2, r2[cj - 1], qa_c]) + np.float32(rvq_cb[3, r3[cj - 1], qa_c])
                        )
                        sub_c = np.float32(b62[ta_c, qa_c]) + np.float32(rg) * rsum
                    else:
                        sub_c = np.float32(0.0)
                    if code == 2 or code == 3:
                        sub_c = np.float32(sub_c - np.float32(fs))
                    h_qa[n_hsp] = qa_c; h_ta[n_hsp] = ta_c; h_dv[n_hsp] = sub_c
                    n_hsp += 1
                if code == 2 or code == 3:
                    n_fs += 1; n_gapopen += 1
                step_i = qs_step if code == 1 else (2 if code == 2 else 4)
                if ci < step_i or cj == 1:
                    break
                ci -= step_i; cj -= 1
            elif code == 4:
                n_gapopen += 1; state = 4
            else:
                n_gapopen += 1; state = 5
        elif state == 4:
            q_start = ci; t_start = cj - 1; alen += 1
            keep_e = (packed & 0x08) != 0
            if do_hc and n_hsp > 0:
                h_dv[n_hsp - 1] = np.float32(h_dv[n_hsp - 1] - np.float32(ge if keep_e else go))
            if cj <= 1:
                break
            cj -= 1; state = 4 if keep_e else 0
        else:
            q_start = ci; t_start = cj - 1; alen += 1
            keep_i = (packed & 0x10) != 0
            if do_hc and n_hsp > 0:
                h_dv[n_hsp - 1] = np.float32(h_dv[n_hsp - 1] - np.float32(ge if keep_i else go))
            if ci < qs_step:
                break
            ci -= qs_step; state = 5 if keep_i else 0
    if do_hc:
        hsp_counts[0] = np.float32(1.0)
    if do_hc and n_hsp > 1:
        ALPHA = 17.969161926927114
        GAMMA = 0.94586928298854656
        LAM_REF = 0.91548740845250054
        fwd = np.empty(n_hsp, dtype=np.float64)
        nf = np.empty(n_hsp, dtype=np.float64)
        wv = np.zeros(n_hsp, dtype=np.float64)
        sf = 0.0; snf = 0.0
        for i_s in range(n_hsp):
            d_s = float(h_dv[n_hsp - 1 - i_s])
            sf = GAMMA * sf + d_s; snf = GAMMA * snf + 1.0
            fwd[i_s] = sf; nf[i_s] = snf
        cq = np.zeros(20, dtype=np.float64); ct = np.zeros(20, dtype=np.float64)
        sw = 0.0; sw2 = 0.0
        sb = 0.0; snb = 0.0
        for i_s in range(n_hsp - 1, -1, -1):
            idx_s = n_hsp - 1 - i_s
            d_s = float(h_dv[idx_s])
            sb = GAMMA * sb + d_s; snb = GAMMA * snb + 1.0
            sl = (fwd[i_s] + sb - d_s) / max(1.0, nf[i_s] + snb - 1.0)
            w_s = (sl * sl) if sl > 0.0 else 0.0
            qa_s = int(h_qa[idx_s]); ta_s = int(h_ta[idx_s])
            if w_s > 0.0 and qa_s < 20 and ta_s < 20:
                wv[i_s] = w_s; cq[qa_s] += w_s; ct[ta_s] += w_s
                sw += w_s; sw2 += w_s * w_s
        den_off = sw * sw - sw2
        if sw > 0.0 and sw2 > 0.0 and den_off > 1e-12:
            aa_bg = np.array([
                0.082557790212029011, 0.013809667007465849, 0.05463824808962154,  0.067247070559990796,
                0.038627039749064597, 0.070749521453165043, 0.02271590201942968,  0.059141397641435445,
                0.058040626509228609, 0.096567601235306638, 0.024116881259112287, 0.040628440791634211,
                0.047433205081428974, 0.039327528437583324, 0.055338736778140267, 0.066546581871472069,
                0.053637545705691576, 0.068648055387608861, 0.011007705734132898, 0.029220454476458359,
            ], dtype=np.float64)
            n_eff = (sw * sw) / sw2
            inv_sw = 1.0 / sw
            denom2 = (n_eff + ALPHA) * (n_eff + ALPHA)
            c_off = (n_eff * n_eff) / denom2
            c_cr = (n_eff * ALPHA) / denom2
            c_bg = (ALPHA * ALPHA) / denom2
            eg = np.empty((20, 20), dtype=np.float64)
            m_grid = np.empty(44, dtype=np.float64)
            for g_i in (0, 43):
                lam = 0.05 + g_i * (1.75 / 43.0)
                for a_s in range(20):
                    for b_s in range(20):
                        eg[a_s, b_s] = math.exp(lam * float(b62[a_s, b_s]))
                m_all = 0.0; m_qbg = 0.0; m_bgt = 0.0; m_bg = 0.0; m_diag = 0.0
                for a_s in range(20):
                    s_t = 0.0; s_b = 0.0
                    for b_s in range(20):
                        s_t += ct[b_s] * eg[a_s, b_s]; s_b += aa_bg[b_s] * eg[a_s, b_s]
                    m_all += cq[a_s] * s_t
                    m_qbg += (cq[a_s] * inv_sw) * s_b
                    m_bgt += aa_bg[a_s] * (s_t * inv_sw)
                    m_bg += aa_bg[a_s] * s_b
                for i_s in range(n_hsp):
                    if wv[i_s] > 0.0:
                        idx_s = n_hsp - 1 - i_s
                        m_diag += (wv[i_s] * wv[i_s]) * eg[int(h_qa[idx_s]), int(h_ta[idx_s])]
                m_off = max(0.0, (m_all - m_diag) / den_off)
                m_grid[g_i] = c_off * m_off + c_cr * (m_qbg + m_bgt) + c_bg * m_bg
            lam_star = 1.80
            if m_grid[0] >= 1.0:
                lam_star = 0.05
            elif m_grid[43] >= 1.0:
                lo_g = 0; hi_g = 43
                while hi_g - lo_g > 1:
                    mid_g = (lo_g + hi_g) >> 1
                    lam = 0.05 + mid_g * (1.75 / 43.0)
                    for a_s in range(20):
                        for b_s in range(20):
                            eg[a_s, b_s] = math.exp(lam * float(b62[a_s, b_s]))
                    m_all = 0.0; m_qbg = 0.0; m_bgt = 0.0; m_bg = 0.0; m_diag = 0.0
                    for a_s in range(20):
                        s_t = 0.0; s_b = 0.0
                        for b_s in range(20):
                            s_t += ct[b_s] * eg[a_s, b_s]; s_b += aa_bg[b_s] * eg[a_s, b_s]
                        m_all += cq[a_s] * s_t
                        m_qbg += (cq[a_s] * inv_sw) * s_b
                        m_bgt += aa_bg[a_s] * (s_t * inv_sw)
                        m_bg += aa_bg[a_s] * s_b
                    for i_s in range(n_hsp):
                        if wv[i_s] > 0.0:
                            idx_s = n_hsp - 1 - i_s
                            m_diag += (wv[i_s] * wv[i_s]) * eg[int(h_qa[idx_s]), int(h_ta[idx_s])]
                    m_off = max(0.0, (m_all - m_diag) / den_off)
                    m_val = c_off * m_off + c_cr * (m_qbg + m_bgt) + c_bg * m_bg
                    m_grid[mid_g] = m_val
                    if m_val >= 1.0:
                        hi_g = mid_g
                    else:
                        lo_g = mid_g
                dm = m_grid[hi_g] - m_grid[lo_g]
                l_lo = 0.05 + lo_g * (1.75 / 43.0)
                l_hi = 0.05 + hi_g * (1.75 / 43.0)
                lam_star = l_lo + (1.0 - m_grid[lo_g]) / dm * (l_hi - l_lo) if dm > 1e-12 else l_lo
            hsp_counts[0] = np.float32(min(1.0, max(0.05, lam_star / LAM_REF)))
    return float(best), q_start, q_end, t_start, t_end, alen, n_ident, n_mismatch, n_gapopen, n_fs


@njit(parallel=True, fastmath=False, cache=True)
def fsw3_traceback_batch_numba(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_stride=3, q_3di_prof_flat=_EMPTY_PROF, rvq_lut=_ONES_8,
):
    P = pair_q_idx.shape[0]
    out = np.zeros((P, 9), dtype=np.int32)
    has_tb = t_bias_flat.shape[0] == t_aa_flat.shape[0]
    has_prof = q_3di_prof_flat.shape[0] == q_aa_flat.shape[0]
    empty_tb = np.empty(0, dtype=np.uint8)
    empty_pr = np.empty((0, 20), dtype=np.int8)
    for k in prange(P):
        qi = pair_q_idx[k]; ti = pair_t_idx[k]
        qs = q_offsets[qi] + pair_q_off[k]; qe = qs + pair_q_len[k]
        ts = t_offsets[ti]; te = t_offsets[ti + 1]
        tb_s = t_bias_flat[ts:te] if has_tb else empty_tb
        pr_s = q_3di_prof_flat[qs:qe] if has_prof else empty_pr
        _, a_qs, a_qe, a_ts, a_te, alen, n_id, n_mm, n_go, n_fs = fsw3_traceback_pair_numba(
            q_aa_flat[qs:qe], q_3di_flat[qs:qe], q_alpha_flat[qs:qe], q_bias_flat[qs:qe],
            t_aa_flat[ts:te], t_3di_flat[ts:te], t_rvq_flat[ts:te], tb_s,
            rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_stride, pr_s, rvq_lut,
        )
        out[k, 0] = a_qs; out[k, 1] = a_qe; out[k, 2] = a_ts; out[k, 3] = a_te
        out[k, 4] = alen; out[k, 5] = n_id; out[k, 6] = n_mm; out[k, 7] = n_go; out[k, 8] = n_fs
    return out


from ._native_loader import NATIVE_ABI_VERSION as _NATIVE_ABI_VERSION, check_native_abi as _check_abi, load_native_cpu_lib as _load_cpu_lib, load_native_cuda_lib as _load_cuda_lib

_DUAL_LIB = None
_HAS_CPP_TB = False
_HAS_CPP_FP32 = False
_CPU_DP_IS_INT16 = False
_cand = _load_cpu_lib()
if _cand is not None:
    try:
        _DUAL_LIB = _cand
        _DUAL_LIB.fsw3_dual_int16_avx512.argtypes = [
            ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ]
        _DUAL_LIB.fsw3_dual_fp32_scalar_cpp.argtypes = [
            ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
        ]
        _DUAL_LIB.fsw3_v2_traceback_batch_cpp.argtypes = [
            ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p,
        ]
        if hasattr(_DUAL_LIB, "fsw3_v2_traceback_batch_hsp_cpp"):
            _DUAL_LIB.fsw3_v2_traceback_batch_hsp_cpp.argtypes = _DUAL_LIB.fsw3_v2_traceback_batch_cpp.argtypes + [ctypes.c_void_p]
            _DUAL_LIB.fsw3_v2_traceback_batch_hsp_cpp.restype = None
        if hasattr(_DUAL_LIB, "fsw3_v2_traceback_batch_hsp_sym_cpp"):
            _DUAL_LIB.fsw3_v2_traceback_batch_hsp_sym_cpp.argtypes = _DUAL_LIB.fsw3_v2_traceback_batch_cpp.argtypes + [
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ]
            _DUAL_LIB.fsw3_v2_traceback_batch_hsp_sym_cpp.restype = None
        _HAS_CPP_TB = True
        _HAS_CPP_FP32 = True
        if hasattr(_DUAL_LIB, "fsw3_trace_box_columns_batch_cpp"):
            _DUAL_LIB.fsw3_trace_box_columns_batch_cpp.argtypes = [
                ctypes.c_int32,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
                ctypes.c_int32, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ]
            _DUAL_LIB.fsw3_trace_box_columns_batch_cpp.restype = None
        if hasattr(_DUAL_LIB, "compute_tok_self_bias_i8_w_cpp"):
            _DUAL_LIB.compute_tok_self_bias_i8_w_cpp.argtypes = [
                ctypes.c_int64, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_float, ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p,
            ]
            _DUAL_LIB.compute_tok_self_bias_i8_w_cpp.restype = None
        if hasattr(_DUAL_LIB, "parallax_mol_damp_and_sym_pp_cpp"):
            _DUAL_LIB.parallax_mol_damp_and_sym_pp_cpp.argtypes = (
                [ctypes.c_int32] + [ctypes.c_void_p] * 12 + [ctypes.c_float, ctypes.c_float] + [ctypes.c_int32] * 4
            )
            _DUAL_LIB.parallax_mol_damp_and_sym_pp_cpp.restype = None
        if hasattr(_DUAL_LIB, "fsw3_tok_v2_dual_score_batch_cpp"):
            _DUAL_LIB.fsw3_tok_v2_dual_score_batch_cpp.argtypes = (
                [ctypes.c_int32] + [ctypes.c_void_p] * 26 + [ctypes.c_float] * 10 + [ctypes.c_int32] * 3 + [ctypes.c_void_p] * 4
            )
            _DUAL_LIB.fsw3_tok_v2_dual_score_batch_cpp.restype = None
        if hasattr(_DUAL_LIB, "fsw3_tok_v2_traceback_batch_cpp"):
            _DUAL_LIB.fsw3_tok_v2_traceback_batch_cpp.argtypes = (
                [ctypes.c_int32] + [ctypes.c_void_p] * 28 + [ctypes.c_float] * 7 + [ctypes.c_int32] + [ctypes.c_void_p] * 3
            )
            _DUAL_LIB.fsw3_tok_v2_traceback_batch_cpp.restype = None
        if hasattr(_DUAL_LIB, "fsw3_tok_v2_trace_box_columns_batch_cpp"):
            _DUAL_LIB.fsw3_tok_v2_trace_box_columns_batch_cpp.argtypes = (
                [ctypes.c_int32] + [ctypes.c_void_p] * 30 + [ctypes.c_float] * 7 + [ctypes.c_int32] + [ctypes.c_void_p] * 6
            )
            _DUAL_LIB.fsw3_tok_v2_trace_box_columns_batch_cpp.restype = None
        if hasattr(_DUAL_LIB, "fsw3_trace_alignment_batch_cpp"):
            _DUAL_LIB.fsw3_trace_alignment_batch_cpp.argtypes = (
                [ctypes.c_int32] + [ctypes.c_void_p] * 28 + [ctypes.c_float] * 7 + [ctypes.c_int32] + [ctypes.c_void_p] * 15
            )
            _DUAL_LIB.fsw3_trace_alignment_batch_cpp.restype = None
        if hasattr(_DUAL_LIB, "parallax_cpu_set_rvq_conf_lut"):
            _DUAL_LIB.parallax_cpu_set_rvq_conf_lut.argtypes = [ctypes.c_void_p]
            _DUAL_LIB.parallax_cpu_set_rvq_conf_lut.restype = None
        _is_i16_fn = getattr(_DUAL_LIB, 'parallax_cpu_dp_is_int16', None)
        if _is_i16_fn is not None:
            _is_i16_fn.restype = ctypes.c_int32
            _CPU_DP_IS_INT16 = bool(_is_i16_fn())
        else:
            _CPU_DP_IS_INT16 = True
    except (OSError, AttributeError):
        _DUAL_LIB = None; _HAS_CPP_TB = False; _HAS_CPP_FP32 = False; _CPU_DP_IS_INT16 = False

_CUDA_LIB = None
_CUDA_TABLES_KEY = {}
_CUDA_SO = Path(__file__).with_name("libparallax_cuda.so")
_cand_cu = _load_cuda_lib()
if _cand_cu is not None:
    try:
        _CUDA_LIB = _cand_cu
        _CUDA_LIB.parallax_cuda_target_bias.argtypes = (
            [ctypes.c_int] + [ctypes.c_void_p] * 4 + [ctypes.c_double] * 2
            + [ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p])
        _CUDA_LIB.parallax_cuda_target_bias.restype = ctypes.c_int
        _CUDA_LIB.parallax_cuda_readonly_to_device.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p]
        _CUDA_LIB.parallax_cuda_readonly_to_device.restype = ctypes.c_int
        _CUDA_LIB.parallax_cuda_upload_tables.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        _CUDA_LIB.parallax_cuda_upload_tables.restype = ctypes.c_int
        if hasattr(_CUDA_LIB, "parallax_cuda_precompute_tok_v2_wave"):
            _CUDA_LIB.parallax_cuda_precompute_tok_v2_wave.argtypes = (
                [ctypes.c_int64, ctypes.c_int32] + [ctypes.c_void_p] * 5
            )
            _CUDA_LIB.parallax_cuda_precompute_tok_v2_wave.restype = ctypes.c_int
            packet = getattr(_CUDA_LIB, 'parallax_cuda_profile_packets', None)
            if packet:
                packet.argtypes = [ctypes.c_int64, ctypes.c_int] + [ctypes.c_void_p]*5 + [ctypes.c_int]
                packet.restype = ctypes.c_int
        groups = getattr(_CUDA_LIB, 'parallax_cuda_query_groups', None)
        if groups is not None:
            groups.argtypes = [ctypes.c_int64]*3 + [ctypes.c_void_p]*8
            groups.restype = ctypes.c_int
            grow = _CUDA_LIB.parallax_cuda_expand_profile_rows
            grow.argtypes = [ctypes.c_int] + [ctypes.c_void_p]*3
            grow.restype = ctypes.c_int
        if hasattr(_CUDA_LIB, "parallax_cuda_set_rvq_conf_lut"):
            _CUDA_LIB.parallax_cuda_set_rvq_conf_lut.argtypes = [ctypes.c_void_p]
            _CUDA_LIB.parallax_cuda_set_rvq_conf_lut.restype = ctypes.c_int
        if hasattr(_CUDA_LIB, "parallax_cuda_device_l2_sm"):
            _CUDA_LIB.parallax_cuda_device_l2_sm.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            _CUDA_LIB.parallax_cuda_device_l2_sm.restype = ctypes.c_int
        if hasattr(_CUDA_LIB, "parallax_cuda_pack_target_u32"):
            _CUDA_LIB.parallax_cuda_pack_target_u32.argtypes = [
                ctypes.c_int64, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ]
            _CUDA_LIB.parallax_cuda_pack_target_u32.restype = ctypes.c_int
        _CUDA_LIB.parallax_cuda_fsw3_dual.argtypes = [
            ctypes.c_int32,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p, ctypes.c_int32,
            ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.c_float, ctypes.c_float, ctypes.c_float,
            ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
            ctypes.c_void_p, ctypes.c_void_p,
        ]
        _CUDA_LIB.parallax_cuda_fsw3_dual.restype = ctypes.c_int
        witness = getattr(_CUDA_LIB, 'parallax_cuda_score_witness', None)
        if witness is not None:
            witness.argtypes = _CUDA_LIB.parallax_cuda_fsw3_dual.argtypes + [ctypes.c_void_p]
            witness.restype = ctypes.c_int
        packet = getattr(_CUDA_LIB, 'parallax_cuda_packet_score', None)
        if packet is not None:
            _CUDA_LIB.parallax_cuda_packet_capacity.argtypes = [ctypes.c_int]*3
            _CUDA_LIB.parallax_cuda_packet_capacity.restype = ctypes.c_int
            packet.argtypes = ([ctypes.c_int] + [ctypes.c_void_p]*14 + [ctypes.c_int]*2 +
                               [ctypes.c_void_p] + [ctypes.c_float]*7 + [ctypes.c_int]*3 +
                               [ctypes.c_void_p]*5 + [ctypes.c_int, ctypes.c_void_p])
            packet.restype = ctypes.c_int
        if hasattr(_CUDA_LIB, "parallax_cuda_fsw3_transposed"):
            _CUDA_LIB.parallax_cuda_fsw3_transposed.argtypes = list(_CUDA_LIB.parallax_cuda_fsw3_dual.argtypes)
            _CUDA_LIB.parallax_cuda_fsw3_transposed.restype = ctypes.c_int
        if hasattr(_CUDA_LIB, "parallax_cuda_fsw3_traceback"):
            _CUDA_LIB.parallax_cuda_fsw3_traceback.argtypes = [
                ctypes.c_int32,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p, ctypes.c_int32,
                ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float,
                ctypes.c_int32, ctypes.c_int32, ctypes.c_void_p, ctypes.c_void_p,
            ]
            _CUDA_LIB.parallax_cuda_fsw3_traceback.restype = ctypes.c_int
            if hasattr(_CUDA_LIB, "parallax_cuda_trace_box_columns"):
                _CUDA_LIB.parallax_cuda_trace_box_columns.argtypes = [
                    ctypes.c_int32,
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                    ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_float, ctypes.c_int32,
                    ctypes.c_void_p,
                    ctypes.c_int32, ctypes.c_void_p, ctypes.c_int32,
                    ctypes.c_void_p, ctypes.c_int64, ctypes.c_void_p,
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                    ctypes.c_void_p, ctypes.c_void_p,
                ]
                _CUDA_LIB.parallax_cuda_trace_box_columns.restype = ctypes.c_int
            if hasattr(_CUDA_LIB, "parallax_cuda_fsw3_walk"):
                _walk = _CUDA_LIB.parallax_cuda_fsw3_walk
                _walk.argtypes = _CUDA_LIB.parallax_cuda_fsw3_traceback.argtypes + [ctypes.c_void_p, ctypes.c_void_p]
                _walk.restype = ctypes.c_int
            if hasattr(_CUDA_LIB, "parallax_cuda_fsw3_traceback_intervals"):
                _intervals = _CUDA_LIB.parallax_cuda_fsw3_traceback_intervals
                _intervals.argtypes = _CUDA_LIB.parallax_cuda_fsw3_traceback.argtypes + [
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int32, ctypes.c_int64, ctypes.c_void_p, ctypes.c_void_p,
                ]
                _intervals.restype = ctypes.c_int
            if hasattr(_CUDA_LIB, "parallax_cuda_fsw3_traceback_hsp_counts"):
                _tb_hsp = _CUDA_LIB.parallax_cuda_fsw3_traceback_hsp_counts
                _tb_hsp.argtypes = _CUDA_LIB.parallax_cuda_fsw3_traceback.argtypes + [
                    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                ]
                _tb_hsp.restype = ctypes.c_int
            if hasattr(_CUDA_LIB, "parallax_cuda_fold_pairs"):
                _fp_fn = _CUDA_LIB.parallax_cuda_fold_pairs
                _fp_fn.argtypes = [ctypes.c_int64, ctypes.c_int, ctypes.c_int] + [ctypes.c_void_p] * 14 + [ctypes.c_double] * 6 + [ctypes.c_void_p] * 4
                _fp_fn.restype = ctypes.c_int
            if hasattr(_CUDA_LIB, "parallax_cuda_pack_profile"):
                _pp_fn = _CUDA_LIB.parallax_cuda_pack_profile
                _pp_fn.argtypes = [ctypes.c_int32] + [ctypes.c_void_p] * 16
                _pp_fn.restype = ctypes.c_int32
            if hasattr(_CUDA_LIB, "parallax_cuda_pack_profile_dual"):
                _ppd_fn = _CUDA_LIB.parallax_cuda_pack_profile_dual
                _ppd_fn.argtypes = [ctypes.c_int32] + [ctypes.c_void_p] * 21
                _ppd_fn.restype = ctypes.c_int32
            if hasattr(_CUDA_LIB, "parallax_cuda_evo_screen"):
                _es_fn = _CUDA_LIB.parallax_cuda_evo_screen
                _es_fn.argtypes = (
                    [ctypes.c_int64, ctypes.c_int64, ctypes.c_int64, ctypes.c_int32]
                    + [ctypes.c_void_p] * 12 + [ctypes.c_int32] + [ctypes.c_void_p] * 9
                    + [ctypes.c_double, ctypes.c_int32] + [ctypes.c_void_p] * 5
                )
                _es_fn.restype = ctypes.c_int32
    except (OSError, AttributeError):
        _CUDA_LIB = None


def _rescore_fp32_subset(
    sat_idx, pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, reverse_target, compute_jnt, q_stride,
    q_3di_prof_flat=None,
    go_j: float | None = None, ge_j: float | None = None, fs_j: float | None = None,
):
    pq_s = np.ascontiguousarray(pair_q_idx[sat_idx], dtype=np.int32)
    pt_s = np.ascontiguousarray(pair_t_idx[sat_idx], dtype=np.int32)
    po_s = np.ascontiguousarray(pair_q_off[sat_idx], dtype=np.int32)
    pl_s = np.ascontiguousarray(pair_q_len[sat_idx], dtype=np.int32)
    P_s = len(pq_s)
    g_oj = float(go if go_j is None else go_j)
    g_ej = float(ge if ge_j is None else ge_j)
    f_sj = float(fs if fs_j is None else fs_j)
    if _DUAL_LIB is not None and _HAS_CPP_FP32:
        cb_c = np.ascontiguousarray(rvq_cb, dtype=np.float32)
        b62_c = np.ascontiguousarray(b62, dtype=np.float32)
        m3d_c = np.ascontiguousarray(m3di, dtype=np.float32)
        out_e = np.empty(P_s, dtype=np.float32)
        out_j = np.empty(P_s, dtype=np.float32) if compute_jnt else np.empty(1, dtype=np.float32)
        tb_ptr = t_bias_flat.ctypes.data if (t_bias_flat is not None and len(t_bias_flat) == len(t_3di_flat)) else 0
        pr_c = np.ascontiguousarray(q_3di_prof_flat, dtype=np.int8) if q_3di_prof_flat is not None else None
        pr_ptr = pr_c.ctypes.data if pr_c is not None else 0
        _DUAL_LIB.fsw3_dual_fp32_scalar_cpp(
            int(P_s), pq_s.ctypes.data, pt_s.ctypes.data, po_s.ctypes.data, pl_s.ctypes.data,
            q_offsets.ctypes.data, q_aa_flat.ctypes.data, q_3di_flat.ctypes.data,
            q_alpha_flat.ctypes.data, q_bias_flat.ctypes.data,
            t_offsets.ctypes.data, t_aa_flat.ctypes.data, t_3di_flat.ctypes.data,
            t_rvq_flat.ctypes.data, tb_ptr,
            cb_c.ctypes.data, b62_c.ctypes.data, m3d_c.ctypes.data,
            float(go), float(ge), float(fs), float(stop_pen),
            g_oj, g_ej, f_sj,
            1 if reverse_target else 0, 1 if compute_jnt else 0, int(q_stride),
            pr_ptr, out_e.ctypes.data, out_j.ctypes.data,
        )
        return out_e, (out_j if compute_jnt else np.zeros(P_s, dtype=np.float32))
    tb_arr = t_bias_flat if (t_bias_flat is not None and len(t_bias_flat) == len(t_3di_flat)) else np.empty(0, dtype=np.uint8)
    pr_arr = q_3di_prof_flat if q_3di_prof_flat is not None else _EMPTY_PROF
    z = np.zeros_like(q_alpha_flat)
    se = fsw3_score_batch_numba(
        pq_s, pt_s, po_s, pl_s, q_offsets, q_aa_flat, q_3di_flat, z, q_bias_flat,
        t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, tb_arr, rvq_cb, b62, m3di,
        go, ge, fs, stop_pen, reverse_target, int(q_stride), _EMPTY_PROF, _ACTIVE_RVQ_CONF_LUT,
    )
    sj = (
        fsw3_score_batch_numba(
            pq_s, pt_s, po_s, pl_s, q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
            t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, tb_arr, rvq_cb, b62, m3di,
            g_oj, g_ej, f_sj, stop_pen, reverse_target, int(q_stride), pr_arr, _ACTIVE_RVQ_CONF_LUT,
        )
        if compute_jnt else np.zeros(P_s, dtype=np.float32)
    )
    return se, sj





def compute_tok_self_bias_i8_cpu(
    offsets: np.ndarray,
    aa_flat: np.ndarray,
    z_q_i8: np.ndarray | None,
    pq4_u32: np.ndarray | None,
    cb_i8: np.ndarray,
    kappa_over_denom: float,
    half_w: int,
    stride: int = 1,
) -> np.ndarray:
    """Single-sequence symmetric `0.05` nat/step (`uint8`, `0..12.75` nats) token compositional self-bias."""
    off_c = np.ascontiguousarray(offsets, dtype=np.int64)
    aa_c = np.ascontiguousarray(aa_flat, dtype=np.uint8)
    cb_c = np.ascontiguousarray(cb_i8, dtype=np.int8)
    N_seq = len(off_c) - 1
    tot = int(off_c[-1]) if N_seq > 0 else 0
    out = np.zeros(tot, dtype=np.uint8)
    if N_seq <= 0 or tot <= 0:
        return out
    z_c = np.ascontiguousarray(z_q_i8, dtype=np.int8) if z_q_i8 is not None else None
    pq_c = np.ascontiguousarray(pq4_u32.view(np.uint32), dtype=np.uint32) if pq4_u32 is not None else None
    if _DUAL_LIB is not None and hasattr(_DUAL_LIB, "compute_tok_self_bias_i8_w_cpp"):
        _DUAL_LIB.compute_tok_self_bias_i8_w_cpp(
            int(N_seq),
            off_c.ctypes.data,
            aa_c.ctypes.data,
            z_c.ctypes.data if z_c is not None else 0,
            pq_c.ctypes.data if pq_c is not None else 0,
            cb_c.ctypes.data,
            float(kappa_over_denom),
            int(half_w),
            int(stride),
            out.ctypes.data,
        )
        return out
    return out


class _CudaTokV2CtxC(ctypes.Structure):
    _fields_ = [
        ("q_p3_lut256", ctypes.c_void_p),
        ("q_z_i8", ctypes.c_void_p),
        ("d_cb_i8", ctypes.c_void_p),
        ("q_phi_u8", ctypes.c_void_p),
        ("q_tok_bias_u8", ctypes.c_void_p),
        ("t_p3_vq", ctypes.c_void_p),
        ("t_tok_pq4", ctypes.c_void_p),
        ("t_tok_bias_u8", ctypes.c_void_p),
        ("q_lut_base_qp", ctypes.c_int64),
        ("phi_t_lut8", ctypes.c_float * 8),
        ("w_tok", ctypes.c_float),
        ("kappa_over_denom", ctypes.c_float),
        ("psi_tok", ctypes.c_float),
        ("enabled", ctypes.c_int32),
        ("q_dm_i8", ctypes.c_void_p),
        ("q_dp_i8", ctypes.c_void_p),
    ]


def _evo_only_tok_ctx(q_gpu: dict):
    qdm = q_gpu.get("q_dm_i8")
    qdp = q_gpu.get("q_dp_i8")
    if qdm is not None and qdp is not None and qdm.numel() > 0 and qdp.numel() > 0:
        ctx = _CudaTokV2CtxC()
        ctx.enabled = 0
        ctx.q_dm_i8 = qdm.data_ptr()
        ctx.q_dp_i8 = qdp.data_ptr()
        return ctx, ctypes.byref(ctx)
    return None, 0


def _plan_tok_waves(r0_np: np.ndarray, r1_np: np.ndarray, max_wave_res: int):
    """Partition pair query-residue intervals [r0, r1) into L2-resident waves (<= max_wave_res residues).

    Returns `(perm, waves)` where `perm` is None if already sorted by `r0`, else an int64 permutation,
    and `waves` is a list of `(p0, p1, base_qp, wave_res)` covering `[0, len(r0_np))`.
    """
    n = len(r0_np)
    if n == 0:
        return None, []
    if n == 1 or bool(np.all(r0_np[1:] >= r0_np[:-1])):
        perm = None
        r0 = r0_np
        r1 = r1_np
    else:
        perm = np.lexsort((r1_np, r0_np)).astype(np.int64, copy=False)
        r0 = r0_np[perm]
        r1 = r1_np[perm]
    # Compress runs with identical (r0, r1) so even 500k pairs scan in < 0.2 ms
    chg = np.empty(n, dtype=bool)
    chg[0] = True
    chg[1:] = (r0[1:] != r0[:-1]) | (r1[1:] != r1[:-1])
    starts = np.flatnonzero(chg)
    ends = np.empty_like(starts)
    ends[:-1] = starts[1:]
    ends[-1] = n
    u0 = r0[starts]
    u1 = r1[starts]

    waves = []
    w_p0 = int(starts[0])
    w_p1 = int(ends[0])
    w_r0 = int(u0[0])
    w_r1 = int(u1[0])
    for idx in range(1, len(starts)):
        s_i = int(starts[idx])
        e_i = int(ends[idx])
        a_i = int(u0[idx])
        b_i = int(u1[idx])
        cand_r1 = b_i if b_i > w_r1 else w_r1
        if (cand_r1 - w_r0) <= max_wave_res:
            w_r1 = cand_r1
            w_p1 = e_i
        else:
            waves.append((w_p0, w_p1, w_r0, max(1, w_r1 - w_r0)))
            w_p0, w_p1, w_r0, w_r1 = s_i, e_i, a_i, b_i
    waves.append((w_p0, w_p1, w_r0, max(1, w_r1 - w_r0)))
    return perm, waves


class _TokV2WaveRunner:
    """Zero-race, L2-resident per-wave LUT precomputer & by-value `_CudaTokV2CtxC` builder."""

    def __init__(self, q_gpu: dict, t_gpu: dict, dev: torch.device, active: bool, q_offsets_cpu: np.ndarray | None = None):
        self.dev = dev
        self.active = bool(
            active
            and _CUDA_LIB is not None
            and hasattr(_CUDA_LIB, "parallax_cuda_precompute_tok_v2_wave")
            and q_gpu.get("q_z_i8") is not None
            and q_gpu.get("q_3di_prof") is not None
            and t_gpu.get("t_p3_vq") is not None
            and t_gpu.get("t_tok_pq4") is not None
            and t_gpu.get("t_tok_bias") is not None
            and q_gpu.get("_tok_meta") is not None
        )
        self.q_gpu = q_gpu
        self.t_gpu = t_gpu
        self._lut256 = None
        self._profile_pack = None
        self._expanded = False
        self._gather = None
        self._cap = 0
        self._exp_t = None
        self.q_offsets_cpu = None
        if self.active:
            self.q_offsets_cpu = (
                np.ascontiguousarray(q_offsets_cpu, dtype=np.int64)
                if q_offsets_cpu is not None
                else to_host(q_gpu["s_offsets"]).astype(np.int64, copy=False)
            )
            meta = q_gpu["_tok_meta"]
            self._exp_t = q_gpu.get("_tok_exp_prof_lut")
            if self._exp_t is None:
                self._exp_t = to_device(np.ascontiguousarray(meta["exp_prof_lut"], dtype=np.float32), dev)
            phi_np = np.ascontiguousarray(meta["phi_t_lut8"], dtype=np.float32)
            self._phi_arr = (ctypes.c_float * 8)(*[float(phi_np[i]) for i in range(8)])
            self._w_tok = float(meta["w_tok"])
            self._kappa = float(meta["kappa_over_denom"])
            self._psi = float(meta["psi_tok"])

    def __enter__(self):
        # Query vectors are large and read only by token alignments. Keep
        # them for all launches in this stream, not between profile passes.
        if self.active:
            self._raw_query = self.q_gpu
            source = self.q_gpu["q_z_i8"]
            self._raw_z = self._query_z = to_device(source, self.dev, non_blocking=True)
        return self

    def __exit__(self, exc_type, exc, tb):
        self._query_z = self._raw_z = None
        self._gather = None
        if self.active:
            self.q_gpu = self._raw_query
        self._lut256 = None
        self._cap = 0
        if self._expanded:
            backend(self.dev).cuda.empty_cache()
        return False

    def _bank_rows(self, count, extent, units, reserved):
        cache, _ = _get_cuda_l2_sm(self.dev.index)
        row_bytes = 256 * np.dtype('f4').itemsize
        ordinary = max(1, cache // row_bytes)
        if not count or reserved is None:
            return ordinary
        fill = (int(extent)*int(units)+count-1) // count
        if fill <= ordinary:
            return ordinary
        xp = backend(self.dev)
        xp.cuda.empty_cache()
        used = xp.cuda.memory_reserved(self.dev)
        available = max(0, xp.cuda.max_memory_allocated(self.dev) - used - reserved)
        workspace = 4 + 2*4 + 3*20 + 64
        rows = max(ordinary, min(fill, available // (row_bytes + workspace)))
        self._expanded |= rows > ordinary
        return rows

    def prioritize(self, query, offset, length, units, can_inline, *, reserved=None):
        self.q_gpu = self._raw_query
        self._query_z = self._raw_z
        self._gather = None
        old = self.q_offsets_cpu
        group = getattr(_CUDA_LIB, 'parallax_cuda_query_groups', None)
        xp = backend(self.dev)
        if group is not None and not can_inline and len(query):
            q, off, size = (np.ascontiguousarray(x, np.int32) for x in (query, offset, length))
            n = len(old)-1
            if reserved is not None:
                self._lut256 = None
                self._cap = 0
            extent = min(int(old[-1]), int(size.sum(dtype=np.int64)))
            fixed = None if reserved is None else reserved+8*(int(old[-1])+2*len(old))
            capacity = self._bank_rows(len(q), extent, units, fixed)
            order = np.empty(len(q), np.int64)
            starts = np.zeros(len(old), np.int64)
            spans = np.empty((min(n,len(q)),3), np.int64)
            schedule = np.empty((len(spans),4), np.int64)
            buffers = (q, off, size, old, order, starts, spans, schedule)
            count = group(len(q), n, capacity, *(a.ctypes.data for a in buffers))
            if count < 0:
                raise ValueError('Invalid token query interval')
            if count:
                rows = int(starts[-1])
                waves = schedule[:count].tolist()
                if not rows:
                    return None, waves
                total = waves[-1][2]+waves[-1][3]
                starts[-1] = total
                try:
                    runs = to_device(spans[:rows], self.dev, non_blocking=True)
                    take = xp.empty(total, dtype=xp.long, device=self.dev)
                    stream = xp.cuda.current_stream(self.dev).cuda_stream
                    rc = _CUDA_LIB.parallax_cuda_expand_profile_rows(rows, runs.data_ptr(), take.data_ptr(), stream)
                    if rc:
                        raise RuntimeError(f'CUDA profile indexing failed ({rc})')
                    size = max(w[3] for w in waves)
                    packed = dict(self._raw_query)
                    origins = to_device(starts, self.dev, non_blocking=True)
                    packed['s_offsets'] = xp.empty_like(origins)
                    columns = []
                    _extra_q = ('q_dm_i8', 'q_dp_i8') if ('q_dm_i8' in self._raw_query and 'q_dp_i8' in self._raw_query and self._raw_query['q_dm_i8'] is not None) else ()
                    for name in ('q_aa','q_alpha','q_3di','q_bias','q_phi_u8','q_tok_bias_u8','q_3di_prof', *_extra_q):
                        a = self._raw_query[name].reshape(-1, 20 if name in ('q_3di_prof','q_dm_i8','q_dp_i8') else 1)
                        packed[name] = a.new_empty((size,a.shape[1]))
                        columns.append((a, packed[name]))
                    self._query_z = self._raw_z.new_empty((size,64))
                    columns.append((self._raw_z.reshape(-1,64), self._query_z))
                    self._gather = (origins, take, columns)
                    self.q_gpu = packed
                    return order, waves
                except xp.cuda.OutOfMemoryError:
                    self.q_gpu = self._raw_query
                    self._query_z = self._raw_z
        start = old[query] + offset
        return self.plan(start, start+length, units, can_inline)

    def plan(self, begin, end, units, can_inline, *, reserved=None):
        # Use the actual profile row size and device cache. Keep an entire
        # resident wave of warps busy if possible. Gathering from unrelated
        # strands is cheaper than computing all intervening query profiles
        # only on the direct kernel path (one task per block).
        extent = int(end.max())-int(begin.min()) if len(begin) else 0
        capacity = self._bank_rows(len(begin), extent, units, reserved)
        perm, waves = _plan_tok_waves(begin, end, capacity)
        if (can_inline and len(waves) > 1 and len(begin) < units * len(waves)
                and hasattr(_CUDA_LIB, 'parallax_cuda_direct_profiles')):
            return None, [(0, len(begin), None, 0)]
        # Reuse the complete incoming priority order in each wave. Even if
        # already in group order, sparse query ranges may cross wave gaps.
        if perm is not None:
            for i, j, *_ in waves:
                perm[i:j].sort()
        return perm, waves

    def reserve_profile(self, waves, lanes):
        xp = backend(self.dev)
        multiple = lanes * (3 if lanes == 8 else 1)
        height = max((size for _, _, start, size in waves if start is not None), default=0)
        padded = ((height+multiple-1)//multiple)*multiple
        if padded > self._cap:
            self._lut256 = None
            if self._expanded:
                xp.cuda.empty_cache()
            self._lut256 = xp.empty((padded, 256), dtype=xp.float32, device=self.dev)
            self._cap = padded

    def prepare_wave(self, base_qp: int | None, wave_res: int, stream_ptr: int, lanes=1) -> _CudaTokV2CtxC:
        xp = backend(self.dev)
        if self._gather is not None:
            origins, take, columns = self._gather
            xp.sub(origins, base_qp, out=self.q_gpu['s_offsets'])
            rows = take[base_qp:base_qp + wave_res]
            for source, dest in columns:
                xp.index_select(source, 0, rows, out=dest[:wave_res])
            base_qp = 0
        if base_qp is None:
            if self._profile_pack is None:
                self._profile_pack = xp.cat((self._exp_t.reshape(-1), self.q_gpu['_tok_c256_f32'].reshape(-1)))
            table = self._profile_pack
        else:
            produce = _CUDA_LIB.parallax_cuda_precompute_tok_v2_wave
            packet = getattr(_CUDA_LIB, 'parallax_cuda_profile_packets', None)
            if not packet or self._query_z.data_ptr() % 16 or self.q_gpu['_tok_cb_i8'].data_ptr() % 16:
                lanes = 1
            if lanes > 1:
                produce = packet
            block = lanes * (3 if lanes == 8 else 1)
            padded = ((int(wave_res)+block-1)//block)*block
            if padded > self._cap:
                self._lut256 = None
                self._lut256 = xp.empty((padded, 256), dtype=xp.float32, device=self.dev)
                self._cap = padded
            rc = produce(
                int(base_qp), int(wave_res),
                self.q_gpu["q_3di_prof"].data_ptr(),
                self.q_gpu["_tok_c256_f32"].data_ptr(),
                self._exp_t.data_ptr(),
                self._lut256.data_ptr(),
                stream_ptr, *((lanes,) if lanes>1 else ()),
            )
            if rc != 0:
                raise RuntimeError(f"CUDA precompute_tok_v2_wave failed ({rc})")
            table = self._lut256
        ctx = _CudaTokV2CtxC()
        ctx.q_p3_lut256 = table.data_ptr()
        ctx.q_z_i8 = self._query_z.data_ptr()
        ctx.d_cb_i8 = self.q_gpu["_tok_cb_i8"].data_ptr()
        ctx.q_phi_u8 = self.q_gpu["q_phi_u8"].data_ptr()
        ctx.q_tok_bias_u8 = self.q_gpu["q_tok_bias_u8"].data_ptr()
        ctx.t_p3_vq = self.t_gpu["t_p3_vq"].data_ptr()
        ctx.t_tok_pq4 = self.t_gpu["t_tok_pq4"].data_ptr()
        ctx.t_tok_bias_u8 = self.t_gpu["t_tok_bias"].data_ptr()
        ctx.q_lut_base_qp = int(base_qp or 0)
        for i in range(8):
            ctx.phi_t_lut8[i] = self._phi_arr[i]
        ctx.w_tok = self._w_tok
        ctx.kappa_over_denom = self._kappa
        ctx.psi_tok = self._psi
        ctx.enabled = 2 if base_qp is None else lanes
        qdm_t = self.q_gpu.get("q_dm_i8")
        qdp_t = self.q_gpu.get("q_dp_i8")
        ctx.q_dm_i8 = qdm_t.data_ptr() if (qdm_t is not None and qdm_t.numel() > 0) else 0
        ctx.q_dp_i8 = qdp_t.data_ptr() if (qdp_t is not None and qdp_t.numel() > 0) else 0
        return ctx


def _run_cpu_tok_v2_score(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_alpha_flat, q_bias_flat, q_3di_prof_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat,
    q_tok_p3: dict, t_tok_p3: dict,
    rvq_cb, b62, go, ge, fs, stop_pen, g_oj, g_ej, f_sj,
    reverse_target: bool, compute_jnt: bool, q_stride: int,
) -> tuple[np.ndarray, np.ndarray]:
    P = len(pair_q_idx)
    if P == 0:
        return np.zeros(0, dtype=np.float32), np.zeros(0, dtype=np.float32)
    pq = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
    pt = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
    po = np.ascontiguousarray(pair_q_off, dtype=np.int32)
    pl = np.ascontiguousarray(pair_q_len, dtype=np.int32)
    qo = np.ascontiguousarray(q_offsets, dtype=np.int64)
    qa = np.ascontiguousarray(q_aa_flat, dtype=np.uint8)
    qal = np.ascontiguousarray(q_alpha_flat, dtype=np.float32)
    qbi = np.ascontiguousarray(q_bias_flat, dtype=np.float32)
    pr_c = np.ascontiguousarray(q_3di_prof_flat, dtype=np.int8) if q_3di_prof_flat is not None else None
    pr_ptr = pr_c.ctypes.data if pr_c is not None else 0

    to = t_offsets if (t_offsets.dtype == np.int64 and t_offsets.flags.c_contiguous) else np.ascontiguousarray(t_offsets, dtype=np.int64)
    ta = t_aa_flat if (t_aa_flat.dtype == np.uint8 and t_aa_flat.flags.c_contiguous) else np.ascontiguousarray(t_aa_flat, dtype=np.uint8)
    t3 = t_3di_flat if (t_3di_flat.dtype == np.uint8 and t_3di_flat.flags.c_contiguous) else np.ascontiguousarray(t_3di_flat, dtype=np.uint8)
    tr = t_rvq_flat if (t_rvq_flat.dtype == np.uint16 and t_rvq_flat.flags.c_contiguous) else np.ascontiguousarray(t_rvq_flat, dtype=np.uint16)
    has_tb = (t_bias_flat is not None and len(t_bias_flat) == len(t3))
    tb_c = (t_bias_flat if (t_bias_flat.dtype == np.uint8 and t_bias_flat.flags.c_contiguous) else np.ascontiguousarray(t_bias_flat, dtype=np.uint8)) if has_tb else None
    tb_ptr = tb_c.ctypes.data if tb_c is not None else 0

    tvq = t_tok_p3["t_p3_vq"]
    tvq = tvq if (tvq.dtype == np.uint8 and tvq.flags.c_contiguous) else np.ascontiguousarray(tvq, dtype=np.uint8)
    tpq = t_tok_p3["t_tok_pq4"].view(np.uint32)
    tpq = tpq if tpq.flags.c_contiguous else np.ascontiguousarray(tpq, dtype=np.uint32)
    ttb = t_tok_p3["t_tok_bias"]
    ttb = ttb if (ttb.dtype == np.uint8 and ttb.flags.c_contiguous) else np.ascontiguousarray(ttb, dtype=np.uint8)

    qz = np.ascontiguousarray(q_tok_p3["q_z_i8"], dtype=np.int8)
    qph = np.ascontiguousarray(q_tok_p3["q_phi_u8"], dtype=np.uint8)
    qtb = np.ascontiguousarray(q_tok_p3["q_tok_bias_u8"], dtype=np.uint8)
    cb_i8 = np.ascontiguousarray(q_tok_p3["cb_i8"], dtype=np.int8)
    c256 = np.ascontiguousarray(q_tok_p3["c256_f32"], dtype=np.float32)
    exp_l = np.ascontiguousarray(q_tok_p3["exp_prof_lut"], dtype=np.float32)
    phi_t = np.ascontiguousarray(q_tok_p3["phi_t_lut8"], dtype=np.float32)
    rvq_T = np.ascontiguousarray(rvq_cb.reshape(64, 20).T, dtype=np.float32)
    b62_T = np.ascontiguousarray(b62[:20, :20].T, dtype=np.float32)

    qdm_c = np.ascontiguousarray(q_tok_p3["q_dm_i8"], dtype=np.int8) if q_tok_p3.get("q_dm_i8") is not None else None
    qdp_c = np.ascontiguousarray(q_tok_p3["q_dp_i8"], dtype=np.int8) if q_tok_p3.get("q_dp_i8") is not None else None
    qdm_ptr = qdm_c.ctypes.data if qdm_c is not None else 0
    qdp_ptr = qdp_c.ctypes.data if qdp_c is not None else 0
    out_e = np.empty(P, dtype=np.float32)
    out_j = np.empty(P, dtype=np.float32) if compute_jnt else np.empty(1, dtype=np.float32)
    _DUAL_LIB.fsw3_tok_v2_dual_score_batch_cpp(
        int(P), pq.ctypes.data, pt.ctypes.data, po.ctypes.data, pl.ctypes.data,
        qo.ctypes.data, qa.ctypes.data, qal.ctypes.data, qbi.ctypes.data, pr_ptr,
        qz.ctypes.data, qph.ctypes.data, qtb.ctypes.data,
        to.ctypes.data, ta.ctypes.data, t3.ctypes.data, tr.ctypes.data, tb_ptr,
        tvq.ctypes.data, tpq.ctypes.data, ttb.ctypes.data,
        rvq_T.ctypes.data, b62_T.ctypes.data,
        cb_i8.ctypes.data, c256.ctypes.data, exp_l.ctypes.data, phi_t.ctypes.data,
        float(go), float(ge), float(fs), float(stop_pen),
        float(g_oj), float(g_ej), float(f_sj),
        float(q_tok_p3["w_tok"]), float(q_tok_p3["kappa_over_denom"]), float(q_tok_p3["psi_tok"]),
        1 if reverse_target else 0, 1 if compute_jnt else 0, int(q_stride),
        out_e.ctypes.data, out_j.ctypes.data,
        qdm_ptr, qdp_ptr,
    )
    return out_e, (out_j if compute_jnt else np.zeros(P, dtype=np.float32))


def fsw3_dual_score_batch_cpu(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, reverse_target, compute_jnt, q_stride: int = 3,
    q_3di_prof_flat=None,
    go_j: float | None = None, ge_j: float | None = None, fs_j: float | None = None,
    force_fp32: bool = False,
    q_tok_p3: dict | None = None, t_tok_p3: dict | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    P = len(pair_q_idx)
    if P == 0:
        return np.zeros(0, dtype=np.float32), np.zeros(0, dtype=np.float32)
    g_oj = float(go if go_j is None else go_j)
    g_ej = float(ge if ge_j is None else ge_j)
    f_sj = float(fs if fs_j is None else fs_j)

    if q_tok_p3 is not None and t_tok_p3 is not None and _DUAL_LIB is not None and hasattr(_DUAL_LIB, "fsw3_tok_v2_dual_score_batch_cpp") and ((compute_jnt and q_3di_prof_flat is not None) or q_tok_p3.get("q_dm_i8") is not None):
        return _run_cpu_tok_v2_score(
            pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
            q_offsets, q_aa_flat, q_alpha_flat, q_bias_flat, q_3di_prof_flat,
            t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat,
            q_tok_p3, t_tok_p3, rvq_cb, b62, go, ge, fs, stop_pen, g_oj, g_ej, f_sj,
            bool(reverse_target), bool(compute_jnt), int(q_stride),
        )

    if q_stride == 1 or force_fp32:
        return _rescore_fp32_subset(
            np.arange(P, dtype=np.int64), pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
            q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
            t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di,
            go, ge, fs, stop_pen, reverse_target, compute_jnt, int(q_stride), q_3di_prof_flat, g_oj, g_ej, f_sj,
        )

    if _DUAL_LIB is not None:
        rvq_T = np.ascontiguousarray(rvq_cb.reshape(64, 20).T, dtype=np.float32)
        b62_T = np.ascontiguousarray(b62.T, dtype=np.float32)
        m3d_c = np.ascontiguousarray(m3di, dtype=np.float32)
        pq = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
        pt = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
        po = np.ascontiguousarray(pair_q_off, dtype=np.int32)
        pl = np.ascontiguousarray(pair_q_len, dtype=np.int32)
        out_e = np.empty(P, dtype=np.float32)
        out_j = np.empty(P, dtype=np.float32) if compute_jnt else np.empty(1, dtype=np.float32)
        tb_ptr = t_bias_flat.ctypes.data if (t_bias_flat is not None and len(t_bias_flat) == len(t_3di_flat)) else 0
        pr_c = np.ascontiguousarray(q_3di_prof_flat, dtype=np.int8) if q_3di_prof_flat is not None else None
        pr_ptr = pr_c.ctypes.data if pr_c is not None else 0
        _DUAL_LIB.fsw3_dual_int16_avx512(
            int(P), pq.ctypes.data, pt.ctypes.data, po.ctypes.data, pl.ctypes.data,
            q_offsets.ctypes.data, q_aa_flat.ctypes.data, q_3di_flat.ctypes.data,
            q_alpha_flat.ctypes.data, q_bias_flat.ctypes.data,
            t_offsets.ctypes.data, t_aa_flat.ctypes.data, t_3di_flat.ctypes.data,
            t_rvq_flat.ctypes.data, tb_ptr,
            rvq_T.ctypes.data, b62_T.ctypes.data, m3d_c.ctypes.data,
            float(go), float(ge), float(fs), float(stop_pen),
            g_oj, g_ej, f_sj,
            1 if reverse_target else 0, 1 if compute_jnt else 0, pr_ptr,
            out_e.ctypes.data, out_j.ctypes.data,
        )
        out_j_fin = out_j if compute_jnt else np.zeros(P, dtype=np.float32)
        sat = np.nonzero((out_e >= 900.0) | (out_j_fin >= 900.0))[0]
        if len(sat) > 0:
            se_s, sj_s = _rescore_fp32_subset(
                sat, pq, pt, po, pl,
                q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
                t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di,
                go, ge, fs, stop_pen, reverse_target, compute_jnt, 3, pr_c, g_oj, g_ej, f_sj,
            )
            out_e[sat] = se_s
            if compute_jnt:
                out_j_fin[sat] = sj_s
        return out_e, out_j_fin

    tb_arr = t_bias_flat if (t_bias_flat is not None and len(t_bias_flat) == len(t_3di_flat)) else np.empty(0, dtype=np.uint8)
    pr_arr = q_3di_prof_flat if q_3di_prof_flat is not None else _EMPTY_PROF
    z = np.zeros_like(q_alpha_flat)
    se = fsw3_score_batch_numba(
        pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
        q_offsets, q_aa_flat, q_3di_flat, z, q_bias_flat,
        t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, tb_arr, rvq_cb, b62, m3di,
        go, ge, fs, stop_pen, reverse_target, 3, _EMPTY_PROF, _ACTIVE_RVQ_CONF_LUT,
    )
    sj = (
        fsw3_score_batch_numba(
            pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
            q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
            t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, tb_arr, rvq_cb, b62, m3di,
            g_oj, g_ej, f_sj, stop_pen, reverse_target, 3, pr_arr, _ACTIVE_RVQ_CONF_LUT,
        )
        if compute_jnt else np.zeros(P, dtype=np.float32)
    )
    return se, sj



_ACTIVE_RVQ_CONF_LUT = np.ones(8, dtype=np.float32)
_CUDA_RVQ_LUT_KEY: dict[int, tuple] = {}


def set_rvq_conf_lut(lut8: np.ndarray | None, device=None) -> np.ndarray:
    """Upload the 8-entry target-confidence RVQ shrinkage table to CPU C++ and CUDA."""
    global _ACTIVE_RVQ_CONF_LUT
    arr = np.ones(8, dtype=np.float32) if lut8 is None else np.ascontiguousarray(lut8, dtype=np.float32).reshape(8)
    _ACTIVE_RVQ_CONF_LUT = arr
    if _DUAL_LIB is not None and hasattr(_DUAL_LIB, "parallax_cpu_set_rvq_conf_lut"):
        _DUAL_LIB.parallax_cpu_set_rvq_conf_lut(arr.ctypes.data)
    if device is None or str(device).partition(":")[0] == "cpu":
        return arr
    if _CUDA_LIB is not None and hasattr(_CUDA_LIB, "parallax_cuda_set_rvq_conf_lut"):
        xp = backend(device)
        _td = xp.device(device)
        dev_idx = _td.index if _td.index is not None else xp.cuda.current_device()
        key = tuple(float(x) for x in arr)
        if _CUDA_RVQ_LUT_KEY.get(dev_idx) != key:
            with xp.cuda.device(dev_idx):
                rc = _default_stream_only(_CUDA_LIB.parallax_cuda_set_rvq_conf_lut, _td)(arr.ctypes.data)
            if rc != 0:
                raise RuntimeError(f"CUDA rvq_conf_lut upload failed with error {rc}")
            _CUDA_RVQ_LUT_KEY[dev_idx] = key
    return arr

def _ensure_cuda_tables(rvq_cb: np.ndarray, b62: np.ndarray, m3di: np.ndarray, device=None):
    global _CUDA_TABLES_KEY
    xp = backend(device)
    dev_idx = xp.cuda.current_device() if device is None else xp.device(device).index
    if dev_idx is None:
        dev_idx = xp.cuda.current_device()
    xp.cuda.set_device(dev_idx)
    owner = xp.device("cuda", dev_idx)
    key = (rvq_cb.ctypes.data, float(rvq_cb.sum()), float(rvq_cb.flat[0]), b62.ctypes.data, m3di.ctypes.data)
    if _CUDA_TABLES_KEY.get(dev_idx) == key:
        set_rvq_conf_lut(_ACTIVE_RVQ_CONF_LUT, device=owner)
        return
    rvq_T = np.ascontiguousarray(rvq_cb.reshape(64, 20).T, dtype=np.float32)
    b62_T = np.ascontiguousarray(b62.T, dtype=np.float32)
    m3d_c = np.ascontiguousarray(m3di, dtype=np.float32)
    upload = _default_stream_only(_CUDA_LIB.parallax_cuda_upload_tables, owner)
    rc = upload(rvq_T.ctypes.data, b62_T.ctypes.data, m3d_c.ctypes.data)
    if rc != 0:
        raise RuntimeError(f"CUDA constant-table upload failed with error {rc}")
    _CUDA_TABLES_KEY[dev_idx] = key
    set_rvq_conf_lut(_ACTIVE_RVQ_CONF_LUT, device=owner)


_CUDA_DEV_PROPS = {}


def _get_cuda_l2_sm(dev_idx: int) -> tuple[int, int]:
    v = _CUDA_DEV_PROPS.get(dev_idx)
    if v is not None:
        return v
    l2 = ctypes.c_int32(0)
    sm = ctypes.c_int32(0)
    if _CUDA_LIB is not None and hasattr(_CUDA_LIB, "parallax_cuda_device_l2_sm"):
        _CUDA_LIB.parallax_cuda_device_l2_sm(ctypes.byref(l2), ctypes.byref(sm))
    res = (max(4 * 1024 * 1024, int(l2.value)), max(1, int(sm.value)))
    _CUDA_DEV_PROPS[dev_idx] = res
    return res


def _get_cuda_cursor(dev_idx: int, dev):
    xp = backend(dev)
    return xp.zeros(1, dtype=xp.int32, device=dev)


def _default_stream_only(fn, device):
    """Order a legacy CUDA entry point between its producer and consumer."""
    xp = backend(device)
    stream = xp.cuda.current_stream(device)
    if stream.cuda_stream == 0:
        return fn
    default = xp.cuda.default_stream(device)

    def ordered(*args):
        default.wait_stream(stream)
        try:
            return fn(*args)
        finally:
            stream.wait_stream(default)

    return ordered


def _score_plan(fields, offsets, transpose, strip_width: int = 9 * 32):
    """Order independent matrices by solver, border storage, then work.

    The two most significant bits distinguish three disjoint classes.
    The remaining 62 suffice for the product of two signed int32 lengths.
    A permutation changes neither arithmetic nor the order returned.
    """
    import torch
    pq, pt, po, pl = fields
    idx = pt.long()
    lt = offsets.index_select(0, idx + 1) - offsets.index_select(0, idx)
    del idx
    cta = lt > 4096
    crosses = (pl > strip_width) & ~cta if transpose else torch.zeros_like(cta)
    wide = crosses & (lt > 1024)
    narrow = ~(wide | cta)
    params = torch.stack((narrow.sum(), wide.sum(),
                          torch.where(crosses & narrow, lt, 0).amax(),
                          torch.where(wide, lt, 0).amax(), torch.where(cta, pl, 0).amax() if transpose else pl.amax()))
    work = lt * pl
    work.add_(narrow, alpha=1 << 62).add_(cta, alpha=-(1 << 62))
    del lt, cta, wide, narrow, crosses
    order = torch.argsort(work, descending=True, stable=True)
    a, b, nx, wx, nq = params.tolist()
    layout = [(0, a, False, nx), (a, a+b, False, wx), (a+b, len(pl), True, 0)]
    return order, [(start, end, big, max(16, nq + 4) if big or not transpose else max(1, nt))
                   for start, end, big, nt in layout if end > start]


def _score_plan_host(fields, offsets, transpose, strip_width: int = 9 * 32):
    _, pt, _, pl = fields
    lt = offsets[pt + 1] - offsets[pt]
    cta = lt > 4096
    crosses = (pl > strip_width) & ~cta if transpose else np.zeros_like(cta)
    wide = crosses & (lt > 1024)
    cells = pl * lt
    for mask, big in ((~(wide | cta), False), (wide, False), (cta, True)):
        rows = np.flatnonzero(mask)
        if len(rows):
            extent = (int(lt[mask & crosses].max(initial=1)) if transpose and not big
                      else max(16, int(pl[rows].max()) + 4))
            yield rows[np.argsort(-cells[rows], kind='stable')], big, extent


def _packet_scores(fields, query, target, q_offsets, t_offsets, penalties, step,
                   reverse, budget, workers, cursor, bias, *, trace=False):
    """Bound the work queue by the device cache, preserving input order.

    One matrix consumes four integer coordinates and two binary32 outputs.
    Two float pairs cross each 64-column boundary. The leading query packet
    is padded by at most seven rows to align consecutive eight-row loads.
    """
    dev = query['q_aa'].device
    xp = backend(dev)
    stream = xp.cuda.current_stream(dev).cuda_stream
    tile = max(1, budget // ((len(fields)+(9 if trace else 2))*np.dtype('i4').itemsize))
    n = len(fields[0])
    result = np.empty((n, 9), dtype=np.int32) if trace else np.empty((2, n), dtype=np.float32)
    fn = _CUDA_LIB.parallax_cuda_packet_score
    with _TokV2WaveRunner(query, target, dev, True, q_offsets_cpu=q_offsets) as runner:
        def batches():
            for a in range(0, n, tile):
                t = fields[1][a:a+tile]
                lengths = t_offsets[t+1] - t_offsets[t]
                for wide in (False, True):
                    group = np.flatnonzero((lengths > 4096) == wide)
                    if len(group):
                        yield group+a, lengths[group], wide

        for rows, lengths, wide in batches():
            q, t, off, length = (x[rows] for x in fields)
            from ._host_arrays import work_order
            order = work_order(lengths, length)
            phased = step == 3 and not wide and not trace
            ldm = int(length.max()) + (23 if phased else 7)
            stride = (3 if wide else 2) if trace else 1
            per_cta = 2 * 4 * np.dtype('f4').itemsize * stride * ldm
            active = 2 * min((len(rows)+1)//2, max(1, workers//2), max(1, budget//per_cta))
            pending = len(rows) * ((4 + (9 if trace else 2))*4 + int(phased)) + (active//2)*per_cta
            perm, waves = runner.prioritize(q[order], off[order], length[order], active, False,
                                             reserved=pending)
            if perm is not None:
                order = order[perm]
            queue = to_device(np.stack([x[order] for x in (q, t, off, length)]), dev, non_blocking=True)
            out = xp.empty((len(rows), 9), device=dev, dtype=xp.int32) if trace else xp.empty((2, len(rows)), device=dev, dtype=xp.float32)
            support = xp.empty(max(j-i for i, j, _, _ in waves), dtype=xp.uint8, device=dev) if phased else None
            border = xp.empty((active, stride, ldm, 4), dtype=xp.float32, device=dev)
            bank = runner.q_gpu
            runner.reserve_profile(waves, 8)
            for i, j, base, height in waves:
                ctx = runner.prepare_wave(base, height, stream, lanes=8)
                rc = fn(
                    j-i, *(queue[r][i:].data_ptr() for r in range(4)),
                    *(bank[k].data_ptr() for k in ('s_offsets', 'q_aa', 'q_alpha', 'q_bias')),
                    *(target[k].data_ptr() for k in ('t_offsets', 't_aa', 't_3di', 't_rvq')), bias,
                    border.data_ptr(), ldm, min(active, ((j-i+1)//2)*2), cursor.data_ptr(),
                    *penalties, int(reverse), step, int(wide),
                    None if trace else out[0][i:].data_ptr(), None if trace else out[1][i:].data_ptr(),
                    stream, ctypes.byref(ctx), out[i:].data_ptr() if trace else None,
                    height, support.data_ptr() if support is not None else None,
                )
                if rc:
                    raise RuntimeError(f'CUDA dual-channel packet launch failed ({rc})')
            if trace:
                result[rows[order]] = to_host(out)
            else:
                result[:, rows[order]] = to_host(out)
            del border, out, queue, support, bank
    return result if trace else tuple(result)


def fsw3_dual_score_batch_cuda(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_gpu: dict, t_gpu: dict, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, reverse_target, compute_jnt,
    q_stride: int = 3, cpu_arrays: dict | None = None,
    t_offsets_cpu: np.ndarray | None = None,
    go_j: float | None = None, ge_j: float | None = None, fs_j: float | None = None,
    witness: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    P = len(pair_q_idx)
    if P == 0:
        return np.zeros(0, dtype=np.float32), np.zeros(0, dtype=np.float32)
    g_oj = float(go if go_j is None else go_j)
    g_ej = float(ge if ge_j is None else ge_j)
    f_sj = float(fs if fs_j is None else fs_j)
    dev = q_gpu["q_aa"].device
    xp = backend(dev)
    dev_idx = dev.index if dev.index is not None else xp.cuda.current_device()
    xp.cuda.set_device(dev_idx)
    xp.cuda.empty_cache()
    _ensure_cuda_tables(rvq_cb, b62, m3di, device=dev)
    _, sm_count = _get_cuda_l2_sm(dev_idx)
    cursor = _get_cuda_cursor(dev_idx, dev)

    pq_np = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
    pt_np = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
    po_np = np.ascontiguousarray(pair_q_off, dtype=np.int32)
    pl_np = np.ascontiguousarray(pair_q_len, dtype=np.int32)

    tb_ptr = t_gpu["t_bias"].data_ptr() if (t_gpu["t_bias"] is not None and t_gpu["t_bias"].numel() > 0) else 0
    qp_t = q_gpu.get("q_3di_prof")
    qp_ptr = qp_t.data_ptr() if (qp_t is not None and qp_t.numel() > 0) else 0

    if not (go >= ge and g_oj >= g_ej):
        raise ValueError(f"CUDA affine gap scan requires go >= ge (got evo=({go},{ge}), joint=({g_oj},{g_ej}))")
    # Only the host fallback needs a host copy of target offsets. For
    # large batches the matrix labels and permutation stay on the device.
    _can_tr = (hasattr(_CUDA_LIB, "parallax_cuda_fsw3_transposed")
               and q_stride in (1, 3) and min(ge, g_ej, fs, f_sj) >= 0 and stop_pen <= 0 and qp_ptr % 4 == 0)
    fields = pq_np, pt_np, po_np, pl_np
    def send(x):
        return to_device(x, dev, non_blocking=True)
    _tok_active_plan = bool(
        compute_jnt and qp_ptr != 0
        and _CUDA_LIB is not None and hasattr(_CUDA_LIB, "parallax_cuda_precompute_tok_v2_wave")
        and q_gpu.get("q_z_i8") is not None and t_gpu.get("t_p3_vq") is not None
        and t_gpu.get("t_tok_pq4") is not None and t_gpu.get("t_tok_bias") is not None
        and q_gpu.get("_tok_meta") is not None
    )
    _qz_raw = q_gpu.get('q_z_i8')
    _qz_align_ok = _qz_raw is not None and (isinstance(_qz_raw, np.ndarray) or not (_qz_raw.data_ptr() % 16))
    if (_tok_active_plan and _can_tr and witness is None and hasattr(_CUDA_LIB, 'parallax_cuda_packet_score')
            and q_gpu.get('q_dm_i8') is not None and q_gpu.get('q_dp_i8') is not None
            and q_gpu['q_dm_i8'].numel() and q_gpu['q_dp_i8'].numel()
            and not (q_gpu['q_dm_i8'].data_ptr() % 4 or q_gpu['q_dp_i8'].data_ptr() % 4)
            and _qz_align_ok and not (q_gpu['_tok_cb_i8'].data_ptr() % 16)):
        capacity = min(_CUDA_LIB.parallax_cuda_packet_capacity(q_stride, int(w), 0) for w in (False, True))
        if capacity:
            qt = cpu_arrays.get('q_offsets') if cpu_arrays is not None else None
            tt = t_offsets_cpu if t_offsets_cpu is not None else (cpu_arrays or {}).get('t_offsets')
            if tt is None:
                tt = to_host(t_gpu['t_offsets'])
            budget, _ = _get_cuda_l2_sm(dev_idx)
            return _packet_scores(fields, q_gpu, t_gpu, qt, tt, (go, ge, fs, stop_pen, g_oj, g_ej, f_sj),
                                  q_stride, reverse_target, budget, capacity * sm_count, cursor, tb_ptr)
    fuse = (witness is not None and not reverse_target and q_stride == 1
            and _tok_active_plan and _can_tr and hasattr(_CUDA_LIB, 'parallax_cuda_score_witness'))
    if witness is not None:
        if witness.dtype != np.int32 or witness.shape != (P, 3):
            raise ValueError('Invalid path summary layout')
        witness[:, 0] = -1
    lanes = 4 if q_stride == 1 else 6
    _strip_width = (lanes * 32 - (lanes - 1)) if _tok_active_plan else 9 * 32
    resident = None
    if xp.cuda is not driver and P >= 65536:
        try:
            device_fields = tuple(map(send, fields))
            perm, slabs = _score_plan(device_fields, t_gpu['t_offsets'], _can_tr, _strip_width)
            resident = (device_fields, perm)
        except xp.cuda.OutOfMemoryError:
            device_fields = None
    if resident is not None:
        plans = ((perm[a:b], big, extent) for a, b, big, extent in slabs)
        oe_all = xp.empty(P, dtype=xp.float32, device=dev)
        oj_all = xp.empty_like(oe_all) if compute_jnt else None
    else:
        if t_offsets_cpu is None and cpu_arrays is not None:
            t_offsets_cpu = cpu_arrays.get('t_offsets')
        if t_offsets_cpu is None:
            t_offsets_cpu = to_host(t_gpu['t_offsets'])
        plans = _score_plan_host(fields, t_offsets_cpu, _can_tr, _strip_width)
        out_e = np.empty(P, dtype=np.float32)
        if compute_jnt:
            out_j = np.empty_like(out_e)
    q_off_hint = cpu_arrays.get("q_offsets") if cpu_arrays is not None else None
    with _TokV2WaveRunner(q_gpu, t_gpu, dev, bool(compute_jnt), q_offsets_cpu=q_off_hint) as tok_run:
      st_ptr = xp.cuda.current_stream(dev).cuda_stream
      for order, use_cta, max_lq in plans:
          use_transpose = _can_tr and not use_cta
          Ps = len(order)
          collect = fuse and use_transpose
          if resident is not None:
              pq_s, pt_s, po_s, pl_s = (x.index_select(0, order) for x in device_fields)
          else:
              pq_s, pt_s, po_s, pl_s = (send(x[order]) for x in fields)
          if use_cta:
              n_blocks = min(sm_count * 2, Ps)
              bnd_buf = xp.empty((n_blocks, max_lq * 2, 2), dtype=xp.float32, device=dev)
          else:
              n_blocks = min(sm_count * 8, max(32, (Ps + 7) // 8))
              if use_transpose:
                  scale = 2 if collect else (4 if q_stride != 1 else 1)
                  need = scale * max_lq
                  free_b, _ = xp.cuda.mem_get_info(dev_idx)
                  budget_b = min(256 * 1024 * 1024, max(32 * 1024 * 1024, int(free_b // 6)))
                  per_row = 8 * 16 * scale
                  budget_b = min(budget_b, n_blocks * 1024 * per_row)
                  max_nb = max(1, budget_b // max(1, 8 * need * 16))
                  n_blocks = min(n_blocks, max_nb)
                  max_lq = need
              bnd_buf = xp.empty((n_blocks * 8, max_lq * 2, 2), dtype=xp.float32, device=dev)
          oe_g = xp.empty(Ps, dtype=xp.float32, device=dev)
          oj_g = xp.empty(Ps, dtype=xp.float32, device=dev) if compute_jnt else xp.empty(1, dtype=xp.float32, device=dev)
          score = _CUDA_LIB.parallax_cuda_fsw3_transposed if use_transpose else _default_stream_only(_CUDA_LIB.parallax_cuda_fsw3_dual, dev)
          if tok_run.active:
              if collect:
                  score = _CUDA_LIB.parallax_cuda_score_witness
                  evidence = xp.empty((Ps, 3), dtype=xp.int32, device=dev)
              ord_cpu = order if isinstance(order, np.ndarray) else to_host(order)
              w_perm, waves = tok_run.prioritize(pq_np[ord_cpu], po_np[ord_cpu], pl_np[ord_cpu], sm_count, use_cta)
              q_gpu = tok_run.q_gpu
              qp_ptr = q_gpu['q_3di_prof'].data_ptr()
              if w_perm is not None:
                  w_perm_g = to_device(w_perm, dev, non_blocking=True)
                  pq_w = pq_s.index_select(0, w_perm_g); pt_w = pt_s.index_select(0, w_perm_g)
                  po_w = po_s.index_select(0, w_perm_g); pl_w = pl_s.index_select(0, w_perm_g)
                  oe_w = xp.empty_like(oe_g); oj_w = xp.empty_like(oj_g)
              else:
                  pq_w, pt_w, po_w, pl_w, oe_w, oj_w = pq_s, pt_s, po_s, pl_s, oe_g, oj_g
              for p0, p1, base_qp, wave_res in waves:
                  ctx = tok_run.prepare_wave(base_qp, wave_res, st_ptr, lanes if use_transpose else 1)
                  nw = p1 - p0
                  nb_w = min(n_blocks, nw if use_cta else max(1, (nw + 7) // 8))
                  rc = score(
                      int(nw),
                      pq_w[p0:].data_ptr(), pt_w[p0:].data_ptr(), po_w[p0:].data_ptr(), pl_w[p0:].data_ptr(),
                      q_gpu["s_offsets"].data_ptr(), q_gpu["q_aa"].data_ptr(), q_gpu["q_3di"].data_ptr(),
                      q_gpu["q_alpha"].data_ptr(), q_gpu["q_bias"].data_ptr(),
                      t_gpu["t_offsets"].data_ptr(), t_gpu["t_aa"].data_ptr(), t_gpu["t_3di"].data_ptr(),
                      t_gpu["t_rvq"].data_ptr(), tb_ptr,
                      bnd_buf.data_ptr(), int(max_lq//2 if collect else max_lq), int(nb_w), cursor.data_ptr(), 1 if use_cta else 0,
                      float(go), float(ge), float(fs), float(stop_pen),
                      g_oj, g_ej, f_sj,
                      1 if reverse_target else 0, 1 if compute_jnt else 0, int(q_stride),
                      qp_ptr, oe_w[p0:].data_ptr(), oj_w[p0:].data_ptr(),
                      st_ptr, ctypes.byref(ctx),
                      *((evidence[p0:].data_ptr(),) if collect else ()),
                  )
                  if rc != 0:
                      raise RuntimeError(f"CUDA fsw3_dual kernel launch failed with error {rc}")
              if collect:
                  witnessed = ord_cpu if w_perm is None else ord_cpu[w_perm]
                  witness[witnessed] = to_host(evidence)
                  del evidence, witnessed
              if w_perm is not None:
                  oe_g.scatter_(0, w_perm_g, oe_w)
                  oj_g.scatter_(0, w_perm_g, oj_w)
                  del w_perm_g, pq_w, pt_w, po_w, pl_w, oe_w, oj_w
          else:
              _evo_ctx_keep, _evo_ctx_ptr = _evo_only_tok_ctx(q_gpu)
              rc = score(
                  int(Ps), pq_s.data_ptr(), pt_s.data_ptr(), po_s.data_ptr(), pl_s.data_ptr(),
                  q_gpu["s_offsets"].data_ptr(), q_gpu["q_aa"].data_ptr(), q_gpu["q_3di"].data_ptr(),
                  q_gpu["q_alpha"].data_ptr(), q_gpu["q_bias"].data_ptr(),
                  t_gpu["t_offsets"].data_ptr(), t_gpu["t_aa"].data_ptr(), t_gpu["t_3di"].data_ptr(),
                  t_gpu["t_rvq"].data_ptr(), tb_ptr,
                  bnd_buf.data_ptr(), int(max_lq), int(n_blocks), cursor.data_ptr(), 1 if use_cta else 0,
                  float(go), float(ge), float(fs), float(stop_pen),
                  g_oj, g_ej, f_sj,
                  1 if reverse_target else 0, 1 if compute_jnt else 0, int(q_stride),
                  qp_ptr, oe_g.data_ptr(), oj_g.data_ptr(),
                  st_ptr, _evo_ctx_ptr,
              )
              if rc != 0:
                  raise RuntimeError(f"CUDA fsw3_dual kernel launch failed with error {rc}")
          del bnd_buf, pq_s, pt_s, po_s, pl_s
          if resident is not None:
              oe_all.scatter_(0, order, oe_g)
              if compute_jnt:
                  oj_all.scatter_(0, order, oj_g)
          else:
              out_e[order] = to_host(oe_g)
              if compute_jnt:
                  out_j[order] = to_host(oj_g)
          del oe_g, oj_g
    if resident is not None:
        out_e = oe_all.cpu().numpy()
        if compute_jnt:
            out_j = oj_all.cpu().numpy()
    if not compute_jnt:
        out_j = np.zeros(P, dtype=np.float32)

    if cpu_arrays is not None:
        sat = np.nonzero(~np.isfinite(out_e) | ~np.isfinite(out_j))[0]
        if len(sat) > 0:
            se_s, sj_s = _rescore_fp32_subset(
                sat, pq_np, pt_np, po_np, pl_np,
                cpu_arrays["q_offsets"], cpu_arrays["q_aa"], cpu_arrays["q_3di"],
                cpu_arrays["q_alpha"], cpu_arrays["q_bias"],
                cpu_arrays["t_offsets"], cpu_arrays["t_aa"], cpu_arrays["t_3di"],
                cpu_arrays["t_rvq"], cpu_arrays["t_bias"], rvq_cb, b62, m3di,
                go, ge, fs, stop_pen, reverse_target, compute_jnt, q_stride,
                cpu_arrays.get("q_3di_prof"), g_oj, g_ej, f_sj,
                q_tok_p3=q_gpu.get("_host_tok"), t_tok_p3=cpu_arrays if "t_p3_vq" in cpu_arrays else None,
            )
            out_e[sat] = se_s
            if compute_jnt:
                out_j[sat] = sj_s
    return out_e, out_j

@njit(parallel=True, fastmath=False, cache=True)
def fsw3_traceback_batch_hsp_numba(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, q_stride=3, q_3di_prof_flat=_EMPTY_PROF, rvq_lut=_ONES_8,
):
    P = pair_q_idx.shape[0]
    out = np.zeros((P, 9), dtype=np.int32)
    hsp = np.ones((P, 1), dtype=np.float32)
    has_tb = t_bias_flat.shape[0] == t_aa_flat.shape[0]
    has_prof = q_3di_prof_flat.shape[0] == q_aa_flat.shape[0]
    empty_tb = np.empty(0, dtype=np.uint8)
    empty_pr = np.empty((0, 20), dtype=np.int8)
    for k in prange(P):
        qi = pair_q_idx[k]; ti = pair_t_idx[k]
        qs = q_offsets[qi] + pair_q_off[k]; qe = qs + pair_q_len[k]
        ts = t_offsets[ti]; te = t_offsets[ti + 1]
        tb_s = t_bias_flat[ts:te] if has_tb else empty_tb
        pr_s = q_3di_prof_flat[qs:qe] if has_prof else empty_pr
        _, a_qs, a_qe, a_ts, a_te, alen, n_id, n_mm, n_go, n_fs = fsw3_traceback_pair_numba(
            q_aa_flat[qs:qe], q_3di_flat[qs:qe], q_alpha_flat[qs:qe], q_bias_flat[qs:qe],
            t_aa_flat[ts:te], t_3di_flat[ts:te], t_rvq_flat[ts:te], tb_s,
            rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_stride, pr_s, rvq_lut, hsp[k],
        )
        out[k, 0] = a_qs; out[k, 1] = a_qe; out[k, 2] = a_ts; out[k, 3] = a_te
        out[k, 4] = alen; out[k, 5] = n_id; out[k, 6] = n_mm; out[k, 7] = n_go; out[k, 8] = n_fs
    return out, hsp[:, 0]


def fsw3_traceback_batch_fast(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, q_stride: int = 3, q_3di_prof_flat=None,
    q_tok_p3: dict | None = None, t_tok_p3: dict | None = None,
    return_hsp_counts: bool = False,
):
    P = len(pair_q_idx)
    if P == 0:
        z = np.zeros((0, 9), dtype=np.int32)
        return (z, np.ones(0, dtype=np.float32)) if return_hsp_counts else z
    if _DUAL_LIB is not None and _HAS_CPP_TB:
        rvq_T = np.ascontiguousarray(rvq_cb.reshape(64, 20).T, dtype=np.float32)
        b62_T = np.ascontiguousarray(b62.T, dtype=np.float32)
        m3d_c = np.ascontiguousarray(m3di, dtype=np.float32)
        pq = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
        pt = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
        po = np.ascontiguousarray(pair_q_off, dtype=np.int32)
        pl = np.ascontiguousarray(pair_q_len, dtype=np.int32)
        out_tb = np.zeros((P, 9), dtype=np.int32)
        tb_ptr = t_bias_flat.ctypes.data if (t_bias_flat is not None and len(t_bias_flat) == len(t_3di_flat)) else 0
        pr_c = np.ascontiguousarray(q_3di_prof_flat, dtype=np.int8) if q_3di_prof_flat is not None else None
        pr_ptr = pr_c.ctypes.data if pr_c is not None else 0
        if (not return_hsp_counts) and q_tok_p3 is not None and t_tok_p3 is not None and hasattr(_DUAL_LIB, "fsw3_tok_v2_traceback_batch_cpp") and (pr_c is not None or q_tok_p3.get("q_dm_i8") is not None):
            tvq = np.ascontiguousarray(t_tok_p3["t_p3_vq"], dtype=np.uint8)
            tpq = np.ascontiguousarray(t_tok_p3["t_tok_pq4"].view(np.uint32), dtype=np.uint32)
            ttb = np.ascontiguousarray(t_tok_p3["t_tok_bias"], dtype=np.uint8)
            qz = np.ascontiguousarray(q_tok_p3["q_z_i8"], dtype=np.int8)
            qph = np.ascontiguousarray(q_tok_p3["q_phi_u8"], dtype=np.uint8)
            qtb = np.ascontiguousarray(q_tok_p3["q_tok_bias_u8"], dtype=np.uint8)
            qdm_tb = np.ascontiguousarray(q_tok_p3["q_dm_i8"], dtype=np.int8) if q_tok_p3.get("q_dm_i8") is not None else None
            qdp_tb = np.ascontiguousarray(q_tok_p3["q_dp_i8"], dtype=np.int8) if q_tok_p3.get("q_dp_i8") is not None else None
            cb_i8 = np.ascontiguousarray(q_tok_p3["cb_i8"], dtype=np.int8)
            c256 = np.ascontiguousarray(q_tok_p3["c256_f32"], dtype=np.float32)
            exp_l = np.ascontiguousarray(q_tok_p3["exp_prof_lut"], dtype=np.float32)
            phi_t = np.ascontiguousarray(q_tok_p3["phi_t_lut8"], dtype=np.float32)
            _DUAL_LIB.fsw3_tok_v2_traceback_batch_cpp(
                int(P), pq.ctypes.data, pt.ctypes.data, po.ctypes.data, pl.ctypes.data,
                q_offsets.ctypes.data, q_aa_flat.ctypes.data, q_3di_flat.ctypes.data,
                q_alpha_flat.ctypes.data, q_bias_flat.ctypes.data, pr_ptr,
                qz.ctypes.data, qph.ctypes.data, qtb.ctypes.data,
                t_offsets.ctypes.data, t_aa_flat.ctypes.data, t_3di_flat.ctypes.data,
                t_rvq_flat.ctypes.data, tb_ptr,
                tvq.ctypes.data, tpq.ctypes.data, ttb.ctypes.data,
                rvq_T.ctypes.data, b62_T.ctypes.data, m3d_c.ctypes.data,
                cb_i8.ctypes.data, c256.ctypes.data, exp_l.ctypes.data, phi_t.ctypes.data,
                float(go), float(ge), float(fs), float(stop_pen),
                float(q_tok_p3["w_tok"]), float(q_tok_p3["kappa_over_denom"]), float(q_tok_p3["psi_tok"]),
                int(q_stride), out_tb.ctypes.data,
                qdm_tb.ctypes.data if qdm_tb is not None else 0,
                qdp_tb.ctypes.data if qdp_tb is not None else 0,
            )
            return out_tb
        if return_hsp_counts and hasattr(_DUAL_LIB, "fsw3_v2_traceback_batch_hsp_sym_cpp"):
            out_hc = np.ones(P, dtype=np.float32)
            qdm_h = (
                np.ascontiguousarray(q_tok_p3["q_dm_i8"], dtype=np.int8)
                if (q_tok_p3 is not None and q_tok_p3.get("q_dm_i8") is not None) else None
            )
            qdp_h = (
                np.ascontiguousarray(q_tok_p3["q_dp_i8"], dtype=np.int8)
                if (q_tok_p3 is not None and q_tok_p3.get("q_dp_i8") is not None) else None
            )
            _DUAL_LIB.fsw3_v2_traceback_batch_hsp_sym_cpp(
                int(P), pq.ctypes.data, pt.ctypes.data, po.ctypes.data, pl.ctypes.data,
                q_offsets.ctypes.data, q_aa_flat.ctypes.data, q_3di_flat.ctypes.data,
                q_alpha_flat.ctypes.data, q_bias_flat.ctypes.data,
                t_offsets.ctypes.data, t_aa_flat.ctypes.data, t_3di_flat.ctypes.data,
                t_rvq_flat.ctypes.data, tb_ptr,
                rvq_T.ctypes.data, b62_T.ctypes.data, m3d_c.ctypes.data,
                float(go), float(ge), float(fs), float(stop_pen), int(q_stride),
                pr_ptr, out_tb.ctypes.data, out_hc.ctypes.data,
                qdm_h.ctypes.data if (qdm_h is not None and qdp_h is not None) else 0,
                qdp_h.ctypes.data if (qdm_h is not None and qdp_h is not None) else 0,
            )
            return out_tb, out_hc
        if return_hsp_counts and hasattr(_DUAL_LIB, "fsw3_v2_traceback_batch_hsp_cpp"):
            out_hc = np.ones(P, dtype=np.float32)
            _DUAL_LIB.fsw3_v2_traceback_batch_hsp_cpp(
                int(P), pq.ctypes.data, pt.ctypes.data, po.ctypes.data, pl.ctypes.data,
                q_offsets.ctypes.data, q_aa_flat.ctypes.data, q_3di_flat.ctypes.data,
                q_alpha_flat.ctypes.data, q_bias_flat.ctypes.data,
                t_offsets.ctypes.data, t_aa_flat.ctypes.data, t_3di_flat.ctypes.data,
                t_rvq_flat.ctypes.data, tb_ptr,
                rvq_T.ctypes.data, b62_T.ctypes.data, m3d_c.ctypes.data,
                float(go), float(ge), float(fs), float(stop_pen), int(q_stride),
                pr_ptr, out_tb.ctypes.data, out_hc.ctypes.data,
            )
            return out_tb, out_hc
        if not return_hsp_counts:
            _DUAL_LIB.fsw3_v2_traceback_batch_cpp(
                int(P), pq.ctypes.data, pt.ctypes.data, po.ctypes.data, pl.ctypes.data,
                q_offsets.ctypes.data, q_aa_flat.ctypes.data, q_3di_flat.ctypes.data,
                q_alpha_flat.ctypes.data, q_bias_flat.ctypes.data,
                t_offsets.ctypes.data, t_aa_flat.ctypes.data, t_3di_flat.ctypes.data,
                t_rvq_flat.ctypes.data, tb_ptr,
                rvq_T.ctypes.data, b62_T.ctypes.data, m3d_c.ctypes.data,
                float(go), float(ge), float(fs), float(stop_pen), int(q_stride),
                pr_ptr, out_tb.ctypes.data,
            )
            return out_tb
    tb_arr = t_bias_flat if (t_bias_flat is not None and len(t_bias_flat) == len(t_3di_flat)) else np.empty(0, dtype=np.uint8)
    pr_arr = q_3di_prof_flat if q_3di_prof_flat is not None else _EMPTY_PROF
    if return_hsp_counts:
        return fsw3_traceback_batch_hsp_numba(
            pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
            q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
            t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, tb_arr, rvq_cb, b62, m3di,
            go, ge, fs, stop_pen, int(q_stride), pr_arr, _ACTIVE_RVQ_CONF_LUT,
        )
    return fsw3_traceback_batch_numba(
        pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
        q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
        t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, tb_arr, rvq_cb, b62, m3di,
        go, ge, fs, stop_pen, int(q_stride), pr_arr, _ACTIVE_RVQ_CONF_LUT,
    )


def _direction_batches(order, pl, lt, budget):
    # Each direction word covers six rows of a lane. The strip spans
    # 192 positions and may start with up to five neutral positions.
    # Charge the entire 8 float2 boundary and one word per lane and strip.
    q, t = pl[order].astype(np.int64), lt[order]
    if np.any((q + 192) * t > np.iinfo(np.int32).max):
        return None
    size = t * (64 + 128 * ((q + 5 + 191) // 192))
    if size.max(initial=0) > budget:
        return None
    # Queue order is already decreasing in cell count. One unusually
    # long job must not reserve its slot for the lifetime of the tail.
    # Each prefix reuses the arena in stream order and owns one slot
    # per matrix, including the shorter prefix at the end of the queue.
    prefix = np.empty(len(size)+1, np.int64)
    prefix[0] = 0
    np.cumsum(size, out=prefix[1:])
    batches = []
    offsets = []
    used = start = peak = 0
    while start < len(order):
        end = int(np.searchsorted(prefix, prefix[start] + budget, side='right')) - 1
        local = prefix[start:end+1] - prefix[start]
        batches.append((start, end, used, (end-start+7)//8))
        offsets.append(local)
        peak = max(peak, int(local[-1]))
        start = end
        used += len(local)
    return np.concatenate(offsets), peak, batches


def _trace_plan(order, pl, lt, workers, use_cta, s_chk_strips, step):
    # One first-wave pair per active worker; the entire tail fits every slot so workers drain it safely.
    q, t = pl[order].astype(np.int64), lt[order]
    limit = np.iinfo(np.int32).max
    if len(order) > limit or q.max() > limit - 31 or t.max() > limit - 1023:
        raise OverflowError("CUDA traceback requires 32-bit task and strip indices")
    span = 1024 if use_cta else s_chk_strips * 32
    tape = span if use_cta else np.minimum(span, ((t + 63) // 64) * 64)
    checks = np.maximum(0, (t - 1) // span)
    rows = checks + (0 if use_cta else 1)
    size = np.where((q >= step) & (t > 0), q * (tape + 8 * rows), 0)
    active = min(workers, len(order))
    if active < len(order):
        cut = len(order) - active
        pivot = np.partition(size, cut)[cut]
        first = size > pivot
        first[np.flatnonzero(size == pivot)[:active - int(first.sum())]] = True
        order = np.concatenate((order[first], order[~first]))
        size = size[first]
    starts = np.empty(active + 1, dtype=np.int64)
    starts[0] = 0
    np.cumsum(size, out=starts[1:])
    if np.any(starts[1:] < starts[:-1]):
        raise OverflowError("CUDA traceback scratch size overflow")
    return order, starts


def _reuse_walk(records, result, rows):
    # Same fields and bit layout as the unit-step Walk kernel: two
    # 12-bit gap counts, a split 13-bit diagonal count, identities,
    # gap openings and two 12-bit end coordinates.
    end, a, b = records[rows].view(np.uint32).T
    vertical, horizontal = a & 4095, (a >> 12) & 4095
    count = (a >> 24) + ((b & 31) << 8)
    qi, ti = end >> 12, end & 4095
    shift = (count > 0).astype(np.uint32)
    result[rows, 0] = qi + shift - vertical - count
    result[rows, 1] = qi
    result[rows, 2] = ti + shift - horizontal - count
    result[rows, 3] = ti
    result[rows, 4] = count + vertical + horizontal
    result[rows, 5] = (b >> 5) & 8191
    result[rows, 6] = count - result[rows, 5]
    result[rows, 7] = b >> 18
    result[rows, 8] = 0


def fsw3_traceback_batch_cuda(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_gpu: dict, t_gpu: dict, t_offsets_cpu: np.ndarray, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, use_jnt: bool, q_stride: int = 3,
    witness: np.ndarray | None = None,
    return_hsp_counts: bool = False,
):
    import math
    P = len(pair_q_idx)
    if P == 0:
        z = np.zeros((0, 9), dtype=np.int32)
        return (z, np.ones(0, dtype=np.float32)) if return_hsp_counts else z
    if return_hsp_counts:
        return _trace_rows_cuda(pair_q_idx, pair_t_idx, pair_q_off, pair_q_len, q_gpu, t_gpu,
                                t_offsets_cpu, rvq_cb, b62, m3di, go, ge, fs, stop_pen, use_jnt, q_stride,
                                return_hsp_counts=True)
    if witness is not None:
        if not (q_stride == 1 and use_jnt and witness.shape == (P, 3) and witness.dtype == np.int32):
            raise ValueError('Unexpected path summary')
        result = np.empty((P, 9), np.int32)
        covered = witness[:, 0] >= 0
        _reuse_walk(witness, result, np.flatnonzero(covered))
        missing = np.flatnonzero(~covered)
        if len(missing):
            leftover = (np.asarray(a)[missing] for a in (pair_q_idx, pair_t_idx, pair_q_off, pair_q_len))
            result[missing] = _trace_rows_cuda(
                *leftover, q_gpu, t_gpu, t_offsets_cpu, rvq_cb, b62, m3di,
                go, ge, fs, stop_pen, use_jnt, q_stride,
            )
        return result
    return _trace_rows_cuda(pair_q_idx, pair_t_idx, pair_q_off, pair_q_len, q_gpu, t_gpu,
                            t_offsets_cpu, rvq_cb, b62, m3di, go, ge, fs, stop_pen, use_jnt, q_stride)


def _hsp_waves(fields, target_lengths, query, target, result, adjustment, penalties, step, cursor):
    """Issue checkpoint strips and reduce ordered HSP records in separate queues.

    The trace and recorded substitution scores both include the full
    symmetric amino-acid profile. Very wide targets retain the original
    two-level checkpoint scan, including its floating-point order.
    """
    align = _CUDA_LIB.parallax_cuda_local_hsp
    capacity = _CUDA_LIB.parallax_cuda_hsp_workers
    ci, cp = ctypes.c_int, ctypes.c_void_p
    profile, _ = _evo_only_tok_ctx(query)
    pointers = (profile.q_dm_i8, profile.q_dp_i8) if profile is not None else (0, 0)
    if pointers[1] % np.dtype('i4').alignment:
        return np.zeros(len(fields[0]), dtype=bool)
    align.argtypes = ([ci]*2 + [cp]*10 + [ctypes.c_float]*4 + [ci, ctypes.c_int64]
                      + [cp]*7 + [ci, cp])
    align.restype = ci
    capacity.argtypes = [ci]
    capacity.restype = ci
    dev = query['q_aa'].device
    xp = backend(dev)
    stream = xp.cuda.current_stream(dev).cuda_stream
    cache, sm_count = _get_cuda_l2_sm(dev.index)
    workers = sm_count * capacity(step)
    n = fields[3].astype(np.int64)
    m = target_lengths
    width = 4 * 32
    work = n*8*((m-1)//width) + (n+31)*width
    budget = 4 * cache
    keep = (m > 0) & (m <= 4096) & (n >= step) & (work <= budget) & (n*m <= np.iinfo(np.int32).max) & (workers > 0)
    ids = np.flatnonzero(keep)
    if not len(ids):
        return keep
    ids = ids[np.argsort(-work[ids], kind='stable')]
    exponent = np.frexp(work[ids])[1]
    groups = np.r_[0, np.flatnonzero(np.diff(exponent))+1, len(ids)]
    count = np.minimum(n[ids], m[ids])
    high = int(count.max())
    grid = xp.empty(44 * (20*20+20) + high, dtype=xp.float64, device=dev)
    sums = np.r_[np.int64(0), np.cumsum(((count*10+15)//16)*16, dtype=np.int64)]
    arena = xp.empty(min(budget, workers*int(work[ids[0]])), dtype=xp.uint8, device=dev)
    data = xp.empty(min(cache, int(sums[-1])), dtype=xp.uint8, device=dev)
    for left, right in zip(groups[:-1], groups[1:]):
        slot = int(work[ids[left]])
        active = min(workers, arena.numel() // slot)
        while left < right:
            end = min(right, int(np.searchsorted(sums, sums[left]+data.numel(), side='right')-1))
            if end <= left:
                raise RuntimeError('HSP record does not fit in the packed workspace')
            take = ids[left:end]
            queue = to_device(np.stack([x[take] for x in fields], axis=1), dev, non_blocking=True)
            start = to_device(sums[left:end+1]-sums[left], dev, non_blocking=True)
            meta = xp.empty((len(take),2), dtype=xp.int32, device=dev)
            rows = xp.empty((len(take),9), dtype=xp.int32, device=dev)
            weights = xp.empty(len(take), dtype=xp.float32, device=dev)
            rc = align(
                len(take), step, queue.data_ptr(), start.data_ptr(),
                query['s_offsets'].data_ptr(), query['q_aa'].data_ptr(), *pointers,
                *(target[k].data_ptr() for k in ('t_offsets','t_aa','t_3di','t_rvq')),
                *penalties, min(active, len(take)), slot, arena.data_ptr(), cursor.data_ptr(),
                rows.data_ptr(), data.data_ptr(), meta.data_ptr(), weights.data_ptr(), grid.data_ptr(), high, stream,
            )
            if rc:
                raise RuntimeError(f'CUDA packed HSP walk failed ({rc})')
            high = 0
            result[take] = to_host(rows)
            adjustment[take] = to_host(weights)
            left = end
    if (result[ids,4] < 0).any():
        raise RuntimeError('Invalid packed HSP interval')
    return keep


def _trace_rows_cuda(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_gpu: dict, t_gpu: dict, t_offsets_cpu: np.ndarray, rvq_cb, b62, m3di,
    go, ge, fs, stop_pen, use_jnt: bool, q_stride: int = 3,
    return_hsp_counts: bool = False,
):
    import math
    P = len(pair_q_idx)
    dev = q_gpu["q_aa"].device
    xp = backend(dev)
    dev_idx = dev.index if dev.index is not None else xp.cuda.current_device()
    xp.cuda.set_device(dev_idx)
    xp.cuda.empty_cache()
    _ensure_cuda_tables(rvq_cb, b62, m3di, device=dev)
    _, sm_count = _get_cuda_l2_sm(dev_idx)
    cursor = _get_cuda_cursor(dev_idx, dev)

    pq_np = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
    pt_np = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
    po_np = np.ascontiguousarray(pair_q_off, dtype=np.int32)
    pl_np = np.ascontiguousarray(pair_q_len, dtype=np.int32)
    lt_np = (t_offsets_cpu[pt_np + 1] - t_offsets_cpu[pt_np]).astype(np.int64)
    cells = pl_np.astype(np.int64) * lt_np

    out_tb = np.zeros((P, 9), dtype=np.int32)
    out_hc = np.ones(P, dtype=np.float32) if return_hsp_counts else None
    tb_ptr = t_gpu["t_bias"].data_ptr() if (t_gpu["t_bias"] is not None and t_gpu["t_bias"].numel() > 0) else 0
    qp_t = q_gpu.get("q_3di_prof")
    qp_ptr = qp_t.data_ptr() if (qp_t is not None and qp_t.numel() > 0) else 0
    free_b, _ = xp.cuda.mem_get_info(dev_idx)
    budget_b = min(free_b // 4, 4 * _get_cuda_l2_sm(dev_idx)[0])

    if not (go >= ge):
        raise ValueError(f"CUDA affine gap scan requires go >= ge (got ({go},{ge}))")
    if (return_hsp_counts and not use_jnt and q_stride in (1, 3) and ge >= 0 and fs >= 0
            and stop_pen <= 0 and hasattr(_CUDA_LIB, 'parallax_cuda_local_hsp')):
        fields = pq_np, pt_np, po_np, pl_np
        done = _hsp_waves(fields, lt_np, q_gpu, t_gpu, out_tb, out_hc,
                          (go, ge, fs, stop_pen), q_stride, cursor)
        if np.any(done):
            if not done.all():
                out_tb[~done], out_hc[~done] = _trace_rows_cuda(
                    *(x[~done] for x in fields), q_gpu, t_gpu, t_offsets_cpu, rvq_cb, b62,
                    m3di, go, ge, fs, stop_pen, use_jnt, q_stride, return_hsp_counts=True,
                )
            return out_tb, out_hc
    _qz_tr = q_gpu.get('q_z_i8')
    _qz_tr_ok = _qz_tr is not None and (isinstance(_qz_tr, np.ndarray) or not (_qz_tr.data_ptr() % 16))
    if (not return_hsp_counts and q_stride in (1, 3) and ge >= 0 and fs >= 0
            and stop_pen <= 0 and qp_ptr and qp_ptr % 4 == 0 and hasattr(_CUDA_LIB, 'parallax_cuda_packet_score')
            and q_gpu.get('q_dm_i8') is not None and q_gpu.get('q_dp_i8') is not None
            and q_gpu['q_dm_i8'].numel() and q_gpu['q_dp_i8'].numel()
            and not (q_gpu['q_dm_i8'].data_ptr() % 4 or q_gpu['q_dp_i8'].data_ptr() % 4)
            and q_gpu.get('_tok_meta') is not None
            and t_gpu.get('t_p3_vq') is not None and t_gpu.get('t_tok_pq4') is not None
            and t_gpu.get('t_tok_bias') is not None
            and _qz_tr_ok and not (q_gpu['_tok_cb_i8'].data_ptr() % 16)):
        capacity = min(_CUDA_LIB.parallax_cuda_packet_capacity(q_stride, int(w), 1) for w in (False, True))
        if capacity:
            fits = (pl_np <= (1 if q_stride == 1 else 2)*4095) & (pl_np+lt_np <= 65535)
            placed = np.flatnonzero(fits)
            if len(placed):
                fields = pq_np, pt_np, po_np, pl_np
                budget, _ = _get_cuda_l2_sm(dev_idx)
                bank = q_gpu if use_jnt else dict(q_gpu, q_alpha=xp.zeros_like(q_gpu['q_alpha']))
                out_tb[placed] = _packet_scores(
                    tuple(x[placed] for x in fields), bank, t_gpu, None, t_offsets_cpu,
                    (go, ge, fs, stop_pen, go, ge, fs), q_stride, False, budget,
                    capacity*sm_count, cursor, tb_ptr, trace=True,
                )
                if not fits.all():
                    out_tb[~fits] = _trace_rows_cuda(
                        *(x[~fits] for x in fields), q_gpu, t_gpu, t_offsets_cpu, rvq_cb, b62,
                        m3di, go, ge, fs, stop_pen, use_jnt, q_stride,
                    )
                return out_tb
    cta_mask = lt_np > 4096
    walk = getattr(_CUDA_LIB, "parallax_cuda_fsw3_walk", None)
    # A unit-step local path fits the two-word summary if both spans are at
    # most 4096. Other lengths and translated inputs retain the same tiled
    # pointer walk. Both walk the exact tie-broken path, not a score proxy.
    eligible = (not return_hsp_counts and walk is not None and q_stride == 1 and ge >= 0 and stop_pen <= 0 and qp_ptr % 4 == 0)
    compact = (pl_np <= 4096) & ~cta_mask if eligible else np.zeros(P, dtype=bool)
    with _TokV2WaveRunner(q_gpu, t_gpu, dev, bool(use_jnt)) as tok_run:
      if tok_run.active:
          budget_b = min(budget_b, 256 * 1024 * 1024)
      st_ptr = xp.cuda.current_stream(dev).cuda_stream
      for use_walk, use_cta, subset in ((True, False, compact), (False, False, ~compact & ~cta_mask), (False, True, cta_mask)):
          idx_sub = np.flatnonzero(subset)
          Ps = len(idx_sub)
          if Ps == 0:
              continue
          order = (idx_sub[xp.argsort(to_device(cells[idx_sub], dev), descending=True, stable=True).cpu().numpy()]
                   if (xp.cuda is not driver and Ps >= 65536)
                   else idx_sub[np.argsort(-cells[idx_sub], kind="mergesort")])
          max_lq = max(16, int(pl_np[order].max()) + 4)
          max_lt = max(1, int(lt_np[order].max()))

          if use_walk:
              max_lq = max_lt
              s_chk_strips = max_ckpts = 0
              work_bytes = 24 * max_lt
              n_blocks = max(1, min(sm_count * 4, budget_b // (8 * work_bytes), (Ps + 7) // 8))
          elif use_cta:
              s_chk_strips = 32
              max_ckpts = max(1, (max_lt - 1) // 1024)
              per_blk_b = max_lq * (max_ckpts * 8 + 1024)
              n_blocks = max(1, min(sm_count * 2, Ps, budget_b // max(1, per_blk_b)))
          else:
              s_chk_strips = max(8, int(math.ceil(math.sqrt(max_lt * 8.0) / 32.0)))
              s_one = min(32, max(s_chk_strips, (min(max_lt, 1024) + 31) // 32))
              if s_one > s_chk_strips:
                  _s_chk_try = s_one * 32
                  _mc_try = max(1, (max_lt - 1) // _s_chk_try)
                  _pw_try = max_lq * (8 + _mc_try * 8 + _s_chk_try)
                  if budget_b // max(1, _pw_try * 8) >= sm_count * 4:
                      s_chk_strips = s_one
              s_chk = s_chk_strips * 32
              max_ckpts = max(1, (max_lt - 1) // s_chk)
              per_warp_b = max_lq * (8 + max_ckpts * 8 + s_chk)
              max_blocks = max(1, budget_b // max(1, per_warp_b * 8))
              n_blocks = max(1, min(sm_count * 4, max_blocks, (Ps + 7) // 8))

          workers = n_blocks if use_cta else n_blocks * 8
          intervals = getattr(_CUDA_LIB, "parallax_cuda_fsw3_traceback_intervals", None)
          if tok_run.active:
              w_perm, waves = tok_run.prioritize(pq_np[order], po_np[order], pl_np[order], sm_count, use_cta)
              q_gpu = tok_run.q_gpu
              qp_ptr = q_gpu['q_3di_prof'].data_ptr()
              w_order = order[w_perm] if w_perm is not None else order
              if use_walk:
                  scratch = xp.empty(workers * work_bytes, dtype=xp.uint8, device=dev)
                  pq_g = to_device(pq_np[w_order], dev, non_blocking=True)
                  pt_g = to_device(pt_np[w_order], dev, non_blocking=True)
                  po_g = to_device(po_np[w_order], dev, non_blocking=True)
                  pl_g = to_device(pl_np[w_order], dev, non_blocking=True)
                  out_g = xp.empty((Ps, 9), dtype=xp.int32, device=dev)
                  for p0, p1, base_qp, wave_res in waves:
                      ctx = tok_run.prepare_wave(base_qp, wave_res, st_ptr, 4)
                      nw = p1 - p0
                      nb_w = min(n_blocks, max(1, (nw + 7) // 8))
                      rc = walk(
                          int(nw),
                          pq_g[p0:].data_ptr(), pt_g[p0:].data_ptr(), po_g[p0:].data_ptr(), pl_g[p0:].data_ptr(),
                          q_gpu["s_offsets"].data_ptr(), q_gpu["q_aa"].data_ptr(), q_gpu["q_3di"].data_ptr(),
                          q_gpu["q_alpha"].data_ptr(), q_gpu["q_bias"].data_ptr(),
                          t_gpu["t_offsets"].data_ptr(), t_gpu["t_aa"].data_ptr(), t_gpu["t_3di"].data_ptr(),
                          t_gpu["t_rvq"].data_ptr(), tb_ptr,
                          scratch.data_ptr(), 0, 0,
                          int(max_lq), 0, 0, int(nb_w),
                          cursor.data_ptr(), 0,
                          float(go), float(ge), float(fs), float(stop_pen),
                          1 if use_jnt else 0, int(q_stride), qp_ptr, out_g[p0:].data_ptr(),
                          st_ptr, ctypes.byref(ctx),
                      )
                      if rc != 0:
                          raise RuntimeError(f"CUDA traceback walk launch failed with error {rc}")
                  host = to_host(out_g)
                  del scratch, pq_g, pt_g, po_g, pl_g, out_g
                  if (host[:, 4] < 0).any():
                      raise RuntimeError("CUDA traceback scratch size mismatch")
                  out_tb[w_order] = host
              else:
                  for p0, p1, base_qp, wave_res in waves:
                      sub_ord = w_order[p0:p1]
                      nw = len(sub_ord)
                      nb_w = min(n_blocks, nw if use_cta else max(1, (nw + 7) // 8))
                      wrk_w = nb_w if use_cta else nb_w * 8
                      direction = None
                      if (q_stride == 3 and not use_cta and ge >= 0 and fs >= 0 and stop_pen <= 0
                              and base_qp is not None and hasattr(_CUDA_LIB, 'parallax_cuda_has_direction_tape')):
                          direction = _direction_batches(sub_ord, pl_np, lt_np, budget_b)
                      if direction is None:
                          strips = s_chk_strips
                          w_ord_p, starts = _trace_plan(sub_ord, pl_np, lt_np, wrk_w, use_cta, strips, 1 if q_stride == 1 else 3)
                          peak = int(starts[-1])
                          batches = [(0, nw, 0, nb_w)]
                      else:
                          strips, w_ord_p = 0, sub_ord
                          starts, peak, batches = direction
                      scratch = xp.empty(peak, dtype=xp.uint8, device=dev)
                      offsets = to_device(starts, dev, non_blocking=True)
                      pq_g = to_device(pq_np[w_ord_p], dev, non_blocking=True)
                      pt_g = to_device(pt_np[w_ord_p], dev, non_blocking=True)
                      po_g = to_device(po_np[w_ord_p], dev, non_blocking=True)
                      pl_g = to_device(pl_np[w_ord_p], dev, non_blocking=True)
                      out_g = xp.empty((nw, 9), dtype=xp.int32, device=dev)
                      ctx = tok_run.prepare_wave(base_qp, wave_res, st_ptr, 6 if direction is not None else 1)
                      for i, j, off, nb_w in batches:
                          rc = intervals(
                              int(j-i), pq_g[i:].data_ptr(), pt_g[i:].data_ptr(), po_g[i:].data_ptr(), pl_g[i:].data_ptr(),
                              q_gpu["s_offsets"].data_ptr(), q_gpu["q_aa"].data_ptr(), q_gpu["q_3di"].data_ptr(),
                              q_gpu["q_alpha"].data_ptr(), q_gpu["q_bias"].data_ptr(),
                              t_gpu["t_offsets"].data_ptr(), t_gpu["t_aa"].data_ptr(), t_gpu["t_3di"].data_ptr(),
                              t_gpu["t_rvq"].data_ptr(), tb_ptr,
                              0, 0, 0,
                              int(max_lq), int(strips), int(max_ckpts), int(nb_w),
                              cursor.data_ptr(), 1 if use_cta else 0,
                              float(go), float(ge), float(fs), float(stop_pen),
                              1 if use_jnt else 0, int(q_stride), qp_ptr, out_g[i:].data_ptr(),
                              scratch.data_ptr(), offsets[off:].data_ptr(), int(j-i if direction is not None else len(starts)-1), int(scratch.numel()),
                              st_ptr, ctypes.byref(ctx),
                          )
                          if rc != 0:
                              raise RuntimeError(f"CUDA traceback intervals launch failed with error {rc}")
                      host = to_host(out_g)
                      del scratch, offsets, pq_g, pt_g, po_g, pl_g, out_g
                      if (host[:, 4] < 0).any():
                          raise RuntimeError("CUDA traceback scratch size mismatch")
                      out_tb[w_ord_p] = host
              continue

          hc_g = None
          _evo_tb_ctx, _evo_tb_ptr = _evo_only_tok_ctx(q_gpu)
          if return_hsp_counts and hasattr(_CUDA_LIB, "parallax_cuda_fsw3_traceback_hsp_counts"):
              bnd_buf = (xp.empty(1, dtype=xp.float32, device=dev) if use_cta else
                         xp.empty((workers, max_lq, 2), dtype=xp.float32, device=dev))
              ckpt_buf = xp.empty((workers, max_ckpts, max_lq, 2), dtype=xp.float32, device=dev)
              bt_buf = xp.empty((workers, max_lq, s_chk_strips * 32), dtype=xp.uint8, device=dev)
              step_arena = xp.empty(workers * (((max_lq * 10 + 15) // 16) * 16), dtype=xp.uint8, device=dev)
              hc_g = xp.full((Ps,), 1.0, dtype=xp.float32, device=dev)
              buffers = (bnd_buf.data_ptr(), ckpt_buf.data_ptr(), bt_buf.data_ptr())
              extra = (step_arena.data_ptr(), hc_g.data_ptr(), st_ptr, _evo_tb_ptr)
              launch_trace = _CUDA_LIB.parallax_cuda_fsw3_traceback_hsp_counts
          elif use_walk:
              scratch = xp.empty(workers * work_bytes, dtype=xp.uint8, device=dev)
              offsets = None
              buffers = (scratch.data_ptr(), 0, 0)
              extra = (st_ptr, _evo_tb_ptr)
              launch_trace = walk
          elif intervals is not None:
              if (not use_cta) and s_chk_strips < 24 and max_lt > s_chk_strips * 32:
                  s_try = min(24, max(s_chk_strips, (min(max_lt, 768) + 31) // 32))
                  ord_try, st_try = _trace_plan(order, pl_np, lt_np, workers, False, s_try, 1 if q_stride == 1 else 3)
                  if int(st_try[-1]) <= budget_b:
                      s_chk_strips = s_try
                      max_ckpts = max(1, (max_lt - 1) // (s_chk_strips * 32))
                      order, starts = ord_try, st_try
                  else:
                      order, starts = _trace_plan(order, pl_np, lt_np, workers, False, s_chk_strips, 1 if q_stride == 1 else 3)
              else:
                  order, starts = _trace_plan(order, pl_np, lt_np, workers, use_cta, s_chk_strips, 1 if q_stride == 1 else 3)
              scratch = xp.empty(int(starts[-1]), dtype=xp.uint8, device=dev)
              offsets = to_device(starts, dev, non_blocking=True)
              buffers = (0, 0, 0)
              extra = (scratch.data_ptr(), offsets.data_ptr(), int(len(starts) - 1), int(scratch.numel()), st_ptr, _evo_tb_ptr)
              launch_trace = intervals
          else:
              bnd_buf = (xp.empty(1, dtype=xp.float32, device=dev) if use_cta else
                         xp.empty((workers, max_lq, 2), dtype=xp.float32, device=dev))
              ckpt_buf = xp.empty((workers, max_ckpts, max_lq, 2), dtype=xp.float32, device=dev)
              bt_buf = xp.empty((workers, max_lq, s_chk_strips * 32), dtype=xp.uint8, device=dev)
              buffers = (bnd_buf.data_ptr(), ckpt_buf.data_ptr(), bt_buf.data_ptr())
              extra = ()
              launch_trace = _default_stream_only(_CUDA_LIB.parallax_cuda_fsw3_traceback, dev)
          if xp.cuda is not driver and Ps >= 65536:
              ord_g = to_device(order, dev, dtype=xp.int64, non_blocking=True)
              pq_g = to_device(pq_np, dev, non_blocking=True).index_select(0, ord_g)
              pt_g = to_device(pt_np, dev, non_blocking=True).index_select(0, ord_g)
              po_g = to_device(po_np, dev, non_blocking=True).index_select(0, ord_g)
              pl_g = to_device(pl_np, dev, non_blocking=True).index_select(0, ord_g)
          else:
              ord_g = None
              pq_g = to_device(pq_np[order], dev, non_blocking=True)
              pt_g = to_device(pt_np[order], dev, non_blocking=True)
              po_g = to_device(po_np[order], dev, non_blocking=True)
              pl_g = to_device(pl_np[order], dev, non_blocking=True)
          out_g = xp.empty((Ps, 9), dtype=xp.int32, device=dev)
          rc = launch_trace(
              int(Ps), pq_g.data_ptr(), pt_g.data_ptr(), po_g.data_ptr(), pl_g.data_ptr(),
              q_gpu["s_offsets"].data_ptr(), q_gpu["q_aa"].data_ptr(), q_gpu["q_3di"].data_ptr(),
              q_gpu["q_alpha"].data_ptr(), q_gpu["q_bias"].data_ptr(),
              t_gpu["t_offsets"].data_ptr(), t_gpu["t_aa"].data_ptr(), t_gpu["t_3di"].data_ptr(),
              t_gpu["t_rvq"].data_ptr(), tb_ptr,
              *buffers,
              int(max_lq), int(s_chk_strips), int(max_ckpts), int(n_blocks),
              cursor.data_ptr(), 1 if use_cta else 0,
              float(go), float(ge), float(fs), float(stop_pen),
              1 if use_jnt else 0, int(q_stride), qp_ptr, out_g.data_ptr(), *extra,
          )
          if rc != 0:
              raise RuntimeError(f"CUDA traceback kernel launch failed with error {rc}")
          if ord_g is not None and Ps == P:
              if hc_g is None and (use_walk or intervals is not None):
                  if bool((out_g[:, 4] < 0).any().item()):
                      del scratch, offsets
                      raise RuntimeError("CUDA traceback scratch size mismatch")
                  del scratch, offsets
              else:
                  del bnd_buf, ckpt_buf, bt_buf
              out_uns = xp.empty((P, 9), dtype=xp.int32, device=dev)
              out_uns.scatter_(0, ord_g.unsqueeze(1).expand(-1, 9), out_g)
              out_tb = to_host(out_uns)
              if hc_g is not None:
                  hc_uns = xp.empty(P, dtype=xp.float32, device=dev)
                  hc_uns.scatter_(0, ord_g, hc_g)
                  out_hc = to_host(hc_uns)
                  del hc_g, hc_uns, step_arena
          else:
              host = to_host(out_g)
              if hc_g is None and (use_walk or intervals is not None):
                  del scratch, offsets
                  if (host[:, 4] < 0).any():
                      raise RuntimeError("CUDA traceback scratch size mismatch")
              else:
                  del bnd_buf, ckpt_buf, bt_buf
              out_tb[order] = host
              if hc_g is not None:
                  out_hc[order] = to_host(hc_g)
                  del hc_g, step_arena
    return (out_tb, out_hc) if return_hsp_counts else out_tb


def fsw3_trace_box_columns_batch_fast(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len, pair_t_off, pair_t_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat,
    rvq_cb, b62, m3di, go: float, ge: float, fs: float, stop_pen: float,
    q_stride: int = 1, q_3di_prof_flat=None,
    q_tok_p3: dict | None = None, t_tok_p3: dict | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None:
    """OpenMP C++ batch bounding-box column aligner with vectorized bounds validation."""
    pq = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
    pt = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
    pqo = np.ascontiguousarray(pair_q_off, dtype=np.int32)
    pql = np.ascontiguousarray(pair_q_len, dtype=np.int32)
    pto = np.ascontiguousarray(pair_t_off, dtype=np.int32)
    ptl = np.ascontiguousarray(pair_t_len, dtype=np.int32)
    P = int(len(pq))
    if not (len(pt) == P and len(pqo) == P and len(pql) == P and len(pto) == P and len(ptl) == P):
        raise ValueError("Box traceback pair arrays must all have equal length P.")
    if P == 0:
        z64 = np.zeros(1, dtype=np.int64)
        z32 = np.empty(0, dtype=np.int32)
        return z64, z32, z32, z32

    qo = np.ascontiguousarray(q_offsets, dtype=np.int64)
    ha_toff = t_offsets if (t_offsets.dtype == np.int64 and t_offsets.flags.c_contiguous) else np.ascontiguousarray(t_offsets, dtype=np.int64)
    n_q_seqs = int(len(qo)) - 1
    n_t_seqs = int(len(ha_toff)) - 1
    if n_q_seqs <= 0 or n_t_seqs <= 0:
        raise ValueError("Empty q_offsets or t_offsets in fsw3_trace_box_columns_batch_fast.")
    if np.any(pq < 0) or np.any(pq >= n_q_seqs) or np.any(pt < 0) or np.any(pt >= n_t_seqs):
        raise ValueError("Out-of-range query or target index in fsw3_trace_box_columns_batch_fast.")
    if np.any(pqo < 0) or np.any(pql < 0) or np.any(pto < 0) or np.any(ptl < 0):
        raise ValueError("Negative box offset or length in fsw3_trace_box_columns_batch_fast.")
    q_seq_lens = qo[pq + 1] - qo[pq]
    t_seq_lens = ha_toff[pt + 1] - ha_toff[pt]
    if np.any(pqo.astype(np.int64) + pql.astype(np.int64) > q_seq_lens):
        raise ValueError("Query bounding box exceeds query sequence bounds.")
    if np.any(pto.astype(np.int64) + ptl.astype(np.int64) > t_seq_lens):
        raise ValueError("Target bounding box exceeds target sequence bounds.")

    qa = np.ascontiguousarray(q_aa_flat, dtype=np.uint8)
    q3 = np.ascontiguousarray(q_3di_flat, dtype=np.uint8)
    qal = np.ascontiguousarray(q_alpha_flat, dtype=np.float32)
    qbi = np.ascontiguousarray(q_bias_flat, dtype=np.float32)
    ta = t_aa_flat if (t_aa_flat.dtype == np.uint8 and t_aa_flat.flags.c_contiguous) else np.ascontiguousarray(t_aa_flat, dtype=np.uint8)
    t3 = t_3di_flat if (t_3di_flat.dtype == np.uint8 and t_3di_flat.flags.c_contiguous) else np.ascontiguousarray(t_3di_flat, dtype=np.uint8)
    tr = t_rvq_flat if (t_rvq_flat.dtype == np.uint16 and t_rvq_flat.flags.c_contiguous) else np.ascontiguousarray(t_rvq_flat, dtype=np.uint16)
    if int(qo[-1]) > len(qa) or int(qo[-1]) > len(q3) or int(qo[-1]) > len(qal) or int(qo[-1]) > len(qbi):
        raise ValueError("q_offsets[-1] exceeds flat query buffer length.")
    if int(ha_toff[-1]) > len(ta) or int(ha_toff[-1]) > len(t3) or int(ha_toff[-1]) > len(tr):
        raise ValueError("t_offsets[-1] exceeds flat target buffer length.")

    if not (_HAS_CPP_TB and _DUAL_LIB is not None and hasattr(_DUAL_LIB, "fsw3_trace_box_columns_batch_cpp")):
        return None

    has_tb = (t_bias_flat is not None and len(t_bias_flat) == len(t3))
    tb_ptr = ctypes.c_void_p(0)
    tb_keep = None
    if has_tb:
        tb_keep = t_bias_flat if (t_bias_flat.dtype == np.uint8 and t_bias_flat.flags.c_contiguous) else np.ascontiguousarray(t_bias_flat, dtype=np.uint8)
        tb_ptr = ctypes.c_void_p(tb_keep.ctypes.data)

    rvq_T = np.ascontiguousarray(rvq_cb.reshape(64, 20).T, dtype=np.float32)
    b62_T = np.ascontiguousarray(b62[:20, :20].T, dtype=np.float32)
    m3di_c = np.ascontiguousarray(m3di[:20, :20], dtype=np.float32)
    qp_ptr = ctypes.c_void_p(0)
    qp_keep = None
    if q_3di_prof_flat is not None and len(q_3di_prof_flat) == len(qa):
        qp_keep = q_3di_prof_flat if (q_3di_prof_flat.dtype == np.int8 and q_3di_prof_flat.flags.c_contiguous) else np.ascontiguousarray(q_3di_prof_flat, dtype=np.int8)
        qp_ptr = ctypes.c_void_p(qp_keep.ctypes.data)

    caps = np.maximum(1, np.minimum(pql, ptl)).astype(np.int64)
    col_off = np.zeros(P + 1, dtype=np.int64)
    np.cumsum(caps, out=col_off[1:])
    tot_cap = int(col_off[-1])
    col_cnt = np.zeros(P, dtype=np.int32)
    out_qp = np.empty(tot_cap, dtype=np.int32)
    out_tp = np.empty(tot_cap, dtype=np.int32)

    if q_tok_p3 is not None and t_tok_p3 is not None and hasattr(_DUAL_LIB, "fsw3_tok_v2_trace_box_columns_batch_cpp") and (qp_keep is not None or q_tok_p3.get("q_dm_i8") is not None):
        tvq = np.ascontiguousarray(t_tok_p3["t_p3_vq"], dtype=np.uint8)
        tpq = np.ascontiguousarray(t_tok_p3["t_tok_pq4"].view(np.uint32), dtype=np.uint32)
        ttb = np.ascontiguousarray(t_tok_p3["t_tok_bias"], dtype=np.uint8)
        qz = np.ascontiguousarray(q_tok_p3["q_z_i8"], dtype=np.int8)
        qph = np.ascontiguousarray(q_tok_p3["q_phi_u8"], dtype=np.uint8)
        qtb = np.ascontiguousarray(q_tok_p3["q_tok_bias_u8"], dtype=np.uint8)
        cb_i8 = np.ascontiguousarray(q_tok_p3["cb_i8"], dtype=np.int8)
        c256 = np.ascontiguousarray(q_tok_p3["c256_f32"], dtype=np.float32)
        exp_l = np.ascontiguousarray(q_tok_p3["exp_prof_lut"], dtype=np.float32)
        phi_t = np.ascontiguousarray(q_tok_p3["phi_t_lut8"], dtype=np.float32)
        qdm_bx = np.ascontiguousarray(q_tok_p3["q_dm_i8"], dtype=np.int8) if q_tok_p3.get("q_dm_i8") is not None else None
        qdp_bx = np.ascontiguousarray(q_tok_p3["q_dp_i8"], dtype=np.int8) if q_tok_p3.get("q_dp_i8") is not None else None
        _DUAL_LIB.fsw3_tok_v2_trace_box_columns_batch_cpp(
            int(P),
            pq.ctypes.data, pt.ctypes.data, pqo.ctypes.data, pql.ctypes.data, pto.ctypes.data, ptl.ctypes.data,
            qo.ctypes.data, qa.ctypes.data, q3.ctypes.data, qal.ctypes.data, qbi.ctypes.data, qp_ptr,
            qz.ctypes.data, qph.ctypes.data, qtb.ctypes.data,
            ha_toff.ctypes.data, ta.ctypes.data, t3.ctypes.data, tr.ctypes.data, tb_ptr,
            tvq.ctypes.data, tpq.ctypes.data, ttb.ctypes.data,
            rvq_T.ctypes.data, b62_T.ctypes.data, m3di_c.ctypes.data,
            cb_i8.ctypes.data, c256.ctypes.data, exp_l.ctypes.data, phi_t.ctypes.data,
            float(go), float(ge), float(fs), float(stop_pen),
            float(q_tok_p3["w_tok"]), float(q_tok_p3["kappa_over_denom"]), float(q_tok_p3["psi_tok"]),
            int(q_stride),
            col_off.ctypes.data, col_cnt.ctypes.data, out_qp.ctypes.data, out_tp.ctypes.data,
            qdm_bx.ctypes.data if qdm_bx is not None else 0,
            qdp_bx.ctypes.data if qdp_bx is not None else 0,
        )
        return col_off, col_cnt, out_qp, out_tp
    _DUAL_LIB.fsw3_trace_box_columns_batch_cpp(
        int(P),
        pq.ctypes.data, pt.ctypes.data, pqo.ctypes.data, pql.ctypes.data, pto.ctypes.data, ptl.ctypes.data,
        qo.ctypes.data, qa.ctypes.data, q3.ctypes.data, qal.ctypes.data, qbi.ctypes.data,
        ha_toff.ctypes.data, ta.ctypes.data, t3.ctypes.data, tr.ctypes.data, tb_ptr,
        rvq_T.ctypes.data, b62_T.ctypes.data, m3di_c.ctypes.data,
        float(go), float(ge), float(fs), float(stop_pen),
        int(q_stride), qp_ptr,
        col_off.ctypes.data, col_cnt.ctypes.data, out_qp.ctypes.data, out_tp.ctypes.data,
    )
    return col_off, col_cnt, out_qp, out_tp


def fsw3_trace_alignment_batch_fast(
    pair_q_idx, pair_t_idx, pair_q_off, pair_q_len,
    q_offsets, q_aa_flat, q_3di_flat, q_alpha_flat, q_bias_flat,
    t_offsets, t_aa_flat, t_3di_flat, t_rvq_flat, t_bias_flat,
    rvq_cb, b62_mat, m3di_mat,
    go, ge, fs, stop_pen,
    q_stride: int = 3,
    q_3di_prof_flat: np.ndarray | None = None,
    q_tok_p3: dict | None = None,
    t_tok_p3: dict | None = None,
    masks: list[list[tuple[int, int, int, int]]] | None = None,
    want_strings: bool = True,
    want_mgf: bool = False,
    aln_cap_hint: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray | None, list[tuple[str, str, np.ndarray]] | None]:
    """Unified native C++ OpenMP exact alignment string + Waterman-Eggert multi-HSP traceback.

    Calls `fsw3_trace_alignment_batch_cpp` (the exact same `_fsw3_tb_forward_range_impl`
    recurrence and state machine as primary traceback), guaranteeing 100% column-projection
    invariance and native OpenMP speed across plain 3Di, `tok_v2`, and `sym_pp`.
    """
    pq = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
    pt = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
    pqo = np.ascontiguousarray(pair_q_off, dtype=np.int32)
    pql = np.ascontiguousarray(pair_q_len, dtype=np.int32)
    P = int(len(pq))
    if P == 0:
        return (
            np.empty((0, 9), dtype=np.int32),
            np.empty(0, dtype=np.float32),
            np.empty(0, dtype=np.float32) if want_mgf else None,
            [] if want_strings else None,
        )
    if _DUAL_LIB is None or not hasattr(_DUAL_LIB, "fsw3_trace_alignment_batch_cpp"):
        raise RuntimeError(
            "fsw3_trace_alignment_batch_cpp not available in libparallax_fast (ABI v26 required). "
            "Run `parallax build-native` to compile the native library."
        )

    qo = np.ascontiguousarray(q_offsets, dtype=np.int64)
    qa = np.ascontiguousarray(q_aa_flat, dtype=np.uint8)
    q3 = np.ascontiguousarray(q_3di_flat, dtype=np.uint8)
    qal = np.ascontiguousarray(q_alpha_flat, dtype=np.float32)
    qbi = np.ascontiguousarray(q_bias_flat, dtype=np.float32)
    to = np.ascontiguousarray(t_offsets, dtype=np.int64)
    ta = np.ascontiguousarray(t_aa_flat, dtype=np.uint8)
    t3 = np.ascontiguousarray(t_3di_flat, dtype=np.uint8)
    tr = np.ascontiguousarray(t_rvq_flat, dtype=np.uint16)
    tb = np.ascontiguousarray(t_bias_flat, dtype=np.uint8) if t_bias_flat is not None else None
    tb_ptr = tb.ctypes.data if tb is not None else 0

    qp_keep = np.ascontiguousarray(q_3di_prof_flat, dtype=np.int8) if q_3di_prof_flat is not None else None
    qp_ptr = qp_keep.ctypes.data if qp_keep is not None else 0

    rvq_T = np.ascontiguousarray(rvq_cb.reshape(64, 20).T, dtype=np.float32)
    b62_T = np.ascontiguousarray(b62_mat[:20, :20].T, dtype=np.float32)
    m3di_c = np.ascontiguousarray(m3di_mat[:20, :20], dtype=np.float32)

    use_tok = (
        q_tok_p3 is not None and t_tok_p3 is not None
        and q_tok_p3.get("q_z_i8") is not None
        and t_tok_p3.get("t_p3_vq") is not None
        and (qp_keep is not None or q_tok_p3.get("q_dm_i8") is not None)
    )
    if use_tok:
        qz = np.ascontiguousarray(q_tok_p3["q_z_i8"], dtype=np.int8)
        qph = np.ascontiguousarray(q_tok_p3["q_phi_u8"], dtype=np.uint8)
        qtb = np.ascontiguousarray(q_tok_p3["q_tok_bias_u8"], dtype=np.uint8)
        tvq = np.ascontiguousarray(t_tok_p3["t_p3_vq"], dtype=np.uint8)
        tpq = np.ascontiguousarray(t_tok_p3["t_tok_pq4"].view(np.uint32), dtype=np.uint32)
        ttb = np.ascontiguousarray(t_tok_p3["t_tok_bias"], dtype=np.uint8)
        cb_i8 = np.ascontiguousarray(q_tok_p3["cb_i8"], dtype=np.int8)
        c256 = np.ascontiguousarray(q_tok_p3["c256_f32"], dtype=np.float32)
        exp_l = np.ascontiguousarray(q_tok_p3["exp_prof_lut"], dtype=np.float32)
        phi_t = np.ascontiguousarray(q_tok_p3["phi_t_lut8"], dtype=np.float32)
        w_tok = float(q_tok_p3["w_tok"])
        kappa_od = float(q_tok_p3["kappa_over_denom"])
        psi_tok = float(q_tok_p3["psi_tok"])
    else:
        qz = qph = qtb = tvq = tpq = ttb = cb_i8 = c256 = exp_l = phi_t = None
        w_tok = kappa_od = psi_tok = 0.0

    qdm = np.ascontiguousarray(q_tok_p3["q_dm_i8"], dtype=np.int8) if (q_tok_p3 is not None and q_tok_p3.get("q_dm_i8") is not None) else None
    qdp = np.ascontiguousarray(q_tok_p3["q_dp_i8"], dtype=np.int8) if (q_tok_p3 is not None and q_tok_p3.get("q_dp_i8") is not None) else None

    if masks is not None:
        m_off = np.zeros(P + 1, dtype=np.int32)
        mq0_l, mq1_l, mt0_l, mt1_l = [], [], [], []
        for k_i in range(P):
            ml = masks[k_i] if k_i < len(masks) else ()
            for (q0, q1, t0, t1) in ml:
                mq0_l.append(int(q0)); mq1_l.append(int(q1))
                mt0_l.append(int(t0)); mt1_l.append(int(t1))
            m_off[k_i + 1] = len(mq0_l)
        if len(mq0_l) > 0:
            mq0_a = np.asarray(mq0_l, dtype=np.int32)
            mq1_a = np.asarray(mq1_l, dtype=np.int32)
            mt0_a = np.asarray(mt0_l, dtype=np.int32)
            mt1_a = np.asarray(mt1_l, dtype=np.int32)
        else:
            m_off = mq0_a = mq1_a = mt0_a = mt1_a = None
    else:
        m_off = mq0_a = mq1_a = mt0_a = mt1_a = None

    qs_step = 1 if int(q_stride) == 1 else 3
    out_tb = np.zeros((P, 9), dtype=np.int32)
    out_score = np.zeros(P, dtype=np.float32)
    out_mgf = np.ones(P, dtype=np.float32) if want_mgf else None

    def _run_once(caps: np.ndarray | None):
        if want_strings and caps is not None:
            aln_off = np.zeros(P + 1, dtype=np.int64)
            np.cumsum(caps.astype(np.int64), out=aln_off[1:])
            tot_c = int(aln_off[-1])
            out_len = np.zeros(P, dtype=np.int32)
            out_q = np.empty(max(1, tot_c), dtype=np.uint8)
            out_t = np.empty(max(1, tot_c), dtype=np.uint8)
            out_op = np.empty(max(1, tot_c), dtype=np.uint8)
        else:
            aln_off = out_len = out_q = out_t = out_op = None
        _DUAL_LIB.fsw3_trace_alignment_batch_cpp(
            int(P),
            pq.ctypes.data, pt.ctypes.data, pqo.ctypes.data, pql.ctypes.data,
            qo.ctypes.data, qa.ctypes.data, q3.ctypes.data, qal.ctypes.data, qbi.ctypes.data, qp_ptr,
            qz.ctypes.data if qz is not None else 0,
            qph.ctypes.data if qph is not None else 0,
            qtb.ctypes.data if qtb is not None else 0,
            to.ctypes.data, ta.ctypes.data, t3.ctypes.data, tr.ctypes.data, tb_ptr,
            tvq.ctypes.data if tvq is not None else 0,
            tpq.ctypes.data if tpq is not None else 0,
            ttb.ctypes.data if ttb is not None else 0,
            rvq_T.ctypes.data, b62_T.ctypes.data, m3di_c.ctypes.data,
            cb_i8.ctypes.data if cb_i8 is not None else 0,
            c256.ctypes.data if c256 is not None else 0,
            exp_l.ctypes.data if exp_l is not None else 0,
            phi_t.ctypes.data if phi_t is not None else 0,
            float(go), float(ge), float(fs), float(stop_pen),
            w_tok, kappa_od, psi_tok,
            int(q_stride),
            qdm.ctypes.data if qdm is not None else 0,
            qdp.ctypes.data if qdp is not None else 0,
            m_off.ctypes.data if m_off is not None else 0,
            mq0_a.ctypes.data if mq0_a is not None else 0,
            mq1_a.ctypes.data if mq1_a is not None else 0,
            mt0_a.ctypes.data if mt0_a is not None else 0,
            mt1_a.ctypes.data if mt1_a is not None else 0,
            out_tb.ctypes.data,
            out_score.ctypes.data,
            out_mgf.ctypes.data if out_mgf is not None else 0,
            aln_off.ctypes.data if aln_off is not None else 0,
            out_len.ctypes.data if out_len is not None else 0,
            out_q.ctypes.data if out_q is not None else 0,
            out_t.ctypes.data if out_t is not None else 0,
            out_op.ctypes.data if out_op is not None else 0,
        )
        return aln_off, out_len, out_q, out_t, out_op

    if not want_strings:
        _run_once(None)
        return out_tb, out_score, out_mgf, None

    if aln_cap_hint is not None and len(aln_cap_hint) == P:
        caps = np.maximum(1, np.asarray(aln_cap_hint, dtype=np.int64))
    else:
        t_lens = np.maximum(1, to[pt + 1] - to[pt])
        caps = np.maximum(1, (pql.astype(np.int64) // qs_step) + t_lens + 8)
    aln_off, out_len, out_q, out_t, out_op = _run_once(caps)
    if np.any(out_len > caps):
        caps = np.maximum(caps, out_len.astype(np.int64) + 8)
        aln_off, out_len, out_q, out_t, out_op = _run_once(caps)

    aln_list: list[tuple[str, str, np.ndarray]] = []
    for k_i in range(P):
        al = int(out_len[k_i])
        if al <= 0:
            aln_list.append(("", "", np.empty(0, dtype=np.uint8)))
        else:
            o0 = int(aln_off[k_i])
            q_s = out_q[o0 : o0 + al].tobytes().decode("ascii")
            t_s = out_t[o0 : o0 + al].tobytes().decode("ascii")
            op_a = out_op[o0 : o0 + al].copy()
            aln_list.append((q_s, t_s, op_a))
    return out_tb, out_score, out_mgf, aln_list


class _ProfileColumns(NamedTuple):
    offsets: np.ndarray
    columns: tuple


def _pack_profile(fn, pt, off, gpu_counts, q, t, targets, confidence, order, counts, fn_dual=None):
    """Restore seed order, gathering only aligned residues (incl. optional 256-VQ & PQ4 token codes), not the whole DB."""
    dev = pt.device
    xp = backend(dev)
    new_off = np.zeros(len(counts)+1, np.int64)
    new_off[order+1] = np.maximum(counts, 0)
    np.cumsum(new_off, out=new_off)
    n = int(new_off[-1])
    dst = to_device(new_off[order], dev)
    lut = to_device(confidence, dev)
    bad = xp.zeros(1, device=dev, dtype=xp.int32)
    if fn_dual is not None:
        result = tuple(xp.empty(n, device=dev, dtype=dt)
                       for dt in (xp.int32, xp.uint8, xp.uint8, xp.float32, xp.uint8, xp.int32, xp.uint8))
        tvq_g = targets.get('t_p3_vq')
        tpq_g = targets.get('t_tok_pq4')
        has_g = (tvq_g is not None and tpq_g is not None and tvq_g.numel() == targets['t_aa'].numel() and tpq_g.numel() == targets['t_aa'].numel())
        vq_ptr = int(tvq_g.data_ptr()) if has_g else 0
        pq_ptr = int(tpq_g.data_ptr()) if has_g else 0
        rc = fn_dual(
            len(counts),
            pt.data_ptr(), off.data_ptr(), gpu_counts.data_ptr(), dst.data_ptr(),
            q.data_ptr(), t.data_ptr(),
            targets['t_offsets'].data_ptr(), targets['t_aa'].data_ptr(), targets['t_3di'].data_ptr(), lut.data_ptr(),
            vq_ptr, pq_ptr,
            *(a.data_ptr() for a in result), bad.data_ptr(),
            xp.cuda.current_stream(dev).cuda_stream,
        )
        if rc or int(bad.item()):
            raise RuntimeError(f'Invalid GPU dual profile gather ({rc})')
        return _ProfileColumns(new_off, tuple(to_host(a) for a in result))
    result = tuple(xp.empty(n, device=dev, dtype=dt)
                   for dt in (xp.int32, xp.uint8, xp.uint8, xp.float32))
    args = (pt, off, gpu_counts, dst, q, t, targets['t_offsets'], targets['t_aa'], targets['t_3di'], lut, *result, bad)
    rc = fn(len(counts), *(a.data_ptr() for a in args), xp.cuda.current_stream(dev).cuda_stream)
    if rc or int(bad.item()):
        raise RuntimeError(f'Invalid GPU profile gather ({rc})')
    cols_np = tuple(to_host(a) for a in result)
    return _ProfileColumns(new_off, (*cols_np, cols_np[2].copy(), np.zeros(n, dtype=np.int32), np.zeros(n, dtype=np.uint8)))


def _box_schedule(cells, lengths, sm_count, budget):
    """Group sorted boxes until the reusable wavefront arena saturates the device.

    A percentile cut forces some alignments back to the host in almost every
    batch, paging in the whole target index even if the device has ample room.
    Dispatch disjoint size classes instead. Each worker needs a byte per cell
    and two border rows of 8 FP32 values per target position. A single box
    exceeding a block's entire budget still uses the exact CPU implementation.
    """
    strides = lengths.astype(np.int64) + 1
    required = cells + strides * 64
    order = np.argsort(-required, kind="stable")
    sizes = required[order]
    jobs = []
    first, n = 0, len(order)
    while first < n:
        bound = int(sizes[first])
        if 4 * bound > budget or strides[order[first]] >= 2**31:
            first += 1
            continue
        floor = max(bound // 2, budget // (16 * sm_count))
        end = n if bound <= floor else int(np.searchsorted(-sizes, -floor))
        while True:
            rows = order[first:end]
            stride = int(strides[rows].max())
            cap = int(cells[rows].max())
            block_bytes = 4 * (cap + 64 * stride)
            if block_bytes <= budget:
                break
            # The two maxima can belong to distinct boxes. A singleton fits
            # by construction; no alignment is split across launches.
            end = first + (end - first) // 2
        blocks = min(4 * sm_count, (end - first + 3) // 4, budget // block_bytes)
        jobs.append((first, end, stride, cap, blocks, blocks * block_bytes))
        first = end
    return order, jobs


def fsw3_trace_box_columns_batch_cuda(
    pair_q_idx: np.ndarray, pair_t_idx: np.ndarray,
    pair_q_off: np.ndarray, pair_q_len: np.ndarray,
    pair_t_off: np.ndarray, pair_t_len: np.ndarray,
    q_gpu: dict, t_gpu: dict,
    rvq_cb: np.ndarray, b62: np.ndarray, m3di: np.ndarray,
    go: float, ge: float, fs: float, stop_pen: float,
    q_stride: int = 3,
    cpu_fallback_args: tuple | None = None,
    pack_confidence: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | _ProfileColumns | None:
    """GPU warp-parallel bounding-box aligned-column traceback (bit-exact twin of fsw3_trace_box_columns_batch_fast)."""
    if _CUDA_LIB is None or not hasattr(_CUDA_LIB, "parallax_cuda_trace_box_columns"):
        return None
    if go < ge or ge <= 0.0:
        return None
    P = len(pair_q_idx)
    if P == 0:
        return (
            np.zeros(1, dtype=np.int64), np.empty(0, dtype=np.int32),
            np.empty(0, dtype=np.int32), np.empty(0, dtype=np.int32),
        )
    pq = np.ascontiguousarray(pair_q_idx, dtype=np.int32)
    pt = np.ascontiguousarray(pair_t_idx, dtype=np.int32)
    pqo = np.ascontiguousarray(pair_q_off, dtype=np.int32)
    pql = np.ascontiguousarray(pair_q_len, dtype=np.int32)
    pto = np.ascontiguousarray(pair_t_off, dtype=np.int32)
    ptl = np.ascontiguousarray(pair_t_len, dtype=np.int32)

    qs_step = 1 if int(q_stride) == 1 else 3
    caps = np.minimum(pql, ptl).clip(min=0).astype(np.int64)
    col_off = np.zeros(P + 1, dtype=np.int64)
    np.cumsum(caps, out=col_off[1:])
    tot_cap = int(col_off[-1])
    if tot_cap == 0:
        return col_off, np.zeros(P, dtype=np.int32), np.empty(0, dtype=np.int32), np.empty(0, dtype=np.int32)

    dev = q_gpu["q_aa"].device
    xp = backend(dev)
    xp.cuda.set_device(dev.index if dev.index is not None else xp.cuda.current_device())
    _ensure_cuda_tables(rvq_cb, b62, m3di, device=dev)

    cells = pql.astype(np.int64) * (ptl.astype(np.int64) + 1)
    sm_count = xp.cuda.get_device_properties(dev).multi_processor_count
    free_b, _ = xp.cuda.mem_get_info(dev)
    # A box needs all of its scratch at once; one that gets less runs on the CPU, far slower.
    largest = 4 * int((cells + 64 * (ptl.astype(np.int64) + 1)).max())
    scratch_budget = min(max(256 * 1024 * 1024, largest), max(32 * 1024 * 1024, int(free_b * 0.15)))
    order, jobs = _box_schedule(cells, ptl, sm_count, scratch_budget)
    q_off_hint = cpu_fallback_args[0] if cpu_fallback_args is not None else None
    launch = _default_stream_only(_CUDA_LIB.parallax_cuda_trace_box_columns, dev)
    producer = xp.cuda.current_stream(dev).cuda_stream
    st_ptr = 0
    with _TokV2WaveRunner(q_gpu, t_gpu, dev, True, q_offsets_cpu=q_off_hint) as tok_run:
        job_waves = []
        lanes = 4 if qs_step == 1 else 6
        if tok_run.active:
            order = order.copy()
            width = lanes*32
            tape = (fs >= 0 and stop_pen <= 0 and hasattr(_CUDA_LIB, 'parallax_cuda_has_column_tape')
                    and hasattr(_CUDA_LIB, 'parallax_cuda_profile_packets'))
            for job, (begin, end, stride, cap, blocks, _) in enumerate(jobs):
                sub_ord = order[begin:end]
                r0_j = tok_run.q_offsets_cpu[pq[sub_ord]] + pqo[sub_ord].astype(np.int64)
                length = pql[sub_ord].astype(np.int64)
                r1_j = r0_j + length
                if tape and np.all(length > 0) and np.all(ptl[sub_ord] > 0):
                    # A strip needs one word per lane. The first at most
                    # lanes-1 positions are neutralized before scoring.
                    strips = (length + lanes-1 + width-1)//width
                    size = int((ptl[sub_ord] * (64+128*strips)).max())
                    count = min(blocks, scratch_budget // (4*size))
                    if count and np.all((length+width)*ptl[sub_ord] <= np.iinfo(np.int32).max):
                        jobs[job] = (begin, end, 0, size, count, count*4*size)
                pending = scratch_budget + (6*4 + 8 + 4)*P + 8*tot_cap + 4*len(jobs) + 8
                w_perm, waves = tok_run.plan(r0_j, r1_j, 4*jobs[job][4], jobs[job][2]!=0,
                                             reserved=pending if tape else None)
                if w_perm is not None:
                    order[begin:end] = sub_ord[w_perm]
                job_waves.append(waves)

        pq_s = pq[order]; pt_s = pt[order]; pqo_s = pqo[order]; pql_s = pql[order]; pto_s = pto[order]; ptl_s = ptl[order]
        caps_s = caps[order]
        off_s = np.zeros(P + 1, dtype=np.int64)
        np.cumsum(caps_s, out=off_s[1:])

        pq_g = to_device(pq_s, dev)
        pt_g = to_device(pt_s, dev)
        pqo_g = to_device(pqo_s, dev)
        pql_g = to_device(pql_s, dev)
        pto_g = to_device(pto_s, dev)
        ptl_g = to_device(ptl_s, dev)
        off_g = to_device(off_s, dev)
        cnt_g = xp.full((P,), -1, dtype=xp.int32, device=dev)
        oqp_g = xp.empty(tot_cap, dtype=xp.int32, device=dev)
        otp_g = xp.empty(tot_cap, dtype=xp.int32, device=dev)
        scratch = xp.empty(max((j[-1] for j in jobs), default=0), dtype=xp.uint8, device=dev)
        cur_g = xp.zeros(len(jobs), dtype=xp.int32, device=dev)

        qp_t = q_gpu.get("q_3di_prof")
        qp_ptr = int(qp_t.data_ptr()) if qp_t is not None else 0
        tb_t = t_gpu.get("t_bias")
        tb_ptr = int(tb_t.data_ptr()) if tb_t is not None else 0

        if tok_run.active:
            tok_run.reserve_profile((w for waves in job_waves for w in waves), lanes)
        for job, (begin, end, max_stride, bt_cap, n_blocks, _) in enumerate(jobs):
            if tok_run.active:
                for p0, p1, base_qp, wave_res in job_waves[job]:
                    ctx = tok_run.prepare_wave(base_qp, wave_res, producer, lanes if not max_stride else 1)
                    nw = p1 - p0
                    wb = begin + p0
                    nb_w = min(n_blocks, max(1, (nw + 3) // 4))
                    rc = launch(
                        int(nw),
                        pq_g[wb:].data_ptr(), pt_g[wb:].data_ptr(), pqo_g[wb:].data_ptr(), pql_g[wb:].data_ptr(), pto_g[wb:].data_ptr(), ptl_g[wb:].data_ptr(),
                        q_gpu["s_offsets"].data_ptr(), q_gpu["q_aa"].data_ptr(), q_gpu["q_3di"].data_ptr(),
                        q_gpu["q_alpha"].data_ptr(), q_gpu["q_bias"].data_ptr(),
                        t_gpu["t_offsets"].data_ptr(), t_gpu["t_aa"].data_ptr(), t_gpu["t_3di"].data_ptr(),
                        t_gpu["t_rvq"].data_ptr(), tb_ptr,
                        float(go), float(ge), float(fs), float(stop_pen), int(qs_step),
                        qp_ptr,
                        int(nb_w), scratch.data_ptr(), int(max_stride),
                        scratch.data_ptr() + nb_w * 4 * max_stride * 64, int(bt_cap), cur_g[job:].data_ptr(),
                        off_g[wb:].data_ptr(), cnt_g[wb:].data_ptr(), oqp_g.data_ptr(), otp_g.data_ptr(),
                        st_ptr, ctypes.byref(ctx),
                    )
                    if rc != 0:
                        return None
            else:
                _evo_bx_keep, _evo_bx_ptr = _evo_only_tok_ctx(q_gpu)
                rc = launch(
                    int(end - begin),
                    pq_g[begin:].data_ptr(), pt_g[begin:].data_ptr(), pqo_g[begin:].data_ptr(), pql_g[begin:].data_ptr(), pto_g[begin:].data_ptr(), ptl_g[begin:].data_ptr(),
                    q_gpu["s_offsets"].data_ptr(), q_gpu["q_aa"].data_ptr(), q_gpu["q_3di"].data_ptr(),
                    q_gpu["q_alpha"].data_ptr(), q_gpu["q_bias"].data_ptr(),
                    t_gpu["t_offsets"].data_ptr(), t_gpu["t_aa"].data_ptr(), t_gpu["t_3di"].data_ptr(),
                    t_gpu["t_rvq"].data_ptr(), tb_ptr,
                    float(go), float(ge), float(fs), float(stop_pen), int(qs_step),
                    qp_ptr,
                    int(n_blocks), scratch.data_ptr(), int(max_stride),
                    scratch.data_ptr() + n_blocks * 4 * max_stride * 64, int(bt_cap), cur_g[job:].data_ptr(),
                    off_g[begin:].data_ptr(), cnt_g[begin:].data_ptr(), oqp_g.data_ptr(), otp_g.data_ptr(),
                    st_ptr, _evo_bx_ptr,
                )
                del _evo_bx_keep
                if rc != 0:
                    return None

    cnt_s = to_host(cnt_g)
    del pq_g, pqo_g, pql_g, pto_g, ptl_g, scratch, cur_g

    ov_idx = np.nonzero(cnt_s < 0)[0]
    if len(ov_idx) > 0:
        if cpu_fallback_args is None:
            return None
        q_off_c, q_aa_c, q_3di_c, q_al_c, q_bi_c, t_off_c, t_aa_c, t_3di_c, t_rvq_c, t_bi_c, q_prof_c = cpu_fallback_args
        fb = fsw3_trace_box_columns_batch_fast(
            pq_s[ov_idx], pt_s[ov_idx], pqo_s[ov_idx], pql_s[ov_idx], pto_s[ov_idx], ptl_s[ov_idx],
            q_off_c, q_aa_c, q_3di_c, q_al_c, q_bi_c,
            t_off_c, t_aa_c, t_3di_c, t_rvq_c, t_bi_c,
            rvq_cb, b62, m3di, go, ge, fs, stop_pen, q_stride=qs_step, q_3di_prof_flat=q_prof_c,
            q_tok_p3=q_gpu.get('_host_tok'), t_tok_p3=t_gpu.get('_host_tok'),
        )
        if fb is None:
            return None
        fb_off, fb_cnt, fb_qp, fb_tp = fb
        cnt_s[ov_idx] = fb_cnt
    pack = getattr(_CUDA_LIB, 'parallax_cuda_pack_profile', None)
    pack_dual = getattr(_CUDA_LIB, 'parallax_cuda_pack_profile_dual', None)
    if (pack is not None and pack_confidence is not None and pack_confidence.shape == (8,)
            and pack_confidence.dtype == np.float32 and pack_confidence.flags.c_contiguous):
        if np.any(cnt_s > caps_s):
            raise RuntimeError('Invalid profile box width')
        packed = _pack_profile(pack, pt_g, off_g, cnt_g, oqp_g, otp_g, t_gpu,
                               pack_confidence, order, cnt_s, fn_dual=pack_dual)
        # Only the oversized boxes used host traceback; fill those spans here.
        if len(ov_idx) > 0:
            qp, ta, ts, tc, tvq, tpq4, thts = packed.columns
            ht_fb = t_gpu.get('_host_tok')
            has_ht_fb = (ht_fb is not None and 't_p3_vq' in ht_fb and 't_tok_pq4' in ht_fb
                         and len(ht_fb['t_p3_vq']) == len(t_aa_c) and len(ht_fb['t_tok_pq4']) == len(t_aa_c))
            for i, s in enumerate(ov_idx.tolist()):
                count = int(cnt_s[s])
                if count <= 0:
                    continue
                a = int(fb_off[i]); b = int(packed.offsets[order[s]])
                use = slice(b, b+count)
                pos = int(t_off_c[pt_s[s]]) + fb_tp[a:a+count].astype(np.int64)
                raw = t_3di_c[pos]
                qp[use] = fb_qp[a:a+count]; ta[use] = t_aa_c[pos]
                ts[use] = raw & 31; tc[use] = pack_confidence[raw >> 5]
                tvq[use] = ht_fb['t_p3_vq'][pos] if has_ht_fb else (raw & 31)
                tpq4[use] = ht_fb['t_tok_pq4'][pos] if has_ht_fb else 0
                thts[use] = 1 if has_ht_fb else 0
        return packed

    oqp_s = to_host(oqp_g)
    otp_s = to_host(otp_g)
    if len(ov_idx) > 0:
        for j_i, si_k in enumerate(ov_idx.tolist()):
            c_k = int(fb_cnt[j_i])
            cnt_s[si_k] = c_k
            if c_k > 0:
                o_dst = int(off_s[si_k]); o_src = int(fb_off[j_i])
                oqp_s[o_dst : o_dst + c_k] = fb_qp[o_src : o_src + c_k]
                otp_s[o_dst : o_dst + c_k] = fb_tp[o_src : o_src + c_k]

    col_cnt = np.empty(P, dtype=np.int32)
    col_cnt[order] = cnt_s
    orig_off = np.empty(P + 1, dtype=np.int64)
    orig_off[order] = off_s[:-1]
    orig_off[P] = tot_cap
    return orig_off, col_cnt, oqp_s, otp_s
