#!/usr/bin/env python3
"Precompile CUDA kernels for a model deployment."

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import os
import sys
import time

from tkv.config import clear_no_jit, parse_asymmetric_bits, tkv_flags
from tkv.core import EXACT_HEAD_DIMS, is_exact_head, lane_dim
from tkv.kernels import precompile_bypass
from tkv.kernels._jit_common import ensure_cuda_home
from tkv.kernels._precompile_combos import BwCombo, resolve_bw_combos
from tkv.kernels._precompile_latent_mqa import (
    latent_mqa_bake_entries,
    latent_mqa_geometry_from_model,
)
from tkv.kernels._precompile_mla import mla_bake_entries, mla_geometry_from_model
from tkv.kernels.jit_events import expect_builds
from tkv.route_spec import model_config, verify_widths

# Ensure CUDA_HOME is set for nvcc.
ensure_cuda_home()

# precompile.py is the OPPOSITE of strict mode — clear the guard env var
# even if the user has it set in the shell.
clear_no_jit()
# Every build here is the point, not a gap: keep the events, drop the WARNING.
expect_builds()


_BAKE_T0 = time.monotonic()

#: Model families whose full-attention layers carry a gated output even when
#: config.json omits the ``attn_output_gate`` flag (upstream keeps it private).
#: Qwen4-Exp and Qwen4-MoE share the gated Qwen-VL attention; both spellings
#: appear under ``model_type`` and ``text_config.model_type``.
_OUTPUT_GATED_MODEL_TYPES = frozenset(
    {"qwen4_exp", "qwen4_exp_text", "qwen4_moe", "qwen4_moe_text"}
)


def _begin(label: str) -> float:
    "Print a progress label and return its start time."
    print(f"[{time.monotonic() - _BAKE_T0:7.1f}s] {label}...", end=" ", flush=True)
    return time.monotonic()


def _ok(started: float) -> None:
    print(f"OK ({time.monotonic() - started:.1f}s)")


def _run_entries(entries, on_fail) -> None:
    "Build variant entries and report their outcomes."
    from tkv.kernels._bake_progress import visible_bake_progress
    from tkv.kernels._parallel_bake import run_bake_entries

    # The pool otherwise emits its per-task progress only at DEBUG, leaving
    # a cold batch silent until every variant has finished.
    with visible_bake_progress():
        outcomes = run_bake_entries(entries, label="precompile")
    for oc in outcomes:
        print(f"[{time.monotonic() - _BAKE_T0:7.1f}s] {oc.label}...", end=" ", flush=True)
        if oc.error is None:
            print(f"OK ({oc.elapsed_s:.1f}s)")
        else:
            on_fail(oc.error, oc.meta)


def _scan_layer_variants(
    model_path: str, head_dims: list[int], layer_types: list[str] | None
) -> list[tuple[int, int]]:
    "Find distinct attention geometries from model weights."
    import glob
    import re

    try:
        from safetensors import safe_open
    except ImportError:
        return []
    idx_files = glob.glob(os.path.join(model_path, "*.safetensors.index.json"))
    if not idx_files:
        return []
    with open(idx_files[0]) as f:
        idx = json.load(f)
    weight_map = idx.get("weight_map", {})
    # Map: head_dim -> set of num_kv_heads_total seen across layers of that kind.
    # When layer_types is given, we use it directly; otherwise we fall back to
    # picking the largest head_dim that divides out_dim (prefers global_head_dim
    # over head_dim when both divide, which is the right choice for Gemma 4).
    found: dict[int, set[int]] = {}
    shard_cache: dict[str, object] = {}
    layer_re = re.compile(r"layers\.(\d+)\.")
    try:
        for name, shard in weight_map.items():
            if "self_attn.k_proj.weight" not in name:
                continue
            if name.endswith("_scale") or name.endswith("_zero_point"):
                continue
            if shard not in shard_cache:
                shard_cache[shard] = safe_open(os.path.join(model_path, shard), framework="pt")
            f = shard_cache[shard]
            try:
                out_dim = int(f.get_slice(name).get_shape()[0])
            except Exception:
                continue
            m = layer_re.search(name)
            layer_idx = int(m.group(1)) if m else None
            # Determine head_dim for this layer.
            hd: int | None = None
            if layer_types and layer_idx is not None and layer_idx < len(layer_types):
                lt = layer_types[layer_idx]
                # Gemma 4 convention: "full_attention" → global_head_dim,
                # "sliding_attention" → head_dim.
                global_hd = max(head_dims) if len(head_dims) > 1 else head_dims[0]
                local_hd = min(head_dims)
                if "full" in lt.lower() and global_hd != local_hd:
                    hd = global_hd
                else:
                    hd = local_hd
                if out_dim % hd != 0:
                    hd = None  # layer_types hint didn't match; retry heuristic
            if hd is None:
                # Heuristic: prefer the LARGEST head_dim that divides out_dim.
                # This favors global_head_dim when out_dim is a multiple of both
                # (the ambiguous case for Gemma 4: 2048 is 256*8 AND 512*4).
                for candidate in sorted(head_dims, reverse=True):
                    if out_dim % candidate == 0:
                        hd = candidate
                        break
            if hd is None:
                continue  # Skip layer if no head_dim fits.
            n_kv = out_dim // hd
            found.setdefault(hd, set()).add(n_kv)
    finally:
        for f in shard_cache.values():
            try:
                f.__exit__(None, None, None)
            except Exception:
                pass
    # Flatten — emit every (head_dim, n_kv_total) pair observed.
    variants: list[tuple[int, int]] = []
    for hd in sorted(found.keys()):
        for n_kv in sorted(found[hd]):
            variants.append((hd, n_kv))
    return variants


def read_model_config(model_path: str):
    "Read attention geometries and query-head count from model config."
    cfg_path = os.path.join(model_path, "config.json")
    cfg = model_config(model_path)
    if cfg is None:
        sys.exit(f"ERROR: no readable config.json at {cfg_path}")

    head_dim = cfg.get("head_dim") or cfg.get("kv_channels")
    n_q = cfg.get("num_attention_heads")
    n_kv = cfg.get("num_key_value_heads") or n_q
    if head_dim is None:
        hidden = cfg.get("hidden_size")
        if hidden and n_q:
            head_dim = hidden // n_q
    if not (head_dim and n_q and n_kv):
        sys.exit(f"ERROR: could not derive head shapes from {cfg_path}")

    # Models like Gemma4 use different head_dim for sliding vs full attention.
    # global_head_dim is the full-attention head_dim (often larger).
    global_head_dim = cfg.get("global_head_dim")
    head_dims = [int(head_dim)]
    if global_head_dim and int(global_head_dim) != int(head_dim):
        head_dims.append(int(global_head_dim))

    # Scan weights to catch hetero num_kv_heads per layer type (Gemma 4 31B
    # has num_kv=16 for sliding-256 layers AND num_kv=4 for full-512 layers).
    # Disambiguate via layer_types when config provides it.
    layer_types = cfg.get("layer_types")
    variants = _scan_layer_variants(model_path, head_dims, layer_types)
    if not variants:
        # No weights to scan (a weightless attention shape, or names the scan does not
        # read): the config's own pairs, which carry the second layer kind's KV heads
        # (num_global_key_value_heads) instead of giving every head_dim the first kind's.
        from tkv.bundle.model_geometry import attention_variants

        variants = attention_variants(cfg)

    return variants, int(n_q)


