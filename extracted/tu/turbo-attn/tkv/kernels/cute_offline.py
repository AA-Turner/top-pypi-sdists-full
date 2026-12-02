# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Compile and probe CuTeDSL prefill kernels for specified GPU architectures."

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import signal
import struct
import subprocess
import sys
import time
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ARCH_ENV = "CUTE_DSL_ARCH"


@dataclass(frozen=True)
class Target:
    """One compile target: the DSL arch string and what a device of it reports."""

    #: CuTeDSL target name, as ``CUTE_DSL_ARCH`` spells it.
    arch: str
    #: ``torch.cuda.get_device_capability`` of every device of this arch.
    capability: tuple[int, int]
    #: ``shared_memory_per_block_optin`` of every device of this arch: the
    #: architectural per-block maximum (CUDA C Programming Guide, "Technical
    #: Specifications per Compute Capability"), which is what the dispatcher
    #: reads off a live device. ``test_offline_target_matches_this_device``
    #: holds the row of each card a GPU lane has against the device property.
    smem_optin: int


_KB = 1024
#: Every arch the CuTeDSL prefill kernels compile for
#: (:data:`~tkv.kernels.cuda.prefill.arch_support.SUPPORTED_PREFILL_MAJORS`).
#: 9.0 and up compile for the arch-specific ``a`` target, as the DSL does when
#: it detects such a device; an ``a`` cubin loads on its own minor only.
TARGETS: dict[str, Target] = {
    t.arch: t
    for t in (
        Target("sm_80", (8, 0), 163 * _KB),
        Target("sm_86", (8, 6), 99 * _KB),
        Target("sm_87", (8, 7), 163 * _KB),
        Target("sm_89", (8, 9), 99 * _KB),
        Target("sm_90a", (9, 0), 227 * _KB),
        Target("sm_100a", (10, 0), 227 * _KB),
        Target("sm_103a", (10, 3), 227 * _KB),
        Target("sm_120a", (12, 0), 99 * _KB),
        Target("sm_121a", (12, 1), 99 * _KB),
    )
}


def device_arch(capability: Sequence[int]) -> str:
    "Return the CuTeDSL target for a device capability."
    major, minor = (int(c) for c in capability)
    return f"sm_{major}{minor}{'a' if major >= 9 else ''}"


def target_for(arch: str) -> Target:
    try:
        return TARGETS[arch]
    except KeyError:
        raise ValueError(
            f"no offline target {arch!r}; the CuTeDSL prefill compiles for {', '.join(TARGETS)}"
        ) from None


# ── The active offline target ────────────────────────────────────────

_ACTIVE: Target | None = None


def active() -> Target | None:
    """The offline target this process is compiling for, or ``None``."""
    return _ACTIVE


def _dsl_arch() -> str:
    from cutlass.cutlass_dsl import CuTeDSL

    return str(CuTeDSL._get_dsl().envar.arch)


def _dsl_arch_enum():
    """The DSL's ``Arch`` enum: ``base_dsl.enums`` from 4.8, ``base_dsl.arch`` before."""
    try:
        from cutlass.base_dsl.enums import Arch
    except ImportError:
        from cutlass.base_dsl.arch import Arch
    return Arch


def check_runtime_arch(capability: Sequence[int]) -> None:
    "Check that the named DSL target is runnable on the device."
    named = os.environ.get(ARCH_ENV, "")
    if not named:
        return
    here = device_arch(capability)
    Arch = _dsl_arch_enum()

    try:
        ok = Arch.from_string(here).can_run_binary_built_for(Arch.from_string(named))
    except (KeyError, ValueError):
        ok = named == here
    if not ok:
        raise ValueError(
            f"{ARCH_ENV}={named} builds a cubin this {here} device cannot run. Unset it to "
            f"compile for this device, or compile for {named} with no device: "
            f"python -m tkv.kernels.cute_offline --arch {named}"
        )


# ── Host tensor -> CuTe fake tensor ──────────────────────────────────


def _cute_dtype(dtype: Any) -> Any:
    import cutlass
    import torch

    table = {
        torch.bfloat16: cutlass.BFloat16,
        torch.float16: cutlass.Float16,
        torch.float32: cutlass.Float32,
        torch.int32: cutlass.Int32,
        torch.int64: cutlass.Int64,
        torch.int8: cutlass.Int8,
        torch.uint8: cutlass.Uint8,
        torch.int16: cutlass.Int16,
    }
    try:
        return table[dtype]
    except KeyError:
        raise TypeError(f"no CuTe element type for {dtype} in an offline compile") from None


