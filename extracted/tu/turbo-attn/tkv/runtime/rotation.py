# SPDX-License-Identifier: Apache-2.0
"Q and output rotations for the TKV attention pipeline."

from __future__ import annotations

import collections
import importlib.util
from typing import Any

import torch

from tkv.config import tkv_flags
from tkv.core import is_exact_head
from tkv.runtime.memory_plan import device_cast_into, persistent_cast, persistent_pool


def _rotation_accum_dtype(activation_dtype: torch.dtype) -> torch.dtype:
    "Return the accumulation dtype for rotation matmuls."
    if tkv_flags().rotation_accum.lower() == "fp32":
        return torch.float32
    return activation_dtype


def _invariant_rotation() -> bool:
    "Whether rotations must be row-wise batch-invariant."
    f = tkv_flags()
    return bool(f.accept_invariant or f.decode_batch_invariant or f.tile_width_invariant)


#: How each ``rotate_q`` call was served, by route: ``rows_kernel`` or ``matmul_<reason>``. A route is chosen when the
#: call runs, so a captured graph counts once at capture, not once per replay.
ROTATE_Q_ROUTES: collections.Counter[str] = collections.Counter()


def _rotate_q_route(x: torch.Tensor, *, accum_matches: bool = True, out_ok: bool = True) -> str:
    """The route ``rotate_q`` takes for ``x`` and why, counted in :data:`ROTATE_Q_ROUTES`.

    The kernel multiplies by the matrix the rotation state holds (the shared scaled Hadamard-basis matrix, or the
    OSCAR per-head one); a call it does not cover keeps the library GEMM under a named reason."""
    if not tkv_flags().rotate_q_rows_kernel:
        route = "matmul_flag_off"
    elif not x.is_cuda:
        route = "matmul_cpu"
    elif importlib.util.find_spec("triton") is None:
        route = "matmul_no_triton"
    elif not accum_matches:
        route = "matmul_fp32_accum"
    elif not out_ok:
        route = "matmul_out_not_contiguous"
    else:
        route = "rows_kernel"
    ROTATE_Q_ROUTES[route] += 1
    return route


def _owned_rotation(x: torch.Tensor) -> bool:
    "Whether the query rotation of ``x`` runs our row-wise kernel (``TKV_ROTATE_Q_ROWS_KERNEL``), not counted."
    return (
        bool(tkv_flags().rotate_q_rows_kernel)
        and x.is_cuda
        and importlib.util.find_spec("triton") is not None
    )


def _rows_mm(x: torch.Tensor, w: torch.Tensor, out: torch.Tensor | None = None) -> torch.Tensor:
    "``x @ w`` by :func:`tkv.runtime._rows_matmul.rows_matmul` (imported here: it needs the optional triton)."
    from tkv.runtime._rows_matmul import rows_matmul

    return rows_matmul(x, w, out=out)


def _mm(x: torch.Tensor, w: torch.Tensor) -> torch.Tensor:
    """``x @ w``; row-wise batch-invariant under the invariance flags."""
    if x.is_cuda and _invariant_rotation():
        from tkv.runtime._rows_matmul import rows_matmul

        return rows_matmul(x, w)
    return torch.matmul(x, w)


def _oscar_matmul(
    x: torch.Tensor,
    mats: torch.Tensor,
    out: torch.Tensor | None = None,
    *,
    rows_kernel: bool = False,
) -> torch.Tensor:
    """Compute per-head matrix products for an (N, H, D) batch, into ``out`` if given.

    ``out`` must not overlap ``x``; the cuBLAS product writes it directly.
    """
    if x.is_cuda and (rows_kernel or _invariant_rotation()):
        from tkv.runtime._rows_matmul import rows_matmul

        if rows_kernel and out is not None and out.is_contiguous():
            return rows_matmul(x, mats, out=out)
        y = rows_matmul(x, mats)
        return y if out is None else out.copy_(y)
    if x.stride(-1) != 1:
        x = x.contiguous()
    if out is None:
        out = torch.empty(
            x.shape[0],
            x.shape[1],
            mats.shape[-1],
            dtype=torch.result_type(x, mats),
            device=x.device,
        )
    torch.bmm(x.transpose(0, 1), mats, out=out.transpose(0, 1))
    return out