def parse_args():
    "Parse command-line arguments for kernel precompilation."
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--model", required=True, help="Path to the HF model dir (reads config.json).")
    ap.add_argument(
        "--tensor-parallel-size",
        type=int,
        default=1,
        help="Tensor parallel degree (default 1). Used to shard num_kv_heads.",
    )
    # Bit-width parsing supports both uniform (int) and smart-quant
    # (float). For uniform mode we accept --k-bits / --v-bits as ints and
    # compile a single (k, v) combo. For smart-quant mode the raw
    # TKV_BITS env is a float (e.g. "4.5") and we defer combo enumeration
    # to _resolve_bw_combos which reads the calibration bundle.
    # Bit-width is declared ONLY via TKV_BITS; there is no per-side env
    # override (see tkv.runtime.calibration.resolve_declared_tkv_bits). The explicit
    # --k-bits / --v-bits CLI flags remain: this is an offline build tool, so
    # an operator may still ask it to precompile a specific (k, v) combo.
    raw_bits = tkv_flags().bits or "4"
    # Uniform default when the value is an int or the k<K>v<V> per-side form;
    # smart-quant combos are picked downstream from the bundle when the value
    # is a float string.
    asym_bits = parse_asymmetric_bits(raw_bits)
    if asym_bits is not None:
        default_k, default_v = asym_bits
    else:
        default_k = default_v = int(raw_bits) if "." not in raw_bits else 4
    ap.add_argument("--k-bits", type=int, default=default_k)
    ap.add_argument("--v-bits", type=int, default=default_v)
    ap.add_argument(
        "--num-spec-tokens",
        type=int,
        default=0,
        help=(
            "If >0, also pre-cache the MTP verification kernel at block_m = 1 + num_spec_tokens "
            "(MLA: at every block_m in 2..1 + num_spec_tokens)."
        ),
    )
    ap.add_argument(
        "--verify-rows",
        type=int,
        nargs="+",
        default=[],
        metavar="M",
        help=(
            "MLA: verify widths the serving engine also launches beyond 2..1+num_spec_tokens "
            "(a pass that verifies in fixed blocks of M rows, such as a drafter's shadow pass)."
        ),
    )
    ap.add_argument(
        "--print-marker-slug",
        action="store_true",
        help="Print the precompile cache-marker slug for this config and exit "
        "(consumed by docker/precompile-entrypoint.sh). No compilation.",
    )
    ap.add_argument(
        "--build-id",
        default="unknown",
        help="Image build id folded into the marker slug (entrypoint passes /etc/tkv_build_id).",
    )
    ap.add_argument(
        "--vq",
        default="auto",
        choices=("auto", "none", "k", "v", "both"),
        help=(
            "Which sides serve the group-2 VQ (vq2) codec. 'auto' (default) "
            "reads each side's kind from the calibration bundle named by "
            "TKV_CALIBRATION_FILE — correct whenever the bundle is present. "
            "An IMAGE build has no bundle mounted, so state the kinds "
            "explicitly there; vq2 compiles a different .so per side, and a "
            "scalar bake cache-MISSES every vq2 decode under TKV_NO_JIT=1."
        ),
    )
    ap.add_argument(
        "--ring",
        action=argparse.BooleanOptionalAction,
        default=None,
        help=(
            "Also bake the s8-ring decode builds (TQ_RING, the `_rg1` and `_rg2` .so's) beside "
            "the ring-off ones, for a deployment that attaches a ring "
            "(tkv.kernels.loaders.ring): a ring-on boot then JITs nothing. Layers "
            "without a ring (a drafter's) still load the ring-off builds. Unset "
            "(default): follow TKV_RECENT_RING, the flag the served boot reads to "
            "attach the ring, so a precompile run with the serving env bakes what "
            "that boot loads. --no-ring bakes ring-free regardless."
        ),
    )
    ap.add_argument(
        "--from-store",
        action="store_true",
        help=(
            "Build-time mode: bake every combo any allocation the store named by "
            "TKV_CALIBRATION_FILE can serve (each uniform width and every recorded "
            "smart-mix verdict), instead of the one TKV_BITS selects. Rotation "
            "states and ranges are still derived from the store and the model "
            "config; steps that need a live GPU are skipped."
        ),
    )
    ap.add_argument(
        "--store",
        default=None,
        help=(
            "The store --from-store bakes on: a file, or the name of one that ships "
            "with tkv (tkv.calibrations). Overrides TKV_CALIBRATION_FILE for this run, "
            "so one bake can plan several selectors each on its own store."
        ),
    )
    ap.add_argument(
        "--uniform-only",
        action="store_true",
        help=(
            "With --from-store: bake the store's uniform diagonal (each width it "
            "can serve, in its codec) and none of its smart-mix verdicts. The bake "
            "of an ATTENTION SHAPE rather than of a model: a verdict is one model's "
            "per-layer allocation, while the uniform widths are what any model of "
            "that shape serves on any store of the same codec rule."
        ),
    )
    ap.add_argument(
        "--every-codec",
        action="store_true",
        help=(
            "With --from-store: plan every codec state the codec rule "
            "(tkv.bundle.schema.codec_for_width) can serve a width in on ANY store, "
            "not the planning store's own: each width scalar, and in vq2 on each "
            "side whose width vq2 can serve (VQ2_SERVABLE_BIT_WIDTHS); the decode "
            "rotation fusions of an OSCAR basis and of an unrotated one, both "
            "primary. The plan of an ATTENTION SHAPE: its deployments name their "
            "own stores, whose vq2 entry and basis the planning store does not "
            "carry. Overrides --vq."
        ),
    )
    ap.add_argument(
        "--served",
        action="store_true",
        help=(
            "With --from-store: bake only the combos the declared TKV_BITS resolves "
            "to, as a served boot resolves it (an int or k<K>v<V> width in the "
            "store's codec with its scalar peer; a float budget's recorded "
            "allocation), not every width the store can serve. For a bake whose "
            "consumers all serve one declared width: a boot at another width "
            "compiles."
        ),
    )
    ap.add_argument(
        "--race",
        action="store_true",
        help=(
            "With --served: also bake every uniform pair the bit-allocation race at the "
            "declared TKV_BITS measures (tkv.runtime.smartmix.uniform_pairs: the same "
            "bytes spread otherwise over keys and values). A model calibrated on its "
            "first boot serves each of them once, whichever allocation wins."
        ),
    )
    ap.add_argument(
        "--headless",
        action="store_true",
        help=(
            "Skip the steps that need a live GPU (the Turbo prefill validation "
            "run) while still baking the nvcc-compiled kernels — for an image "
            "build without --from-store. The boot warms the prefill instead."
        ),
    )
    ap.add_argument(
        "--bypass",
        action="store_true",
        help=(
            "Plan/build the kernels a tkv-bypass boot loads (--kv-cache-dtype auto: raw 16-bit "
            "KV) instead of the codec's: the bypass-loader decode cells of the model's shape at "
            "--tensor-parallel-size, the MTP verify at --num-spec-tokens, and the shared "
            "helpers. Needs no calibration store; the bit-width flags do not apply. Exclusive "
            "with --from-store (tkv.kernels.precompile_bypass)."
        ),
    )
    args = ap.parse_args()
    if args.race and not args.served:
        ap.error("--race widens --served")
    if args.race:  # a race sweeps its decode arms on the card, so no published table narrows them
        os.environ.pop("TKV_BAKE_DECODE_CELLS", None)
    if args.bypass and (args.from_store or args.store):
        ap.error("--bypass plans the uncalibrated runtime; it excludes --from-store and --store")
    if args.store:
        _use_store(args.store)
    return args


def _use_store(store: str) -> None:
    "Select the calibration store used by this run."
    path = store
    if not os.path.isfile(path):
        from tkv import calibrations

        path = str(calibrations.path(store))
    os.environ["TKV_CALIBRATION_FILE"] = path


def _vq_override(spec: str) -> tuple[bool, bool] | None:
    "Parse the VQ option into per-side overrides."
    if spec == "auto":
        return None
    return (spec in ("k", "both"), spec in ("v", "both"))


def _resolve_bw_combos(args) -> list[BwCombo]:
    "Resolve bit-width and quantizer combinations to precompile."
    # getattr, not attribute access: compute_marker_slug is also called with
    # hand-built namespaces that carry no ``vq`` field, and an absent flag
    # means the bundle-derived default.
    if getattr(args, "from_store", False):
        from tkv.kernels._precompile_combos import store_servable_combos

        # --vq stays the store's rule unless stated: a shape bake states it.
        return store_servable_combos(
            uniform_only=getattr(args, "uniform_only", False),
            vq_override=_vq_override(getattr(args, "vq", "auto")),
            served=getattr(args, "served", False),
            race=getattr(args, "race", False),
            every_codec=getattr(args, "every_codec", False),
        )
    return resolve_bw_combos(args.k_bits, args.v_bits, _vq_override(getattr(args, "vq", "auto")))