def _leading_dim(shape: Sequence[int], stride: Sequence[int]) -> int | None:

    unit = [i for i, s in enumerate(stride) if s == 1]
    if len(unit) == 1:
        return unit[0]
    if not unit:
        return None
    wide = [i for i in unit if shape[i] > 1]
    if len(wide) == 1:
        return wide[0]
    raise ValueError(
        f"cannot deduce the leading dim of shape {tuple(shape)} stride {tuple(stride)}"
    )


def fake_tensor(t: Any, *, assumed_align: int, leading_dim: int = -1, fully_dynamic: bool = False):
    "Create a fake CuTe tensor matching the device tensor layout."
    from cutlass.cute import sym_int32, sym_int64
    from cutlass.cute.runtime import make_fake_tensor

    shape, stride = tuple(t.shape), tuple(t.stride())
    if fully_dynamic:
        lead = _leading_dim(shape, stride)
    else:
        lead = t.dim() - 1 if leading_dim == -1 else leading_dim
        if stride[lead] != 1:
            raise ValueError(f"leading dim {lead} of a {shape}:{stride} tensor has stride != 1")
    return make_fake_tensor(
        _cute_dtype(t.dtype),
        tuple(sym_int32() for _ in shape),
        tuple(1 if i == lead else sym_int64() for i in range(len(shape))),
        assumed_align=assumed_align,
        # memspace left to its default, global memory: the enum's module moved
        # between DSL releases (base_dsl.address_space -> base_dsl.enums).
    )


# ── Device images in an exported object ──────────────────────────────

_EM_CUDA = 190


def cuda_images(obj: bytes) -> list[bytes]:
    "Extract device ELF images embedded in a host object."
    found, i = [], 0
    while (i := obj.find(b"\x7fELF", i)) >= 0:
        if obj[i + 4] != 2 or struct.unpack_from("<H", obj, i + 0x12)[0] != _EM_CUDA:
            i += 4
            continue
        (shoff,) = struct.unpack_from("<Q", obj, i + 0x28)
        shentsize, shnum = struct.unpack_from("<HH", obj, i + 0x3A)
        end = shoff + shnum * shentsize
        for k in range(shnum):
            hdr = i + shoff + k * shentsize
            (sh_type,) = struct.unpack_from("<I", obj, hdr + 4)
            off, size = struct.unpack_from("<QQ", obj, hdr + 0x18)
            if sh_type != 8:  # SHT_NOBITS occupies no file bytes
                end = max(end, off + size)
        found.append(obj[i : i + end])
        i += end
    return found


def cubin_sm(image: bytes) -> int:
    "Return the SM encoded in a cubin's ELF header."
    (flags,) = struct.unpack_from("<I", image, 0x30)
    return (flags >> 8) & 0xFF if image[8] >= 8 else flags & 0xFF


# ── Variants ─────────────────────────────────────────────────────────

FORMATS = ("bypass", "tkv", "hybrid")
#: The head dims the prefill serves, one per tile class
#: (``turbo_prefill_dispatch._shape_class``).
SERVED_HEAD_DIMS = (64, 128, 256, 512)


@dataclass(frozen=True)
class Variant:
    "A prefill kernel variant and its launch parameters."

    fmt: str
    head_dim: int
    k_bits: int = 4
    v_bits: int = 4
    num_splits: int = 1
    window: int | None = None
    num_q_heads: int = 8
    num_kv_heads: int = 2
    page_size: int = 16

    @property
    def label(self) -> str:
        bits = "" if self.fmt == "bypass" else f"-k{self.k_bits}v{self.v_bits}"
        split = f"-s{self.num_splits}" if self.num_splits > 1 else ""
        win = f"-sw{self.window}" if self.window else ""
        return f"{self.fmt}-d{self.head_dim}{bits}{split}{win}"