def oscar_matmul_captured(
    bufs: dict[str, torch.Tensor],
    slot: str,
    x: torch.Tensor,
    mats: torch.Tensor,
    *,
    rows_kernel: bool = False,
) -> torch.Tensor:
    """:func:`_oscar_matmul` into ``bufs[slot]``, a persistent per-slot buffer a
    captured graph can bake (grown, never shrunk)."""
    n, h, _ = x.shape
    d = mats.shape[-1]
    buf = bufs.get(slot)
    if (
        buf is None
        or buf.shape[0] < n
        or buf.shape[1] != h
        or buf.shape[2] != d
        or buf.dtype != x.dtype
        or buf.device != x.device
    ):
        with persistent_pool():
            buf = torch.empty(max(n, 64), h, d, dtype=x.dtype, device=x.device)
        bufs[slot] = buf
    return _oscar_matmul(x, mats, out=buf[:n], rows_kernel=rows_kernel)


class RotationState:
    "Per-layer state for Q and output rotations."

    def __init__(
        self,
        ops: Any,
        num_heads: int,
        head_size: int,
        d_pad: int,
        scale: float,
        device: torch.device | str,
        o_proj_folded: bool | None = None,
    ) -> None:
        self._ops = ops
        self._num_heads = int(num_heads)
        self._head_size = int(head_size)
        self._d_pad = int(d_pad)
        self._scale = float(scale)
        self._device = torch.device(device)
        self._o_proj_folded = o_proj_folded

        # fp32 fold matrices — built lazily because ``ops.*_per_channel_scale``
        # may not be on the right device until first use.
        self._scaled_k_R_fwd_f32: torch.Tensor | None = None
        self._folded_v_R_inv_f32: torch.Tensor | None = None
        # Inverse of the folded V-rotation: ``diag(1/v_s) @ v_R_fwd``.
        # Maps natural-basis output back into V's rotated basis. Used by the
        # bypass-prefill+o_proj-fold reconciliation path: bypass attends on
        # fresh bf16 K/V (natural basis) but the folded W_o expects rotated
        # input, so the output must be rotated _before_ the projection.
        self._inv_folded_v_R_fwd_f32: torch.Tensor | None = None

        # K-side analogue of ``_inv_folded_v_R_fwd_f32``:
        # ``diag(1/k_s) @ k_R_fwd`` — maps a natural-basis K vector into
        # the codec's stored-K basis (``K_stored = WHT(K / s_k)``), with
        # NO softmax scale (that lives in the Q-side fold). Used by the
        # fresh-diagonal hybrid prefill to present the current chunk's
        # fresh K in the same basis the dequantized cache rows occupy.
        self._inv_scaled_k_R_fwd_f32: torch.Tensor | None = None

        # Per-dtype dtype-cast caches (the matmul operands).
        self._k_R_fwd_by_dtype: dict[torch.dtype, torch.Tensor] = {}
        self._v_R_inv_by_dtype: dict[torch.dtype, torch.Tensor] = {}
        self._inv_folded_v_by_dtype: dict[torch.dtype, torch.Tensor] = {}
        self._inv_scaled_k_by_dtype: dict[torch.dtype, torch.Tensor] = {}

        # Lazy CG-safe rotated-Q buffer (persistent under capture).
        self._q_rot_buf: torch.Tensor | None = None

        # Persistent per-slot buffers + dtype-cast matrices for the OSCAR
        # per-head rotation, so it is CUDAGraph-capturable (see _oscar_rotate).
        self._oscar_bufs: dict[str, torch.Tensor] = {}
        self._oscar_mats_by_dtype: dict[tuple[str, torch.dtype], torch.Tensor] = {}

        # Fused Q-rotation prescale (scale * s_k) cached on device as
        # fp32. Built lazily alongside the fp32 fold matrices. Used by
        # engines that enable TKV_FUSE_QROT.
        self._q_prescale_f32: torch.Tensor | None = None

        # Materialize the fp32 device-resident rotation matrices NOW
        # (during construction = eager), not lazily at first use. CUDAGraph
        # capture can fire on a layer's first decode step before any eager
        # rotate_q/rotate_output call has warmed this path — doing the
        # CPU→device copy inside a captured region raises
        # ``Cannot copy between CPU and CUDA tensors during CUDA graph
        # capture unless the CPU tensor is pinned.`` The copies are tiny
        # (a handful of (D,D) + (D,) tensors per layer), so eager init
        # here has no meaningful cost and guarantees CG-safety.
        self._ensure_fp32()

    @property
    def padded(self) -> bool:
        """Whether the codec stores more lanes (``d_pad``) than the model's head has."""
        return self._head_size != self._d_pad

    def _ensure_fp32(self) -> None:
        """Materialize the fp32 host-master rotation tensors once."""
        if self._scaled_k_R_fwd_f32 is not None:
            return
        # Build the fp32 masters on CPU so no transient fp32 product lands in
        # the device default pool; pin them when targeting CUDA so H2D copies
        # stay fast and CUDA-graph-safe.
        dev = self._device
        cpu = torch.device("cpu")
        pin = dev.type == "cuda"
        k_s = self._ops.k_per_channel_scale.to(device=cpu, dtype=torch.float32)
        v_s = self._ops.v_per_channel_scale.to(device=cpu, dtype=torch.float32)
        k_R_fwd = self._ops.k_R_fwd.to(device=cpu, dtype=torch.float32)
        v_R_inv = self._ops.v_R_inv.to(device=cpu, dtype=torch.float32)
        v_R_fwd = self._ops.v_R_fwd.to(device=cpu, dtype=torch.float32)
        hs = self._head_size
        # A padded head's logical vector is zero beyond ``head_size``, so the
        # rows of a matrix that consumes one, and the columns of a matrix that
        # produces one, past ``head_size`` multiply or yield nothing: the
        # matmuls take the (head_size, d_pad) and (d_pad, head_size) slices.
        # At head_size == d_pad every slice is the whole matrix.
        self._scaled_k_R_fwd_f32 = (self._scale * k_s.unsqueeze(1) * k_R_fwd)[:hs].contiguous()
        self._folded_v_R_inv_f32 = (v_R_inv * v_s.unsqueeze(0))[:, :hs].contiguous()
        # diag(1/v_s) @ v_R_fwd — rows scaled by 1/v_s. Inverse of the folded
        # v_R_inv: applying this to natural-basis output puts it back into V's
        # rotated basis (the basis the folded W_o expects).
        self._inv_folded_v_R_fwd_f32 = ((1.0 / v_s).unsqueeze(1) * v_R_fwd)[:hs].contiguous()
        # diag(1/k_s) @ k_R_fwd — the stored-K basis map for fresh K
        # (see field comment in __init__). No softmax scale here:
        # ``q_rot`` already carries it, so ``q_rot . (k @ this) ==
        # scale * q . k`` exactly like against dequantized cache K.
        self._inv_scaled_k_R_fwd_f32 = ((1.0 / k_s).unsqueeze(1) * k_R_fwd)[:hs].contiguous()
        self._build_oscar(cpu, k_s, v_s)
        if pin:
            self._scaled_k_R_fwd_f32 = self._scaled_k_R_fwd_f32.pin_memory()
            self._folded_v_R_inv_f32 = self._folded_v_R_inv_f32.pin_memory()
            self._inv_folded_v_R_fwd_f32 = self._inv_folded_v_R_fwd_f32.pin_memory()
            self._inv_scaled_k_R_fwd_f32 = self._inv_scaled_k_R_fwd_f32.pin_memory()
            if self._oscar_q is not None:
                self._oscar_q = self._oscar_q.pin_memory()
            if self._oscar_kfresh is not None:
                self._oscar_kfresh = self._oscar_kfresh.pin_memory()
            if self._oscar_vfresh is not None:
                self._oscar_vfresh = self._oscar_vfresh.pin_memory()
            if self._oscar_out is not None:
                self._oscar_out = self._oscar_out.pin_memory()
        if self._oscar_inv_out is not None:
            self._oscar_inv_out = self._oscar_vfresh
        # Per-channel fused-rotation prescale (scale * s_k). This is the
        # only piece of the Q rotation that's data-independent — the
        # Hadamard + 1/sqrt(D_PAD) are baked into the kernel prologue.
        self._q_prescale_f32 = (self._scale * k_s).to(device=dev).contiguous()

    # ── EXPERIMENTAL OSCAR rotation (the calibration store's OSCAR basis) ───
    #
    # When the codec carries per-(layer, head) OSCAR matrices, every rotation
    # below becomes per-head: one (D, D) matrix per head instead of one shared
    # matrix. The maths is otherwise IDENTICAL to the Hadamard path — same
    # folds, same scale placement — so the only variable under test is which
    # orthogonal matrix is used. K-side matrices are expanded from KV heads to
    # Q heads through the GQA grouping, since ``rotate_q`` sees Q heads.

    def _build_oscar(self, dev, k_s: torch.Tensor, v_s: torch.Tensor) -> None:
        R_k = getattr(self._ops, "oscar_R_k_fwd", None)
        R_v = getattr(self._ops, "oscar_R_v_fwd", None)
        self._oscar_q = None
        self._oscar_out = None
        self._oscar_inv_out = None
        self._oscar_kfresh = None
        self._oscar_vfresh = None
        if R_k is None and R_v is None:
            return
        if self.padded:
            raise ValueError(
                f"an OSCAR rotation is attached to a padded head (head_size={self._head_size}, "
                f"d_pad={self._d_pad}); its per-head matrices are not sliced to the logical "
                f"width, so this layer is not served"
            )
        if is_exact_head(self._head_size):
            raise ValueError(
                f"an OSCAR rotation is attached to an exact head (head_size={self._head_size}); "
                "its rotation kernels tile a power-of-two head, so this layer is not served"
            )
        if R_k is not None:
            R_k = R_k.float().to(dev)
            self._oscar_kfresh = ((1.0 / k_s).view(1, -1, 1) * R_k).contiguous()
            self._oscar_q = (self._scale * (k_s.view(1, -1, 1) * R_k)).contiguous()
        if R_v is not None:
            R_v = R_v.float().to(dev)
            out_kv = R_v.transpose(-1, -2) * v_s.view(1, 1, -1)
            inv_kv = (1.0 / v_s).view(1, -1, 1) * R_v
            self._oscar_vfresh = inv_kv.contiguous()
            if self._o_proj_folded is not True:
                self._oscar_out = out_kv.contiguous()
            # The inverse is always available, and it aliases vfresh (the same
            # matrix), so it costs nothing. Whether the output is folded is
            # decided AFTER this state is built on engines that fold later:
            # arbi-serve builds cores, and so this state, before its o_proj
            # fold flips ``core._o_proj_folded``. A snapshot keyed on the flag
            # left the bypass-prefill reconciliation with no OSCAR inverse, and
            # it fell through to the Hadamard one, the wrong basis for every
            # first-chunk prefill row.
            self._oscar_inv_out = self._oscar_vfresh

    def _oscar_mats(
        self,
        slot: str,
        dtype: torch.dtype,
        mats_f32: torch.Tensor,
        num_heads: int,
    ) -> torch.Tensor:
        "Return cached per-head rotation matrices cast to the requested dtype."
        key = (slot, dtype)
        cached = self._oscar_mats_by_dtype.get(key)
        if cached is not None:
            return cached

        src_heads = mats_f32.shape[0]
        if src_heads != num_heads and (src_heads <= 0 or num_heads % src_heads != 0):
            raise ValueError(
                f"OSCAR matrix heads {src_heads} do not divide input heads {num_heads}"
            )
        shape = (num_heads, *mats_f32.shape[1:])

        def fill(out: torch.Tensor) -> None:
            if src_heads == num_heads:
                device_cast_into(mats_f32, out)
                return
            rep = num_heads // src_heads
            if (
                mats_f32.device.type == "cpu"
                and out.device.type != "cpu"
                and not (torch.cuda.is_available() and torch.cuda.is_current_stream_capturing())
            ):
                src = mats_f32.to(out.dtype) if mats_f32.dtype != out.dtype else mats_f32
                out.copy_(src.repeat_interleave(rep, dim=0).contiguous())
            else:
                out.view(src_heads, rep, *mats_f32.shape[1:]).copy_(mats_f32.unsqueeze(1))

        return persistent_cast(
            self._oscar_mats_by_dtype,
            key,
            shape=shape,
            dtype=dtype,
            device=self._device,
            fill=fill,
        )

    def _oscar_rotate(
        self, slot: str, x: torch.Tensor, mats_f32: torch.Tensor, *, rows_kernel: bool = False
    ) -> torch.Tensor:
        "Rotate each head of an (N, H, D) tensor; ``rows_kernel`` runs the owned kernel on the matching dtype."
        accum = _rotation_accum_dtype(x.dtype)
        mats = self._oscar_mats(slot, accum, mats_f32, x.shape[1])
        if accum != x.dtype:
            return _oscar_matmul(x.float(), mats).to(x.dtype)
        # A CPU tensor is never captured; asking CUDA on a build with no
        # visible device raises instead of answering.
        if not x.is_cuda or not torch.cuda.is_current_stream_capturing():
            return _oscar_matmul(x, mats, rows_kernel=rows_kernel)
        return oscar_matmul_captured(self._oscar_bufs, slot, x, mats, rows_kernel=rows_kernel)

    def _oscar_rotate_inplace(self, slot: str, x: torch.Tensor, mats_f32: torch.Tensor):
        "Rotate each head of a tensor in place."
        x.copy_(self._oscar_rotate(slot, x, mats_f32))
        return x

    def q_prescale(self) -> torch.Tensor:
        "Return the per-channel Q prescale tensor."
        self._ensure_fp32()
        assert self._q_prescale_f32 is not None
        return self._q_prescale_f32

    def oscar_q_matrix(self, dtype: torch.dtype) -> torch.Tensor | None:
        "Return the OSCAR query rotation matrices."
        if self._oscar_q is None:
            return None
        return self._oscar_mats("q_kv", dtype, self._oscar_q, self._oscar_q.shape[0])

    def oscar_output_matrix(self, dtype: torch.dtype) -> torch.Tensor | None:
        """Return the OSCAR output matrices, one per KV head.

        The decode kernels take query head ``h`` to matrix ``h // (heads // kv_heads)`` and rotate a
        KV head's query heads together, so a step reads each matrix once; a per-query-head copy
        would have them read it once per query head."""
        if self._oscar_out is None:
            return None
        return self._oscar_mats("out_kv", dtype, self._oscar_out, self._oscar_out.shape[0])

    def _k_R_fwd(self, dtype: torch.dtype) -> torch.Tensor:
        """Return the scaled K-rotation matrix cast to ``dtype`` (cached)."""
        self._ensure_fp32()
        cached = self._k_R_fwd_by_dtype.get(dtype)
        if cached is not None and cached.dtype == dtype:
            return cached
        master = self._scaled_k_R_fwd_f32
        assert master is not None
        return persistent_cast(
            self._k_R_fwd_by_dtype,
            dtype,
            shape=tuple(master.shape),
            dtype=dtype,
            device=self._device,
            fill=lambda out: device_cast_into(master, out),
        )

    def _v_R_inv(self, dtype: torch.dtype) -> torch.Tensor:
        """Return the folded V-inverse-rotation matrix cast to ``dtype``."""
        self._ensure_fp32()
        cached = self._v_R_inv_by_dtype.get(dtype)
        if cached is not None and cached.dtype == dtype:
            return cached
        master = self._folded_v_R_inv_f32
        assert master is not None
        return persistent_cast(
            self._v_R_inv_by_dtype,
            dtype,
            shape=tuple(master.shape),
            dtype=dtype,
            device=self._device,
            fill=lambda out: device_cast_into(master, out),
        )

    def _inv_folded_v(self, dtype: torch.dtype) -> torch.Tensor:
        "Return the inverse folded-V matrix cast to the requested dtype."
        self._ensure_fp32()
        cached = self._inv_folded_v_by_dtype.get(dtype)
        if cached is not None and cached.dtype == dtype:
            return cached
        master = self._inv_folded_v_R_fwd_f32
        assert master is not None
        return persistent_cast(
            self._inv_folded_v_by_dtype,
            dtype,
            shape=tuple(master.shape),
            dtype=dtype,
            device=self._device,
            fill=lambda out: device_cast_into(master, out),
        )

    def _inv_scaled_k(self, dtype: torch.dtype) -> torch.Tensor:
        """Return the stored-K basis map ``diag(1/k_s) @ k_R_fwd`` in ``dtype``."""
        self._ensure_fp32()
        cached = self._inv_scaled_k_by_dtype.get(dtype)
        if cached is not None and cached.dtype == dtype:
            return cached
        master = self._inv_scaled_k_R_fwd_f32
        assert master is not None
        return persistent_cast(
            self._inv_scaled_k_by_dtype,
            dtype,
            shape=tuple(master.shape),
            dtype=dtype,
            device=self._device,
            fill=lambda out: device_cast_into(master, out),
        )

    def rotate_k_fresh(self, k: torch.Tensor) -> torch.Tensor:
        "Map fresh keys into the codec's stored-K basis."
        if self._oscar_kfresh is not None:
            return self._oscar_rotate("kfresh", k, self._oscar_kfresh)
        accum = _rotation_accum_dtype(k.dtype)
        if accum != k.dtype:
            return _mm(k.float(), self._inv_scaled_k(accum)).to(k.dtype)
        return _mm(k, self._inv_scaled_k(k.dtype))

    def rotate_v_fresh(self, v: torch.Tensor) -> torch.Tensor:
        "Map fresh values into the codec's stored-V basis."
        if self._oscar_vfresh is not None:
            return self._oscar_rotate("vfresh", v, self._oscar_vfresh)
        accum = _rotation_accum_dtype(v.dtype)
        if accum != v.dtype:
            return _mm(v.float(), self._inv_folded_v(accum)).to(v.dtype)
        return _mm(v, self._inv_folded_v(v.dtype))

    def rotate_q(self, q_actual: torch.Tensor) -> torch.Tensor:
        "Return the pre-rotated query tensor."
        n = q_actual.shape[0]
        accum_matches = _rotation_accum_dtype(q_actual.dtype) == q_actual.dtype
        if self._oscar_q is not None:
            route = _rotate_q_route(q_actual, accum_matches=accum_matches)
            return self._oscar_rotate(
                "q", q_actual, self._oscar_q, rows_kernel=route == "rows_kernel"
            )
        if not accum_matches:
            # Diagnostic fp32-accum path: allocating, no CUDAGraph support
            # (see the docstring on ``_oscar_rotate``'s equivalent branch).
            _rotate_q_route(q_actual, accum_matches=False)
            return _mm(q_actual.float(), self._k_R_fwd(torch.float32)).to(q_actual.dtype)
        k_R = self._k_R_fwd(q_actual.dtype)

        if q_actual.is_cuda and torch.cuda.is_current_stream_capturing():
            # CG-safe: the captured graph bakes the buffer pointer, so
            # we must reuse the same tensor across replays. Per-layer
            # buffer (sized to this layer's d_pad) — the metadata-builder
            # buffer in TQBufferPool is sized for the model's max
            # head_dim across all layers, which mismatches sliding
            # layers on Gemma 4 (256 vs 512).
            need_grow = (
                self._q_rot_buf is None
                or self._q_rot_buf.shape[0] < n
                or self._q_rot_buf.shape[-1] != self._d_pad
                or self._q_rot_buf.dtype != q_actual.dtype
            )
            if need_grow:
                cap = max(n, 64)
                self._q_rot_buf = torch.empty(
                    cap, self._num_heads, self._d_pad, dtype=q_actual.dtype, device=q_actual.device
                )
            q_rot = self._q_rot_buf[:n]
            route = _rotate_q_route(q_actual, out_ok=q_rot.is_contiguous())
            if route == "rows_kernel":
                _rows_mm(q_actual, k_R, out=q_rot)
            elif _invariant_rotation():
                q_rot.copy_(_mm(q_actual, k_R))
            else:
                torch.matmul(q_actual, k_R, out=q_rot)
            return q_rot
        if _rotate_q_route(q_actual) == "rows_kernel":
            return _rows_mm(q_actual, k_R)
        return _mm(q_actual, k_R)

    def rotate_output_from(self, rotated: torch.Tensor, out_3d: torch.Tensor) -> torch.Tensor:
        "Unrotate padded kernel output into the head-sized output tensor."
        if self._oscar_out is not None:
            raise RuntimeError("rotate_output_from: an OSCAR output matrix on a padded head")
        accum = _rotation_accum_dtype(rotated.dtype)
        v_R = self._v_R_inv(accum)
        if accum != rotated.dtype:
            out_3d.copy_(_mm(rotated.float(), v_R).to(out_3d.dtype))
        else:
            out_3d.copy_(_mm(rotated, v_R))
        return out_3d

    def rotate_output(self, out_3d: torch.Tensor) -> torch.Tensor:
        "Apply the V-side output rotation in place."
        if self.padded:
            raise RuntimeError(
                f"rotate_output works in place, but a padded head (head_size={self._head_size}, "
                f"d_pad={self._d_pad}) holds its kernel output at d_pad lanes: use rotate_output_from"
            )
        if self._oscar_out is not None:
            return self._oscar_rotate_inplace("out", out_3d, self._oscar_out)
        if self._oscar_vfresh is not None:
            # An OSCAR V basis with no output matrix: this state was built
            # folded. The shared matrix below is the Hadamard basis, which
            # would rotate every position's output wrongly without a sign.
            raise RuntimeError(
                "RotationState.rotate_output: the codec carries an OSCAR V basis but this "
                "state was built with o_proj_folded=True, so it holds no OSCAR output "
                "matrix. Rebuild the rotation state after unfolding o_proj."
            )
        accum = _rotation_accum_dtype(out_3d.dtype)
        v_R = self._v_R_inv(accum)
        # NEVER write torch.matmul(out_3d, v_R, out=out_3d): cuBLAS
        # aliasing hazard, see module docstring.
        if accum != out_3d.dtype:
            out_3d.copy_(_mm(out_3d.float(), v_R).to(out_3d.dtype))
        else:
            out_3d.copy_(_mm(out_3d, v_R))
        return out_3d

    def inverse_rotate_output(self, out_3d: torch.Tensor) -> torch.Tensor:
        "Apply the inverse output rotation in place."
        if self.padded:
            raise RuntimeError(
                "inverse_rotate_output maps a natural-basis output into the rotated basis, "
                f"which a padded head (head_size={self._head_size}, d_pad={self._d_pad}) holds "
                "at d_pad lanes: the o_proj fold that needs it cannot be applied to such a head"
            )
        if self._oscar_inv_out is not None:
            return self._oscar_rotate_inplace("inv_out", out_3d, self._oscar_inv_out)
        accum = _rotation_accum_dtype(out_3d.dtype)
        m = self._inv_folded_v(accum)
        if accum != out_3d.dtype:
            out_3d.copy_(_mm(out_3d.float(), m).to(out_3d.dtype))
        else:
            out_3d.copy_(_mm(out_3d, m))
        return out_3d