def attention_layout(model_path: str) -> tuple[list[int], bool] | None:
    "Read attention layer IDs and sliding-window status from model config."
    cfg = model_config(model_path)
    if cfg is None:
        return None
    layer_types = cfg.get("layer_types")
    if layer_types:
        ids = [i for i, t in enumerate(layer_types) if "attention" in t and t != "linear_attention"]
        if not ids:
            return None
        return ids, any("sliding" in t or "chunked" in t for t in layer_types)
    n = cfg.get("num_hidden_layers")
    if not n:
        return None
    num_loops = max(1, int(cfg.get("num_loops") or 1))
    # Inkling 2 spells the window ``sliding_window_size`` and names the windowed layers
    # (``local_layer_ids``); a config that lists none has no sliding layer whatever its window.
    window = cfg.get("sliding_window") or cfg.get("sliding_window_size")
    switched_off = cfg.get("use_sliding_window") is False
    local = cfg.get("local_layer_ids")
    if local is not None and not local:
        switched_off = True
    return list(range(int(n) * num_loops)), bool(window) and not switched_off


def attention_score_mods(model_path: str) -> tuple[float, bool]:
    "Read the model's attention soft-cap and ALiBi settings."
    cfg = model_config(model_path)
    if cfg is None:
        return 0.0, False
    read = cfg.get
    softcap = float(read("attn_logit_softcapping") or 0.0)
    attn_config = read("attn_config") or {}
    alibi = bool(
        read("alibi")
        or read("use_alibi")
        or (isinstance(attn_config, dict) and attn_config.get("alibi"))
        or read("model_type") == "bloom"
    )
    return softcap, alibi


def attention_output_gated(model_path: str) -> bool:
    """Honor an explicit attention output gate setting and otherwise infer gating from the model family.

    Qwen4 defaults to gated output when the flag is absent.
    """
    try:
        with open(os.path.join(model_path, "config.json")) as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return False
    text = cfg.get("text_config", cfg)
    for scope in (text, cfg):
        if isinstance(scope, dict) and "attn_output_gate" in scope:
            return bool(scope["attn_output_gate"])
    return any(
        isinstance(scope, dict)
        and str(scope.get("model_type", "")).lower() in _OUTPUT_GATED_MODEL_TYPES
        for scope in (text, cfg)
    )


def _decode_fusions(args):
    "Resolve decode fusion variants required by the deployment."
    from tkv.runtime._attend_config import servable_decode_rotation_fusions
    from tkv.runtime.calibration import serving_oscar

    flags = tkv_flags()
    fold = flags.o_proj_fold and not attention_output_gated(args.model)
    if getattr(args, "every_codec", False):
        # An attention shape serves stores of either basis: the union of both
        # plans, a fusion primary where either basis's own layers reach it.
        out: dict = {}
        for oscar in (True, False):
            for fusion, primary in servable_decode_rotation_fusions(
                oscar_served=oscar,
                o_proj_fold=fold,
                both_fuse_q_rot=flags.precompile_both_variants,
            ):
                out[fusion] = out.get(fusion, False) or primary
        return list(out.items())
    return servable_decode_rotation_fusions(
        oscar_served=serving_oscar(),
        o_proj_fold=fold,
        both_fuse_q_rot=flags.precompile_both_variants,
    )


def _head_decode_fusions(fusions: dict, head_dim: int) -> dict:
    "Filter decode fusions for a layer's head dimension."
    if lane_dim(head_dim) == int(head_dim):
        return dict(fusions)
    out: dict = {}
    for fusion, primary in fusions.items():
        if fusion.fuse_oscar_q or fusion.fuse_oscar_out:
            continue
        unfused = fusion._replace(fuse_q_rot=False)
        out[unfused] = out.get(unfused, False) or bool(primary)
    return out


def compute_marker_slug(args) -> str:
    "Compute a cache marker for the kernels this configuration precompiles."
    combos = _resolve_bw_combos(args)
    flags = tkv_flags()
    parts = [
        args.build_id,
        args.model,
        str(args.tensor_parallel_size),
        str(args.num_spec_tokens),
        *(
            [f"verify_rows={sorted(set(args.verify_rows))}"]
            if getattr(args, "verify_rows", None)
            else []
        ),
        "combos=" + ",".join(c.tag for c in combos),
        "fusions=" + ",".join("".join(str(int(b)) for b in f) for f, _ in _decode_fusions(args)),
        f"swa={int(_bakes_swa(args.model))}",
        # The ring builds are a whole family: a ring-free bake's marker must not
        # satisfy a ring-on boot.
        f"ring={int(_bakes_ring(args))}",
        *_score_mod_marker(args.model),
        f"from_store={int(getattr(args, 'from_store', False))}",
        *(["served=1"] if getattr(args, "served", False) else []),
        *(["bypass=1"] if getattr(args, "bypass", False) else []),
        f"k_nc={int(flags.k_nc)}",
        f"cold={int(flags.cold_enable)}",
        f"both={int(flags.precompile_both_variants)}",
        # The prefill engine is always Turbo; the constant keeps existing
        # markers valid.
        "prefill=turbo",
        f"turbo_attn_int8={int(flags.prefill_int8)}",
    ]
    return hashlib.md5(":".join(parts).encode()).hexdigest()[:12]


def attention_rel_bias(model_path: str) -> bool:
    """Whether the model's attention adds a low-rank relative-position bias (``d_rel`` and
    ``rel_extent`` in its text config), a build parameter of its decode and verify kernels.

    The kernels are built for rank ``tkv.rel_bias.REL_BIAS_RANK`` only; another rank is refused
    here, before a bake would name kernels that cannot serve the model.
    """
    rank = (model_config(model_path) or {}).get("d_rel")
    if not rank:
        return False
    from tkv.rel_bias import REL_BIAS_RANK

    if int(rank) != REL_BIAS_RANK:
        raise ValueError(
            f"{model_path}: d_rel={rank}; the relative-bias kernels are built for rank "
            f"{REL_BIAS_RANK} only"
        )
    return True


def score_mod_build_kwargs(model_path: str) -> dict:
    """The score-modifier build axes of a model's decode and verify kernels, as the keyword
    arguments their module getters and compile-argument builders take: only the axes the model
    has. The one definition every tool that plans or builds a model's kernels spreads into its
    calls (``**``), so an axis added here reaches the bake, the served-kernel compile and the CI
    selectors together."""
    softcap, alibi = attention_score_mods(model_path)
    return {
        **({"softcap": softcap} if softcap else {}),
        **({"alibi": True} if alibi else {}),
        **({"relbias": True} if attention_rel_bias(model_path) else {}),
    }


def _score_mod_marker(model_path: str) -> list[str]:
    "Return cache-marker parts for attention score modifiers."
    softcap, alibi = attention_score_mods(model_path)
    return [
        *([f"softcap={softcap}"] if softcap else []),
        *(["alibi=1"] if alibi else []),
        *(["relbias=1"] if attention_rel_bias(model_path) else []),
    ]


def _bakes_ring(args) -> bool:
    "Determine whether to bake ring-enabled decode kernels."
    ring = getattr(args, "ring", None)
    return bool(tkv_flags().recent_ring) if ring is None else bool(ring)


def _bakes_swa(model_path: str) -> bool:
    """Sliding-window split-K is baked unless the config declares no sliding layer."""
    layout = attention_layout(model_path)
    return True if layout is None else layout[1]


def sliding_head_dims(model_path: str, head_dims: list[int]) -> set[int]:
    "Return head dimensions that include sliding-window layers."
    cfg = model_config(model_path)
    if cfg is None:
        return set(head_dims)
    wide = cfg.get("global_head_dim")
    kinds = cfg.get("layer_types") or []
    split = (
        wide
        and len(set(head_dims)) > 1
        and any("sliding" in k for k in kinds)
        and any("full" in k for k in kinds)
    )
    return {min(head_dims)} if split else set(head_dims)


def _print_cache_footer() -> None:
    # The generation directory these kernels actually landed in, not the
    # default root: TORCH_EXTENSIONS_DIR moves it, and the operator who reads
    # this line is about to go look.
    from tkv.kernels._jit_common import _ext_root

    try:
        cache_dir = _ext_root()
    except Exception:
        cache_dir = os.path.expanduser("~/.cache/torch_extensions/")
    print(f"\nDone. Kernels cached in: {cache_dir}")
    print("\nTo enforce no-JIT at serve time, set TKV_NO_JIT=1.")