def variants(
    *,
    formats: Sequence[str] = FORMATS,
    head_dims: Sequence[int] = SERVED_HEAD_DIMS,
    splits: Sequence[int] = (1,),
    **geometry: Any,
) -> list[Variant]:
    out = []
    for fmt in formats:
        if fmt not in FORMATS:
            raise ValueError(f"unknown prefill format {fmt!r}; one of {', '.join(FORMATS)}")
        for d in head_dims:
            for s in splits:
                # The hybrid loader has no split-KV (its registration says so).
                if s > 1 and fmt == "hybrid":
                    continue
                out.append(Variant(fmt=fmt, head_dim=int(d), num_splits=int(s), **geometry))
    return out


_S_Q = 128
_S_KV = 256


def drive(v: Variant, device: Any) -> Any:
    "Launch a variant through the prefill dispatcher and return its loader."
    import torch

    from tkv.core import padded_dim
    from tkv.kernels.codec_layout import prefill_row_bytes
    from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
    from tkv.kernels.cuda.prefill.verify_splits import prefill_tile_n
    from tkv.kernels.loaders import BypassLoader, HybridLoader, TkvLoader

    dev = torch.device(device)
    bf16, i32 = torch.bfloat16, torch.int32
    hq, hkv, ps = v.num_q_heads, v.num_kv_heads, v.page_size
    pages = -(-_S_KV // ps)
    table = torch.arange(pages, dtype=i32, device=dev).reshape(1, pages)
    cu_q = torch.tensor([0, _S_Q], dtype=i32, device=dev)
    cu_k = torch.tensor([0, _S_KV], dtype=i32, device=dev)
    window = {"window_size_left": int(v.window) - 1, "window_size_right": 0} if v.window else {}
    if v.fmt == "bypass":
        d = v.head_dim
        k = torch.zeros(pages, ps, hkv, d, dtype=bf16, device=dev)
        loader = BypassLoader.from_bf16(
            k, torch.zeros_like(k), is_paged=True, paged_block_size=ps, page_table=table
        )
        launch: dict = {"softmax_scale": float(d) ** -0.5}
    else:
        d = padded_dim(v.head_dim)

        def side(bits: int):
            words = prefill_row_bytes(bits, d) // 4
            packed = torch.zeros(pages, ps, hkv, words, dtype=i32, device=dev)
            norms = torch.zeros(pages, ps, hkv, dtype=bf16, device=dev)
            return packed, norms, torch.zeros(1 << bits, dtype=torch.float32, device=dev)

        (kp, kn, kc), (vp, vn, vc) = side(v.k_bits), side(v.v_bits)
        codec = dict(
            k_packed=kp,
            v_packed=vp,
            k_norms=kn,
            v_norms=vn,
            k_centroids=kc,
            v_centroids=vc,
            k_bw=v.k_bits,
            v_bw=v.v_bits,
            is_paged=True,
            paged_block_size=ps,
            page_table=table,
        )
        if v.fmt == "hybrid":
            fresh = torch.zeros(1, _S_Q, hkv, d, dtype=bf16, device=dev)
            cached = torch.tensor([_S_KV - _S_Q], dtype=i32, device=dev)
            loader = HybridLoader.from_compressed_with_fresh(
                **codec,
                fresh_k=fresh,
                fresh_v=torch.zeros_like(fresh),
                cached_len=cached,
                fresh_off=-cached,
            )
        else:
            loader = TkvLoader.from_compressed(**codec)
        # The codec q is pre-rotated and pre-scaled (rotate_q).
        launch = {"softmax_scale": 1.0, "tile_n": prefill_tile_n(d), "num_stages": 1}
    q = torch.zeros(1, _S_Q, hq, d, dtype=bf16, device=dev)
    turbo_prefill(
        q,
        loader=loader,
        causal=True,
        cu_seqlens_q=cu_q,
        cu_seqlens_k=cu_k,
        max_seqlen_q=_S_Q,
        max_seqlen_k=_S_KV,
        num_splits=v.num_splits,
        **launch,
        **window,
    )
    return loader


# ── Offline compile ──────────────────────────────────────────────────


@contextlib.contextmanager
def offline_target(arch: str) -> Iterator[Target]:
    "Temporarily compile for an architecture without a device."
    global _ACTIVE
    target = target_for(arch)
    named = os.environ.get(ARCH_ENV, "")
    if named != arch:
        raise ValueError(
            f"set {ARCH_ENV}={arch} before the CuTeDSL is first used in this process "
            f"(got {named or 'unset'!r}): unset, the DSL targets the device it finds, "
            "or sm_100a when there is none"
        )
    if _dsl_arch() != arch:
        raise ValueError(
            f"the CuTeDSL in this process already targets {_dsl_arch()}; {ARCH_ENV} is read "
            "once, when the DSL is first used, so compile for another arch in a new process"
        )
    if _ACTIVE is not None:
        raise RuntimeError(f"an offline compile for {_ACTIVE.arch} is already active")
    from tkv.kernels.cuda.prefill import turbo_prefill_dispatch as dispatch

    saved = dict(dispatch._kernel_cache)
    dispatch._kernel_cache.clear()
    dispatch.refresh_env_cache()
    _ACTIVE = target
    try:
        yield target
    finally:
        _ACTIVE = None
        dispatch._kernel_cache.clear()
        dispatch._kernel_cache.update(saved)


def _export(key: str, compiled: Any, out: Path, label: str, target: Target) -> dict:
    from tkv.kernels import cute_aot

    if not cute_aot.publish(key, compiled, directory=out / cute_aot.AOT_SUBDIR):
        raise RuntimeError(f"{label}: the compiled kernel did not export")
    obj = (out / cute_aot.AOT_SUBDIR / f"{key}.o").read_bytes()
    images = cuda_images(obj)
    if not images:
        raise RuntimeError(f"{label}: the exported object holds no device image")
    want = target.capability[0] * 10 + target.capability[1]
    cubins = []
    cubin_dir = out / "cubin" / target.arch
    cubin_dir.mkdir(parents=True, exist_ok=True)
    for n, image in enumerate(images):
        sm = cubin_sm(image)
        if sm != want:
            raise RuntimeError(f"{label}: device image {n} is built for sm_{sm}, not sm_{want}")
        path = cubin_dir / f"{label}-{key[:12]}.{n}.cubin"
        path.write_bytes(image)
        cubins.append({"path": str(path), "sm": sm, "bytes": len(image), "sha256": _sha(image)})
    return {"object": str(out / cute_aot.AOT_SUBDIR / f"{key}.o"), "cubins": cubins}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def compile_offline(arch: str, todo: Sequence[Variant], out: Path) -> list[dict]:
    "Compile variants for an architecture and return kernel records."
    import torch

    from tkv.kernels import cute_aot
    from tkv.kernels.cuda.prefill import turbo_prefill_dispatch as dispatch

    out.mkdir(parents=True, exist_ok=True)
    records = []
    with offline_target(arch) as target:
        for v in todo:
            before = set(dispatch._kernel_cache)
            t0 = time.perf_counter()
            loader = drive(v, torch.device("cpu"))
            new = [ck for ck in dispatch._kernel_cache if ck not in before]
            secs = time.perf_counter() - t0
            for ck in new:
                key = cute_aot.aot_key(ck, dispatch.fill_modules(loader))
                rec = {
                    "label": v.label,
                    "arch": arch,
                    "variant": asdict(v),
                    "aot_key": key,
                    "cache_key": repr(ck),
                    "compile_s": round(secs, 2),
                    **_export(key, dispatch._kernel_cache[ck], out, v.label, target),
                }
                records.append(rec)
                print(
                    f"[cute-offline] {arch} {v.label}: {len(rec['cubins'])} cubin(s), "
                    f"{secs:.1f} s, aot {key[:12]}",
                    flush=True,
                )
            if not new:
                print(f"[cute-offline] {arch} {v.label}: already compiled", flush=True)
    (out / f"manifest-{arch}.json").write_text(json.dumps(records, indent=1) + "\n")
    return records


# ── Time-bounded GPU probe ───────────────────────────────────────────


def _probe_child(v: Variant) -> None:
    import torch

    from tkv.kernels.cuda.prefill import turbo_prefill_dispatch as dispatch

    t0 = time.perf_counter()
    drive(v, torch.device("cuda"))
    torch.cuda.synchronize()
    cap = torch.cuda.get_device_capability()
    print(
        json.dumps(
            {
                "label": v.label,
                "ok": True,
                "s": round(time.perf_counter() - t0, 2),
                "arch": device_arch(cap),
                "kernels": len(dispatch._kernel_cache),
            }
        ),
        flush=True,
    )


def probe(todo: Sequence[Variant], *, timeout_s: float) -> list[dict]:
    "Compile and launch each variant on the GPU with a timeout."
    results = []
    for v in todo:
        argv = [
            sys.executable,
            "-m",
            "tkv.kernels.cute_offline",
            "_probe-child",
            json.dumps(asdict(v)),
        ]
        t0 = time.perf_counter()
        proc = subprocess.Popen(
            argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            stdout, stderr = proc.communicate()
            res = {"label": v.label, "ok": False, "error": f"timed out after {timeout_s:g} s"}
        else:
            line = next((ln for ln in reversed(stdout.splitlines()) if ln.startswith("{")), "")
            if proc.returncode == 0 and line:
                res = json.loads(line)
            else:
                tail = [ln for ln in stderr.strip().splitlines() if ln.strip()][-1:] or ["?"]
                res = {
                    "label": v.label,
                    "ok": False,
                    "error": f"exit {proc.returncode}: {tail[0][:400]}",
                }
        res["wall_s"] = round(time.perf_counter() - t0, 1)
        print(f"[cute-probe] {json.dumps(res)}", flush=True)
        results.append(res)
    return results


# ── CLI ──────────────────────────────────────────────────────────────


def _variant_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--format", nargs="+", default=list(FORMATS), choices=FORMATS, dest="formats")
    p.add_argument(
        "--head-dim", nargs="+", type=int, default=list(SERVED_HEAD_DIMS), dest="head_dims"
    )
    p.add_argument(
        "--splits",
        nargs="+",
        type=int,
        default=[1],
        help="split-KV counts (the MTP verify and the codec auto-split use 2-16)",
    )
    p.add_argument("--k-bits", type=int, default=4)
    p.add_argument("--v-bits", type=int, default=4)
    p.add_argument("--window", type=int, default=None, help="sliding window (is_local)")
    p.add_argument("--num-q-heads", type=int, default=8)
    p.add_argument("--num-kv-heads", type=int, default=2)
    p.add_argument("--page-size", type=int, default=16)


def _variants_from(a: argparse.Namespace) -> list[Variant]:
    return variants(
        formats=a.formats,
        head_dims=a.head_dims,
        splits=a.splits,
        k_bits=a.k_bits,
        v_bits=a.v_bits,
        window=a.window,
        num_q_heads=a.num_q_heads,
        num_kv_heads=a.num_kv_heads,
        page_size=a.page_size,
    )


def main(argv: Sequence[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["_probe-child"]:
        _probe_child(Variant(**json.loads(argv[1])))
        return 0
    if argv[:1] == ["probe"]:
        p = argparse.ArgumentParser(prog="python -m tkv.kernels.cute_offline probe")
        _variant_args(p)
        p.add_argument("--timeout", type=float, default=900.0, help="seconds per variant")
        a = p.parse_args(argv[1:])
        res = probe(_variants_from(a), timeout_s=a.timeout)
        return 0 if all(r["ok"] for r in res) else 1

    p = argparse.ArgumentParser(
        prog="python -m tkv.kernels.cute_offline", description=__doc__.split("\n\n")[0]
    )
    p.add_argument("--arch", required=True, choices=list(TARGETS))
    p.add_argument(
        "--out",
        type=Path,
        default=None,
        help="artifact dir; serves as CUTE_DSL_CACHE_DIR on the target "
        "(default ./cute-offline-<arch>)",
    )
    _variant_args(p)
    a = p.parse_args(argv)
    named = os.environ.get(ARCH_ENV)
    if named and named != a.arch:
        p.error(f"{ARCH_ENV}={named} contradicts --arch {a.arch}")
    # Before anything imports the DSL: it reads the arch once.
    os.environ[ARCH_ENV] = a.arch
    out = (a.out or Path(f"cute-offline-{a.arch}")).resolve()
    # The DSL's own file cache lives beside the AOT objects, as on a served host.
    os.environ.setdefault("CUTE_DSL_CACHE_DIR", str(out))
    records = compile_offline(a.arch, _variants_from(a), out)
    print(f"[cute-offline] {a.arch}: {len(records)} kernel(s) -> {out}", flush=True)
    return 0


if __name__ == "__main__":
    # Run the imported module's main, not this ``__main__`` copy: the dispatcher
    # reads the active target from ``tkv.kernels.cute_offline``.
    from tkv.kernels.cute_offline import main as _main

    sys.exit(_main())