def _bake_latent_mqa(args, geom) -> None:
    "Build latent-MQA kernel variants for the deployment."
    entries = latent_mqa_bake_entries(geom)
    nope = geom.head_dim - geom.rope_head_dim
    print("=== TKV precompile (latent MQA) ===")
    print(f"  model:           {args.model}")
    print(
        f"  latent:          {geom.head_dim} = {nope} NoPE + {geom.rope_head_dim} "
        f"RoPE, FP8 group {geom.kv_group}"
    )
    print(f"  query heads:     {geom.num_heads} per rank (TP={args.tensor_parallel_size})")
    print(f"  pool spans:      {list(geom.pool_spans)}")
    print(
        f"  indexer:         head_dim {geom.index_head_dim}, FP4 group "
        f"{geom.fp4_group}, top-k {geom.index_topk}"
    )
    print(f"  → {len(entries)} kernel variants")
    print()

    def _on_fail(e: Exception, cache_name: str) -> None:
        print(f"FAIL ({type(e).__name__}: {e}) — {cache_name}")
        sys.exit(2)

    _run_entries([(e.label, e.build, e.cache_name) for e in entries], _on_fail)


def _bake_mla(args, geom) -> None:
    "Build MLA kernel variants for the deployment."
    k_bits = sorted({c.k_bits for c in _resolve_bw_combos(args)})
    block_ms = list(verify_widths(args.num_spec_tokens, getattr(args, "verify_rows", ())))
    from tkv.kernels._jit_common import resolve_archs

    entries = mla_bake_entries(geom, k_bits=k_bits, block_ms=block_ms, target_archs=resolve_archs())
    print("=== TKV precompile (MLA) ===")
    print(f"  model:           {args.model}")
    print(f"  latent:          {geom.kv_lora_rank} NoPE + {geom.qk_rope_head_dim} RoPE")
    print(f"  query heads:     {geom.num_heads} per rank (TP={args.tensor_parallel_size})")
    print(f"  codec widths:    {k_bits}")
    print(f"  verify rows:     {block_ms or 'none'}")
    print(f"  → {len(entries)} kernel variants")
    print()

    def _on_fail(e: Exception, cache_name: str) -> None:
        print(f"FAIL ({type(e).__name__}: {e}) — {cache_name}")
        sys.exit(2)

    _run_entries([(e.label, e.build, e.cache_name) for e in entries], _on_fail)


def _bake_sparse_indexer(args) -> None:
    "Build the sparse top-k kernels of a model whose config declares a sparse-attention indexer."
    from tkv.kernels._precompile_sparse_index import declares_sparse_indexer, sparse_indexer_entry

    if not declares_sparse_indexer(args.model):
        return
    label, cache_name, build = sparse_indexer_entry()

    def _on_fail(e: Exception, name: str) -> None:
        print(f"FAIL ({type(e).__name__}: {e}) — {name}")
        sys.exit(2)

    _run_entries([(label, build, cache_name)], _on_fail)


def _bake_page_metadata() -> None:
    "Build the CUDA page-metadata helper."
    from tkv.kernels.page_metadata import _get_cuda_module

    _t_entry = _begin("  page metadata")
    try:
        _get_cuda_module()
        _ok(_t_entry)
    except Exception as e:
        print(f"FAIL ({type(e).__name__}: {e})")
        sys.exit(2)


def _bake_prefill_split_combine(args) -> None:
    "Build split-KV combine kernels for prefill."
    del args  # the module has no per-deployment axis

    # The launch pipeline these modules run from is page-metadata's too, and
    # every bake builds that (_bake_page_metadata).
    from tkv.kernels.cuda_prefill_split_combine import THREAD_WIDTHS, _get_module

    for threads in THREAD_WIDTHS:
        _t_entry = _begin(f"  prefill split-combine t{threads}")
        try:
            _get_module(threads=threads)
            _ok(_t_entry)
        except Exception as e:
            print(f"FAIL ({type(e).__name__}: {e})")
            sys.exit(2)


def _bake_rows_matmul() -> None:
    "Build the kernel of the codec's basis changes; every deployment launches it."
    from tkv.kernels.cuda_rows_matmul import _get_module

    _t_entry = _begin("  row matmul")
    try:
        _get_module()
        _ok(_t_entry)
    except Exception as e:
        print(f"FAIL ({type(e).__name__}: {e})")
        sys.exit(2)


def _compact_verify_entries(args, per_variant, combos):
    """Plan the compact verify arms that the boot race can request."""
    from functools import partial

    from tkv.kernels.turbo_attn_decode import build_capabilities

    widths = verify_widths(args.num_spec_tokens, getattr(args, "verify_rows", ()))
    if (
        not tkv_flags().prefill_int8
        or not {2, 3, 4, 6, 8, 16}.intersection(widths)
        or BwCombo(4, 4, True, True) not in combos
        or not any(cap == (8, 9) or cap >= (12, 0) for cap in build_capabilities())
    ):
        return []
    from tkv.kernels.cuda.prefill.compact_launch import compile_compact

    # The cache page size is chosen at boot. The ring and verify width
    # are launch arguments, so each of the two layouts needs one build.
    return [
        (f"  compact verify D{dim} page={page}", partial(compile_compact, dim, page), None)
        for dim, _vec, hkv, gqa in per_variant
        if dim in (128, 256) and hkv == 2 and hkv * gqa * dim == 4096
        for page in (4, 128)
    ]


def _bake_prefill_bf16(args, head_dims: set[int]) -> None:
    """Build the prefill kernel over bf16 keys and values (a prompt's first chunk, and a bf16 cache), and over
    stored ones at the head sizes the int8 prefill does not serve."""
    from functools import partial

    import torch

    from tkv.kernels.cuda.prefill import bf16_stored, turbo_attn_int8
    from tkv.kernels.cuda.prefill.turbo_attn_bf16_paged import (
        KV_FMT_STORED,
        SUPPORTED_HEAD_DIMS,
        _get_module,
    )

    mods = score_mod_build_kwargs(args.model) if getattr(args, "model", None) else {}
    build = {"softcap": bool(mods.get("softcap")), "alibi": bool(mods.get("alibi"))}

    stored = [
        (
            f"  prefill bf16 D{d} over stored {combo.tag}",
            partial(
                _get_module, head_dim=d, kv_fmt=KV_FMT_STORED, k_bits=combo.k_bits, v_bits=combo.v_bits,
                k_pairs=bool(combo.vq_k), v_pairs=bool(combo.vq_v), **build,
            ),
            None,
        )
        for d in bf16_stored.HEAD_DIMS
        if d in head_dims and d not in turbo_attn_int8.HEAD_DIMS
        for combo in _resolve_bw_combos(args)
        if bf16_stored.unsupported_reason(
            head_dim=d, k_bits=combo.k_bits, v_bits=combo.v_bits, vq_mode_k=bool(combo.vq_k),
            vq_mode_v=bool(combo.vq_v), q_dtype=torch.bfloat16,
        ) is None
    ]  # fmt: skip

    def _fail(e: Exception, _meta) -> None:
        print(f"FAIL ({type(e).__name__}: {e})")
        sys.exit(2)

    _run_entries(
        [
            (f"  prefill bf16 D{d}", partial(_get_module, head_dim=d, **build), None)
            for d in SUPPORTED_HEAD_DIMS
            if d in head_dims
        ]
        + stored,
        _fail,
    )


def _bake_prefill_turbo_attn_int8(args, head_dims: set[int] | None = None) -> None:
    "Build served turbo_attn_int8 prefill kernel variants when enabled."
    flags = tkv_flags()
    if not flags.prefill_int8:
        return
    from tkv.kernels._precompile_sparse_index import declares_sparse_indexer
    from tkv.kernels.cuda.prefill.turbo_attn_int8 import (
        HEAD_DIMS,
        _module,
        p_scale_overrides,
        served_builds,
    )

    # The P-scale ablation flags pin a tile outside SERVED_TILES, and the bake
    # is what makes TKV_NO_JIT=1 viable at all, so an arm has to be baked as
    # the arm -- not as the default whose name it would otherwise reuse. Empty
    # unless a flag is set, which leaves the shipped bake unchanged.
    _p_over = p_scale_overrides()
    combos = _resolve_bw_combos(args)
    # The model's logit soft-cap / ALiBi are build axes of the int8 prefill
    # too: the launcher names them on every call of a model that has them.
    model = getattr(args, "model", None)
    softcap, alibi = attention_score_mods(model) if model else (0.0, False)
    relbias = attention_rel_bias(model) if model else False
    sparse = declares_sparse_indexer(model) if model else False
    # Only the head dims this model's attention layers have: a launch is
    # named by its head dim, so another dim's module is never requested.
    served_dims = [d for d in HEAD_DIMS if head_dims is None or d in head_dims]
    from functools import partial

    # Each module is its own translation unit and build dir, so the set is
    # built as one concurrent group, like the decode variants.
    entries = [
        (
            f"  prefill turbo_attn_int8 D{head_dim} {combo.tag} "
            f"{'+'.join(k for k in ('sparse', 'vref', 'predec', 'ring') if tile.get(k)) or 'default'} "
            f"m{tile['tile_m']} "
            f"g{tile['seqgrid']} dec{k_dec}{v_dec}",
            partial(_module, head_dim, combo.k_bits, combo.v_bits, tile, k_dec=k_dec, v_dec=v_dec),
            None,
        )
        for head_dim in served_dims
        for combo in combos
        for tile, k_dec, v_dec in served_builds(
            combo.k_bits,
            combo.v_bits,
            combo.vq_k,
            combo.vq_v,
            softcap=bool(softcap),
            alibi=alibi,
            relbias=relbias,
            ring=_bakes_ring(args),
            head_dim=head_dim,
            overrides=_p_over,
            sparse=sparse,
        )
    ]

    def _fail(e: Exception, _meta) -> None:
        print(f"FAIL ({type(e).__name__}: {e})")
        sys.exit(2)

    _run_entries(entries, _fail)


def _bypass_main(args, per_variant) -> None:
    "Plan or build the modules a tkv-bypass boot loads (see ``precompile_bypass``)."
    swa_dims = sliding_head_dims(args.model, [hd for hd, _, _, _ in per_variant])
    sliding = _bakes_swa(args.model)
    shapes = [
        precompile_bypass.shape_of(hd, gqa, sliding=sliding and hd in swa_dims)
        for hd, _vs, _nkl, gqa in per_variant
    ]
    entries = precompile_bypass.entries(
        shapes,
        spec_tokens=args.num_spec_tokens,
        arch=precompile_bypass.build_arch(),
        score_mod=score_mod_build_kwargs(args.model),
    )
    print("=== TKV precompile (bypass) ===")
    print(f"  model:           {args.model}")
    print(f"  TP size:         {args.tensor_parallel_size}")
    print(f"  shapes:          {[tuple(s) for s in shapes]}")
    print(f"  num_spec_tokens: {args.num_spec_tokens}")
    print(f"  → {len(entries)} kernel variants")

    def _fail(e: Exception, _meta) -> None:
        print(f"FAIL ({type(e).__name__}: {e})")
        sys.exit(2)

    _run_entries(entries, _fail)
    _bake_prefill_split_combine(args)
    _bake_sparse_indexer(args)
    _bake_page_metadata()
    _bake_rows_matmul()
    _print_cache_footer()


def main():
    "Precompile kernel variants required by the model."
    args = parse_args()
    from tkv.kernels.turbo_attn_decode import codec_decode_shape

    # Marker-slug mode: print and exit before ANY model/CUDA work. The
    # entrypoint calls this with the exact same --model/--tp/--spec it
    # would pass to the real bake, possibly before validating that the
    # model dir exists — the slug only hashes the config strings.
    if args.print_marker_slug:
        print(compute_marker_slug(args))
        return

    geom = latent_mqa_geometry_from_model(
        args.model, tensor_parallel_size=args.tensor_parallel_size
    )
    if args.bypass and (
        geom is not None
        or mla_geometry_from_model(args.model, tensor_parallel_size=args.tensor_parallel_size)
    ):
        sys.exit(
            "ERROR: --bypass plans the per-head split-K bypass runtime; this model's "
            "latent/MLA attention serves through its own loaders (tkv.runtime.bypass_latent_mqa)"
        )
    if geom is not None:
        _bake_latent_mqa(args, geom)
        _bake_page_metadata()
        _bake_rows_matmul()
        _print_cache_footer()
        return

    mla = mla_geometry_from_model(args.model, tensor_parallel_size=args.tensor_parallel_size)
    if mla is not None:
        _bake_mla(args, mla)
        _bake_page_metadata()
        _bake_rows_matmul()
        _bake_prefill_split_combine(args)
        _print_cache_footer()
        return

    variants, n_q = read_model_config(args.model)

    # Tensor parallelism shards heads across ranks.
    if n_q % args.tensor_parallel_size != 0:
        sys.exit(
            f"ERROR: num_attention_heads ({n_q}) is not divisible "
            f"by tensor_parallel_size ({args.tensor_parallel_size})"
        )
    n_q_local = n_q // args.tensor_parallel_size

    # Sanity-check every observed (head_dim, n_kv) variant is TP-divisible
    # and head_dim is 32-aligned. Fail fast with a clear error listing which.
    per_variant = []  # list of (head_dim, vec_size, n_kv_local, gqa_ratio)
    for head_dim, n_kv in variants:
        if head_dim % 32 != 0 and not is_exact_head(head_dim):
            sys.exit(
                f"ERROR: head_dim ({head_dim}) must be a multiple of 32 or one the codec "
                f"stores exactly ({EXACT_HEAD_DIMS})"
            )
        if n_kv % args.tensor_parallel_size != 0:
            sys.exit(
                f"ERROR: num_key_value_heads ({n_kv}) for head_dim="
                f"{head_dim} is not divisible by tensor_parallel_size "
                f"({args.tensor_parallel_size})"
            )
        n_kv_local = n_kv // args.tensor_parallel_size
        if n_q_local % n_kv_local != 0:
            sys.exit(
                f"ERROR: per-rank num_attention_heads ({n_q_local}) is "
                f"not divisible by per-rank num_key_value_heads "
                f"({n_kv_local}) for head_dim={head_dim}"
            )
        per_variant.append(
            (head_dim, codec_decode_shape(head_dim)[0], n_kv_local, n_q_local // n_kv_local)
        )

    if args.bypass:
        _bypass_main(args, per_variant)
        return

    bw_combos = _resolve_bw_combos(args)

    # Match backend.py defaults so the kernels we compile here are
    # the ones the engine will request at runtime. Backend reads
    # TKV_K_NC (default "1"). Lloyd-Max K is the only supported path.
    k_nc = tkv_flags().k_nc

    # Models like Gemma4 have multiple (head_dim, num_kv_heads) combinations
    # (e.g. 256/16 sliding + 512/4 full). Each combo is a distinct set of
    # compiled kernels.
    print("=== TKV precompile ===")
    print(f"  model:           {args.model}")
    print(
        f"  variants:        {[(hd, n_kv_local * args.tensor_parallel_size) for hd, _, n_kv_local, _ in per_variant]}"
    )
    print(f"  num_q_heads:     {n_q} (per rank: {n_q_local})")
    print(f"  TP size:         {args.tensor_parallel_size}")
    for hd, vs, nkl, gr in per_variant:
        print(f"    head_dim={hd}: vec_size={vs}, n_kv_per_rank={nkl}, gqa_ratio={gr}")
    if len(bw_combos) == 1:
        _c = bw_combos[0]
        print(f"  K bit width:     {_c.k_bits}  ({'vq2' if _c.vq_k else 'lloyd'})")
        print(f"  V bit width:     {_c.v_bits}  ({'vq2' if _c.vq_v else 'lloyd'})")
    else:
        _flags = tkv_flags()
        print(
            f"  combos: {[c.tag for c in bw_combos]}  "
            f"(TKV_BITS={_flags.bits!r}, "
            f"bundle={_flags.calibration_file})"
        )
    print(f"  num_spec_tokens: {args.num_spec_tokens}")
    print(f"  K_NC:            {k_nc}  (TKV_K_NC)")
    n_variants = len(per_variant)
    # Note: the per-variant flag fan-out (fuse_q_rot × emit_aging_scores ×
    # emit_lse) is computed below after the env reads; the count printed
    # here is only the per-shape count.
    print(
        f"  → {n_variants} split-K-shape + {n_variants} compress-store "
        f"(× flag variants below; + MTP-splitk per-spec-token shape)"
    )
    print(
        "  This is a real, expected one-time nvcc/cutlass compile — not a "
        "hang. Each variant below prints its own OK (Ns) timing as it "
        "finishes; the cache persists across container restarts if "
        "TKV_CACHE_DIR / torch_extensions is a mounted volume, so this "
        "cost is paid once per machine, not once per boot. To skip it "
        "entirely, use a TKV_BAKE=1 image — see README.md's 'First boot "
        "on a new machine' section."
    )
    print()

    # Variant matrix the runtime will actually request:
    #
    # fusion      (fuse_q_rot, fuse_oscar_q, fuse_oscar_out), each a .so name
    #             tag. Resolved by _decode_fusions from the runtime's own
    #             per-layer resolvers — see its docstring.
    # emit_lse    Not a build axis: every build carries each split-K reduce both
    #             with and without the LSE write, and the launch takes the form the
    #             caller's lse_out asks for (tq_host::reduce_role).
    # emit_aging_scores  Aging-scores emit variant — kernel writes per-key
    #             attention mass into ``aging_scores_out``. Built only
    #             when TKV_COLD_ENABLE=1 (build-time flag); off by
    #             default since the kernel hook is consumer-driven (e.g.
    #             arbi-serve cold-tier). When omitted, the variant is
    #             JIT-compiled on first cold-tier-enabled run.
    # The rotation-fusion axes (fuse_q_rot / fuse_oscar_q / fuse_oscar_out)
    # come from the runtime's own per-layer resolvers, walked over every
    # layer state this store permits — see _decode_fusions.
    primary_of = dict(_decode_fusions(args))
    bake_swa = _bakes_swa(args.model)
    swa_dims = sliding_head_dims(args.model, [hd for hd, _, _, _ in per_variant])
    # The model's own logit soft-cap / ALiBi: build parameters of every decode
    # and verify kernel below, named only where the model has them.
    score_mod = score_mod_build_kwargs(args.model)
    from tkv.kernels._precompile_sparse_index import declares_sparse_indexer

    _page_mask = declares_sparse_indexer(args.model)
    # A relative-bias model serves its bias in two forms (factors and a table, or per-distance values), each a
    # build of its own: every decode and verify build below is baked in both, because a deployment warms both.
    score_forms = (
        [score_mod, {**score_mod, "relbias": 2}] if score_mod.get("relbias") else [score_mod]
    )
    if not bake_swa:
        print("  sliding-window split-K: skipped (the model config declares no sliding layer)")

    ring_variants = [False, True] if _bakes_ring(args) else [False]

    cold_enabled = tkv_flags().cold_enable
    ag_variants = [False, True] if cold_enabled else [False]

    # Every nvcc-only variant the walk below names is collected here and built
    # as ONE concurrent group after it: built per (combo, fusion, lse) group the
    # pool drained to its slowest member between groups, and the serial
    # compress-store / SWA / MTP builds ran one core at a time.
    from functools import partial

    pending: list = _compact_verify_entries(args, per_variant, bw_combos)

    def _on_pending_fail(e: Exception, fusion) -> None:
        if fusion is None or primary_of.get(fusion, True):
            print(f"FAIL ({type(e).__name__}: {e})")
            sys.exit(2)
        print(
            f"WARN ({type(e).__name__}: {e}) — rollback variant {fusion} "
            f"only; it will be unavailable under TKV_NO_JIT=1, but this "
            f"config's production fusions are unaffected."
        )

    for _combo in bw_combos:
        k_bw, v_bw, vq_k, vq_v = _combo
        if len(bw_combos) > 1:
            print()
            print(f"=== combo {_combo.tag} ===")
        for head_dim, vec_size, n_kv_local, gqa_ratio in per_variant:
            if n_variants > 1:
                print(
                    f"--- head_dim={head_dim}, n_kv_per_rank={n_kv_local}, "
                    f"gqa={gqa_ratio} (vec_size={vec_size}) ---"
                )

            # A compile failure on a PRIMARY fusion -- one the store's own
            # layer state reaches -- aborts the precompile. A rollback-only
            # fusion warns and continues: this config never requests it, so
            # its failure must not take down the serving startup
            # (_on_pending_fail).
            def _flag_tag(fusion, ag, vq_k=vq_k, vq_v=vq_v):
                parts = ["fused" if fusion.fuse_q_rot else "legacy"]
                if fusion.fuse_oscar_q:
                    parts.append("oq")
                if fusion.fuse_oscar_out:
                    parts.append("oo")
                if ag:
                    parts.append("ag")
                if vq_k or vq_v:
                    parts.append(f"vq{int(vq_k)}{int(vq_v)}")
                return ",".join(parts)

            # One .so per (TILE_TOKENS, MIN_BLOCKS_PER_SM) the dispatch can
            # launch, with the build flags it launches under -- both read
            # from decode_variant_grid, which takes them from the sweep's
            # ladder and the dispatch's resolvers. Any selectable variant
            # missing here compiles on its first request.
            from tkv.kernels.decode_variant_grid import cell_ring_builds, decode_pick_axes
            from tkv.kernels.turbo_attn_decode import (
                resolve_decode_variant_flags,
                swa_decode_variant_flags,
            )

            _sh, _rc, _pf = resolve_decode_variant_flags(vec_size)
            _swa_sh, _swa_rc, _swa_pf = swa_decode_variant_flags()

            # The codec decode build's logical width, and the fusions and ring
            # a layer of this head can request (a head that is not a power of
            # two takes neither the fused Q rotation nor the ring).
            _logical = codec_decode_shape(head_dim)[1]
            _fusions = _head_decode_fusions(primary_of, head_dim)
            primary_of.update({f: p for f, p in _fusions.items() if p or f not in primary_of})
            _rings = ring_variants if lane_dim(head_dim) == head_dim else [False]
            for fusion, ag, rg in itertools.product(_fusions, ag_variants, _rings):
                tag = _flag_tag(fusion, ag) + (",ring" if rg else "")
                # ── Unified split-K (BLOCK_M=1, FullAttention) ───────────────
                # Production single-token decode entry — all
                # ``tq_splitk_batch_decode`` callers route here.
                # One .so per (cell, tile_tokens, min_blocks, hpw)
                # since the autotune table picks per-batch.
                from tkv.kernels.turbo_attn_decode import (
                    _RANGE_FULL,
                    _get_unified_splitk_module,
                )

                # A model with a score modifier also loads the PLAIN full-range build: the
                # boot's warm-autotune tuning core (tkv.runtime._autotune_precompile) is a
                # stub that carries no soft-cap, ALiBi or relative bias, and builds and times
                # the plain ladder through compile_decode_and_cs. Only the no-aging,
                # arm, the one that core launches.
                _mod_sets = [*score_forms, {}] if score_mod and not ag else score_forms
                _entries = [
                    (
                        f"  unified-split-K (full) g{gqa_ratio} v{vec_size} "
                        f"k{k_bw} v{v_bw} m1 tt{tt} mb{mb} hpw{hpw} ({tag})"
                        + (" [window ring]" if _rb == 2 else "")
                        + ("" if mods else " [tuning core, no score mod]"),
                        partial(
                            _get_unified_splitk_module,
                            gqa_ratio,
                            vec_size,
                            k_bw,
                            v_bw,
                            range_policy=_RANGE_FULL,
                            emit_aging_scores=ag,
                            **fusion._asdict(),
                            tile_tokens=int(tt),
                            min_blocks_per_sm=int(mb),
                            hpw=int(hpw),
                            smem_half=_sh,
                            reduce_nchunk=_rc,
                            prefetch=_pf,
                            vq_mode_k=vq_k,
                            vq_mode_v=vq_v,
                            ring=_rb,
                            logical_head_dim=_logical,
                            **mods,
                        ),
                        fusion,
                    )
                    for mods in _mod_sets
                    for tt, mb, hpw in decode_pick_axes(
                        vec_size, gqa_ratio=gqa_ratio, emit_aging_scores=bool(ag)
                    )
                    for _rb in cell_ring_builds(
                        rg,
                        gqa_ratio,
                        vec_size,
                        k_bw,
                        v_bw,
                        tile_tokens=int(tt),
                        hpw=int(hpw),
                        smem_half=_sh,
                        fuse_q_rot=fusion.fuse_q_rot,
                        emit_aging_scores=bool(ag),
                    )
                ]
                pending.extend(_entries)

                # ── Unified split-K (BLOCK_M=1, SWA, only ag=False) ──────────
                # The SWA path doesn't emit aging scores; only build
                # it for the no-aging arm. fuse_q_rot fans
                # out so runtime requests don't miss the cache.
                if not ag and bake_swa and head_dim in swa_dims:
                    from tkv.kernels._swa_direct_gate import swa_direct_baked
                    from tkv.kernels.turbo_attn_decode import _RANGE_SWA

                    for swa_tt, swa_mb, swa_hpw in decode_pick_axes(
                        vec_size, sliding_window=1, gqa_ratio=gqa_ratio
                    ):
                        label = (
                            f"  unified-split-K (swa)  g{gqa_ratio} v{vec_size} "
                            f"k{k_bw} v{v_bw} m1 tt{swa_tt} mb{swa_mb} hpw{swa_hpw} ({tag})"
                        )
                        pending.extend(
                            (
                                label,
                                partial(
                                    _get_unified_splitk_module,
                                    gqa_ratio,
                                    vec_size,
                                    k_bw,
                                    v_bw,
                                    range_policy=_RANGE_SWA,
                                    emit_aging_scores=False,
                                    **fusion._asdict(),
                                    tile_tokens=int(swa_tt),
                                    min_blocks_per_sm=int(swa_mb),
                                    hpw=int(swa_hpw),
                                    smem_half=_swa_sh,
                                    reduce_nchunk=_swa_rc,
                                    prefetch=_swa_pf,
                                    vq_mode_k=vq_k,
                                    vq_mode_v=vq_v,
                                    ring=_rb,
                                    logical_head_dim=_logical,
                                    **_form,
                                    **_direct,
                                ),
                                fusion,
                            )
                            for _form in score_forms
                            for _rb in cell_ring_builds(
                                rg,
                                gqa_ratio,
                                vec_size,
                                k_bw,
                                v_bw,
                                tile_tokens=int(swa_tt),
                                hpw=int(swa_hpw),
                                smem_half=_swa_sh,
                                fuse_q_rot=fusion.fuse_q_rot,
                            )
                            for _direct in (
                                ({}, {"swa_direct": True})
                                if swa_direct_baked(
                                    gqa_ratio=gqa_ratio,
                                    vec_size=vec_size,
                                    k_bit_width=k_bw,
                                    v_bit_width=v_bw,
                                    vq_mode_k=vq_k,
                                    vq_mode_v=vq_v,
                                    ring=_rb,
                                    **fusion._asdict(),
                                    tile_tokens=int(swa_tt),
                                    hpw=int(swa_hpw),
                                    logical_head_dim=_logical,
                                    **_form,
                                )
                                else ({},)
                            )
                        )

                # ── Split-K MTP (block_m = 1 + num_spec_tokens) ──────────────
                # A vq combo needs its own bake here: the runtime
                # dispatch (tkv.kernels.turbo_attn_decode) resolves
                # a vq-tagged cache key for the MTP module
                # (..._vqk{0,1}_vqv{0,1}), the same as the swa/full
                # split-K precompile above already accounts for.
                # ``_get_unified_splitk_mtp_module`` takes
                # vq_mode_k/vq_mode_v and compiles a genuinely distinct
                # kernel, so a bake that skipped the vq arm here would
                # leave every vq2+MTP combo uncovered and TKV_NO_JIT=1
                # serving would fail on the first spec-decode verify
                # step.
                if args.num_spec_tokens > 0:
                    from tkv.kernels.turbo_attn_decode import (
                        build_capabilities,
                        mtp_block_m_ceiling,
                        mtp_reduce_nwarps_candidates,
                        mtp_row_tile_for_shape,
                        mtp_tile_tokens_candidates,
                        mtp_verify_row_tile,
                        verify_bake_builds,
                    )

                    mtp_bm = 1 + args.num_spec_tokens
                    _bm_ceil = mtp_block_m_ceiling()
                    if 2 <= mtp_bm <= _bm_ceil:
                        # tile_tokens / reduce_nwarps MUST equal
                        # what the runtime MTP dispatch resolves, or
                        # the baked .so key drifts and verify re-JITs
                        # on first use.
                        from tkv.kernels.bake_grid import plan_route_spec, verify_q_rot_builds
                        from tkv.kernels.verify_shape import mixed_verify_oscar_outs

                        _tts = mtp_tile_tokens_candidates(mtp_bm, gqa_ratio, vec_size)
                        for mtp_tt, rw, mods in itertools.product(
                            _tts, mtp_reduce_nwarps_candidates(), _mod_sets
                        ):
                            # row_tile is a compile key resolved FROM
                            # tile_tokens; omitting it bakes
                            # row_tile=block_m while the dispatch asks
                            # for the shape-derived pick, and the first
                            # verify re-JITs.
                            _rt = mtp_verify_row_tile(
                                mtp_row_tile_for_shape(
                                    mtp_bm, gqa_ratio, vec_size, mtp_tt, k_bw, v_bw
                                ),
                                mtp_bm,
                                gqa_ratio,
                                vec_size,
                                mtp_tt,
                                loader_kind="codec",
                                emit_aging_scores=bool(ag),
                                ring=int(rg),
                            )
                            # A card's stream-K verify (and its arithmetic) is a build of its own,
                            # and so is the unfused output a mixed step launches.
                            _oos = mixed_verify_oscar_outs(
                                fusion.fuse_oscar_out, mtp_bm, relbias=bool(mods.get("relbias"))
                            )
                            _spec = plan_route_spec(
                                head_dim,
                                n_kv_local,
                                n_kv_local * gqa_ratio,
                                k_bw,
                                v_bw,
                                vq_mode_k=vq_k,
                                vq_mode_v=vq_v,
                                fused_oscar=fusion.fuse_oscar_q or fusion.fuse_oscar_out,
                                relbias=bool(mods.get("relbias")),
                            )
                            _fqs = verify_q_rot_builds(_spec, mtp_bm, fusion.fuse_q_rot)
                            _builds = [
                                (_fq, _oo, *_b)
                                for _fq in _fqs
                                for _oo in _oos
                                for _b in verify_bake_builds(
                                    _rt,
                                    mtp_bm,
                                    gqa_ratio,
                                    vec_size,
                                    k_bw,
                                    v_bw,
                                    ring=int(rg),
                                    capabilities=build_capabilities(),
                                    logical_head_dim=_logical or head_dim,
                                    score_mod=bool(mods),
                                    oscar_out=bool(_oo),
                                    page_mask=_page_mask,
                                )
                            ]
                            for _fq, _oo, _sk, _sk_i8, _sk_rt in _builds:
                                label = (
                                    f"  split-K MTP g{gqa_ratio} v{vec_size} "
                                    f"k{k_bw} v{v_bw} m{mtp_bm} tt{mtp_tt} "
                                    f"rw{rw} rt{_sk_rt}{' sk' if _sk else ''}"
                                    f"{'i8' if _sk_i8 else ''}"
                                    f"{' mixed' if _oo != fusion.fuse_oscar_out else ''}"
                                    f"{' rotated' if _fq != fusion.fuse_q_rot else ''} ({tag})"
                                )
                                from tkv.kernels.turbo_attn_decode import (
                                    _get_unified_splitk_mtp_module,
                                )

                                pending.append(
                                    (
                                        label,
                                        partial(
                                            _get_unified_splitk_mtp_module,
                                            gqa_ratio,
                                            vec_size,
                                            k_bw,
                                            v_bw,
                                            block_m=mtp_bm,
                                            tile_tokens=mtp_tt,
                                            **fusion._replace(
                                                fuse_q_rot=_fq, fuse_oscar_out=_oo
                                            )._asdict(),
                                            emit_aging_scores=ag,
                                            reduce_nwarps=rw,
                                            row_tile=_sk_rt,
                                            streamk=_sk,
                                            streamk_int8=_sk_i8,
                                            vq_mode_k=vq_k,
                                            vq_mode_v=vq_v,
                                            ring=rg,
                                            logical_head_dim=_logical,
                                            **mods,
                                        ),
                                        fusion,
                                    )
                                )
                    else:
                        print(
                            f"  split-K MTP: SKIP (block_m={mtp_bm} not in "
                            f"{{2..{_bm_ceil}}}, the split-K kernel's ceiling; "
                            f"the Turbo prefill route serves it)"
                        )

            # ── Fused compress-store ─────────────────────────────────────────
            # The row-slot store, and the page-tail store where this shape
            # has page-tail slots: vLLM sizes a layer's own cache with its
            # block size (tkv.runtime.layout.slot_bytes), which at any
            # multiple of 16 is the page-tail slot. One page-tail build
            # serves every page size (the launch reads it off the cache).
            _cs_vq = f" vq{int(vq_k)}{int(vq_v)}" if (vq_k or vq_v) else ""
            from tkv.kernels.cuda_compress_store import _get_module as _get_cs
            from tkv.kernels.cuda_compress_store import has_page_tail

            for _pt in (False, True):
                if _pt and not has_page_tail(head_dim, k_bw, v_bw, n_kv_local):
                    continue
                label = f"  compress-store d{head_dim} k{k_bw} v{v_bw} h{n_kv_local}{_cs_vq}" + (
                    " page-tail" if _pt else ""
                )
                pending.append(
                    (
                        label,
                        partial(
                            _get_cs,
                            head_dim,
                            k_bw,
                            v_bw,
                            n_kv_local,
                            k_norm_correction=k_nc,
                            vq_mode_k=vq_k,
                            vq_mode_v=vq_v,
                            page_tail=_pt,
                        ),
                        None,
                    )
                )

            # ── Turbo CuTeDSL prefill ───────────────────────────────────────
            # The CuTeDSL prefill is validated by running it on CUDA tensors,
            # which an image build (no GPU) cannot do; the boot warms it.
            if not (args.from_store or getattr(args, "headless", False)):
                label = f"  turbo-prefill d{head_dim} g{gqa_ratio} h_kv{n_kv_local}"
                _t_entry = _begin(label)
                # This precompile is hard-fail: no fallback. If it breaks here
                # it would break at runtime during CG capture anyway, and
                # swallowing the error just defers the crash to an obscure
                # traceback inside torch.cuda.graphs. Propagate.
                import torch

                from tkv.kernels.cuda.prefill.turbo_prefill_dispatch import turbo_prefill
                from tkv.kernels.loaders import TkvLoader

                # Shared with the boot-time prefill prewarm so the codebook
                # SHAPE this bakes against is the one the runtime warms
                # against: a vq2 side needs the 4**bw x 2 group-2 table, and
                # the scalar table would specialise the kernel wrongly.
                from tkv.runtime.attend.prewarm import _probe_codebook

                S_q, S_kv = 64, 64
                B, H_q, H_kv, D = 1, n_q_local, n_kv_local, head_dim
                # Per-side packed dim — must respect bit width for K vs V
                # independently (e.g. K8V4 has K-packed = D, V-packed = D/2).
                k_packed_dim_val = (D * k_bw + 7) // 8
                v_packed_dim_val = (D * v_bw + 7) // 8
                q = torch.zeros(B, S_q, H_q, D, device="cuda", dtype=torch.bfloat16)
                k_packed = torch.zeros(
                    B, S_kv, H_kv, k_packed_dim_val, device="cuda", dtype=torch.uint8
                )
                v_packed = torch.zeros(
                    B, S_kv, H_kv, v_packed_dim_val, device="cuda", dtype=torch.uint8
                )
                # Norms must be bf16 to match how they're stored and the
                # bf16 assertion in the prefill dispatch; fp32 dummies
                # trip it and raise (no fallback kernel to drop to).
                k_norms = torch.zeros(B, S_kv, H_kv, device="cuda", dtype=torch.bfloat16)
                v_norms = torch.zeros_like(k_norms)
                k_centroids = _probe_codebook(k_bw, vq_k).to("cuda")
                v_centroids = _probe_codebook(v_bw, vq_v).to("cuda")
                loader = TkvLoader.from_compressed(
                    k_packed=k_packed,
                    v_packed=v_packed,
                    k_norms=k_norms,
                    v_norms=v_norms,
                    k_centroids=k_centroids,
                    v_centroids=v_centroids,
                    k_bw=k_bw,
                    v_bw=v_bw,
                    vq_mode_k=vq_k,
                    vq_mode_v=vq_v,
                )
                turbo_prefill(
                    q,
                    loader=loader,
                    causal=True,
                    softmax_scale=1.0,
                )
                del q, k_packed, v_packed, k_norms, v_norms
                torch.cuda.empty_cache()
                print("OK", end=" ", flush=True)

                # ── Arbi varlen-paged (the actual runtime path) ──────────────
                # The engine integrations call cute_prefill_from_vllm_cache_varlen,
                # which wraps the same CuTeDSL class but with DIFFERENT constexpr
                # specialisation (paged tensor views + varlen cu_seqlens). Without
                # warming this specific path, CUDAGraph capture triggers a
                # mid-capture JIT, which CUDA graphs can't handle.
                from tkv.kernels.cuda_compress_store import fused_cs_layout
                from tkv.runtime.attend.turbo_prefill_paged_loader import (
                    cute_prefill_from_vllm_cache_varlen,
                )

                print("+ varlen...", end=" ", flush=True)
                S_v = 64
                block_size = 32
                pages = (S_v + block_size - 1) // block_size
                k_pd = (D * k_bw + 7) // 8
                v_pd = (D * v_bw + 7) // 8
                layout = fused_cs_layout(
                    num_kv_heads=H_kv, k_packed_dim=k_pd, v_packed_dim=v_pd, page_size=1
                )
                total_bytes = layout["total_bytes"]
                kv_cache = torch.zeros(
                    pages, block_size, total_bytes, device="cuda", dtype=torch.uint8
                )
                seq_lens = torch.tensor([S_v], device="cuda", dtype=torch.int32)
                block_table = torch.arange(pages, device="cuda", dtype=torch.int32).unsqueeze(0)
                cu_seqlens_q = torch.tensor([0, S_v], device="cuda", dtype=torch.int32)
                q_varlen = torch.zeros(S_v, H_q, D, device="cuda", dtype=torch.bfloat16)
                cute_prefill_from_vllm_cache_varlen(
                    q=q_varlen,
                    kv_cache=kv_cache,
                    seq_lens=seq_lens,
                    block_table=block_table,
                    cu_seqlens_q=cu_seqlens_q,
                    num_kv_heads=H_kv,
                    head_dim=D,
                    k_packed_dim=k_pd,
                    v_packed_dim=v_pd,
                    k_centroids=k_centroids,
                    v_centroids=v_centroids,
                    k_bit_width=k_bw,
                    v_bit_width=v_bw,
                    vq_mode_k=vq_k,
                    vq_mode_v=vq_v,
                    causal=True,
                    softmax_scale=1.0,
                )
                del (
                    q_varlen,
                    kv_cache,
                    seq_lens,
                    block_table,
                    cu_seqlens_q,
                    k_centroids,
                    v_centroids,
                )
                torch.cuda.empty_cache()
                _ok(_t_entry)

    _run_entries(pending, _on_pending_fail)

    # ── Prefill split-KV combine (MTP verify) ─────────────────────────
    # Shape-independent: one build for the whole deployment, outside the
    # (combo x head_dim) fan-out above.
    _bake_prefill_split_combine(args)
    _bake_prefill_turbo_attn_int8(args, {hd for hd, *_ in per_variant})
    _bake_prefill_bf16(args, {hd for hd, *_ in per_variant})
    _bake_sparse_indexer(args)
    _bake_page_metadata()
    _bake_rows_matmul()

    _print_cache_footer()
    from tkv.kernels import kernel_tiers

    # Where every kernel came from (baked, local, share, store, compiled).
    print(f"[precompile] tiers: {kernel_tiers.log_summary('tkv precompile')}")


if __name__ == "__main__":
    main()
