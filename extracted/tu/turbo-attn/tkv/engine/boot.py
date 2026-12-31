# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"Shared boot utilities for serving engines."

from __future__ import annotations

import json
import logging
import os
from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tkv import calibrations
from tkv.config import TkvFlags, tkv_flags
from tkv.core import padded_dim
from tkv.engine.protocol import (
    EngineAdapter,
    LayerFacts,
    OProjTarget,
    Phase,
)
from tkv.errors import TkvCalibrationError, TkvConfigError, TkvError, UnsupportedFeatureError
from tkv.runtime.attend.engine_prewarm import (
    PrewarmLayer,
    bound_autotune_to_deployment,
    int8_prefill_requested,
    prewarm_engine_prefill,
)
from tkv.runtime.core_factory import build_tkv_core
from tkv.runtime.memory_plan import TkvMemoryPlan
from tkv.runtime.memory_plan_transients import (
    log_unbudgeted_transients,
    predec_arena_note,
    unbudgeted_transients,
)
from tkv.runtime.oproj_fold import fold_o_proj_weight
from tkv.runtime.recent_ring import RING_CODE_BITS, RingPlan, ring_refusal, ring_serves_widths

__all__ = [
    "BootPhaseError",
    "BootPlan",
    "BootPreflightError",
    "BudgetExceeded",
    "FoldReport",
    "MemoryReport",
    "Requested",
    "bound_autotune",
    "build_core",
    "fold_o_proj",
    "plan_memory",
    "prepare_calibration",
    "prewarm",
    "refuse",
    "refuse_layer",
    "ring_layer_shapes",
]

logger = logging.getLogger(__name__)


class BootPhaseError(TkvError):
    """A boot step ran in a phase it is not legal in, or a phase was skipped."""


class BootPreflightError(TkvCalibrationError, RuntimeError):
    """The calibration a deployment asked for cannot be produced."""


class CalibrationRefused(BootPreflightError, TkvConfigError):
    "A calibration preflight that cannot proceed."


class BudgetExceeded(TkvError):
    "The engine cannot book the requested bytes."


# ── phases ───────────────────────────────────────────────────────────────────

_ORDER = tuple(Phase)


@dataclass
class BootPlan:
    "The phase state of one engine process's boot."

    adapter: EngineAdapter
    #: Names the engine in logs and refusals ("vLLM", "SGLang").
    engine: str
    begins: Phase | None = None
    reached: list[Phase] = field(default_factory=list)
    memory: MemoryReport | None = None
    fold: FoldReport | None = None

    def __post_init__(self) -> None:
        declared = self.declared()
        if not declared:
            raise BootPhaseError(f"{self.engine}: caps.phases declares no phase")
        if self.begins is None:
            self.begins = declared[0]
        elif self.begins not in declared:
            raise BootPhaseError(
                f"{self.engine}: begins at {self.begins.name}, which it does not declare"
            )

    def declared(self) -> list[Phase]:
        """The phases the engine reaches, in boot order."""
        return [p for p in _ORDER if p in self.adapter.caps.phases]

    @property
    def current(self) -> Phase | None:
        return self.reached[-1] if self.reached else None

    def enter(self, phase: Phase) -> None:
        "Enter the next declared boot phase."
        declared = self.declared()
        if phase not in declared:
            raise BootPhaseError(f"{self.engine} does not declare {phase.name}")
        if not self.reached:
            if phase is not self.begins:
                raise BootPhaseError(
                    f"{self.engine}: the boot must begin at {self.begins.name}, not {phase.name}"
                )
        elif phase is not self.current:
            expected = declared[declared.index(self.current) + 1 :][:1]
            if not expected or expected[0] is not phase:
                nxt = expected[0].name if expected else "nothing"
                raise BootPhaseError(
                    f"{self.engine}: cannot enter {phase.name} from {self.current.name}; "
                    f"the next phase it declares is {nxt}"
                )
        else:
            return
        self.reached.append(phase)

    def require(self, *phases: Phase, hint: str = "") -> None:
        "Raise if any required phase has not been entered."
        missing = [p.name for p in phases if p not in self.reached]
        if missing:
            raise BootPhaseError(
                f"{self.engine}: boot skipped {', '.join(missing)} "
                f"(reached: {[p.name for p in self.reached] or 'none'}); the engine "
                "promised it, and tkv will not serve without what runs there."
                + (f" {hint}" if hint else "")
            )

    def _legal(self, step: str, *phases: Phase) -> None:
        if self.current not in phases:
            raise BootPhaseError(
                f"{self.engine}: {step}() is legal in {[p.name for p in phases]}, "
                f"the boot is in {self.current.name if self.current else 'no phase'}"
            )


# ── refusals ─────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Requested:
    "The features requested of the engine."

    model: str = "<model>"
    page_size: int | None = None
    mla: bool = False
    sliding_window: str | None = None
    kv_sharing: str | None = None
    tree_speculation: str | None = None
    #: A speculative-verify layout the engine's integration does not serve even
    #: where it serves trees (``caps.tree_speculation``); refused whatever the caps.
    unserved_speculation: str | None = None
    context_parallel: str | None = None
    pipeline_parallel: str | None = None
    #: What to do instead, appended to the refusal.
    remedy: str = ""


def _refuse(plan: BootPlan, what: str, why: str, *, remedy: str = "") -> None:
    raise UnsupportedFeatureError(
        f"TKV ({plan.engine}) {what}: {why}.{(' ' + remedy) if remedy else ''}"
    )


def _modifier_names(layer: LayerFacts) -> str:
    names = []
    if layer.logits_soft_cap:
        names.append(f"attention logit soft-capping ({layer.logits_soft_cap:g})")
    if layer.has_alibi:
        names.append("ALiBi")
    if layer.has_rel_bias:
        names.append("a relative-position bias")
    if layer.has_token_sink:
        names.append("a per-token attention sink")
    return " and ".join(names)


def refuse_layer(plan: BootPlan, layer: LayerFacts, *, where: str | None = None) -> None:
    "Raise if a layer's attention is unsupported."
    caps = plan.adapter.caps
    where = where or f"layer {layer.layer_id}"
    if layer.attn_type != "decoder":
        _refuse(
            plan,
            f"{where} has attn_type={layer.attn_type!r}",
            "the tkv backend implements decoder self-attention only, so it would be "
            "computed as causal attention over the wrong cache",
        )
    if layer.sliding_window is not None and not caps.sliding_window:
        _refuse(
            plan,
            f"{where} has a sliding window ({layer.sliding_window})",
            "this engine's tkv path does not wire sliding-window attention and would "
            "serve it as full attention",
        )
    if layer.unscored_route is not None and (
        layer.has_alibi or layer.logits_soft_cap or layer.has_rel_bias or layer.has_token_sink
    ):
        _refuse(
            plan,
            f"{where} sets {_modifier_names(layer)} on {layer.unscored_route}",
            "no kernel on this route applies it, so the layer would be served with the "
            "modifier dropped and attend over different scores than the model trained with",
        )
    if layer.kv_shared_from is not None and not caps.kv_sharing:
        _refuse(
            plan,
            f"{where} reads the KV of layer {layer.kv_shared_from}",
            "this engine's tkv path does not wire KV sharing and would attend over a "
            "key/value the layer never computed",
        )


def refuse(plan: BootPlan, request: Requested | None = None, *, check_layers: bool = False) -> None:
    "Raise for unsupported requested features or layers."
    caps = plan.adapter.caps
    request = request or Requested()
    reasons = []
    if request.sliding_window and not caps.sliding_window:
        reasons.append(request.sliding_window)
    if request.kv_sharing and not caps.kv_sharing:
        reasons.append(request.kv_sharing)
    if reasons:
        _refuse(
            plan,
            f"cannot serve {request.model}",
            "; ".join(reasons)
            + ". The codec core supports per-layer sliding windows and KV sharing, but "
            "this engine's integration does not wire them, so these layers would silently "
            "run as full attention",
            remedy=request.remedy
            or "Serve this model with the engine's own KV cache dtype, or on an engine "
            "whose integration serves them.",
        )
    if request.tree_speculation and not caps.tree_speculation:
        _refuse(
            plan,
            f"does not serve this speculative verify layout ({request.tree_speculation})",
            "the verify attention takes no ancestor mask and one uniform width per request, "
            "so a tree or per-request-width verify would be served as a chain and accept "
            "wrong tokens",
            remedy=request.remedy,
        )
    if request.unserved_speculation:
        _refuse(
            plan,
            f"does not serve this speculative verify layout ({request.unserved_speculation})",
            "the verify attention here honours an ancestor mask over one uniform width per "
            "request, and this layout is outside that, so it would be served as something "
            "it is not and accept wrong tokens",
            remedy=request.remedy,
        )
    if request.context_parallel and not caps.context_parallel:
        _refuse(
            plan,
            f"does not serve {request.context_parallel}",
            "a sequence's KV would be sharded across ranks, but the tkv paged codec cache "
            "and kernels attend one rank's whole sequence",
            remedy=request.remedy,
        )
    if request.pipeline_parallel and not caps.pipeline_parallel:
        _refuse(
            plan,
            f"does not serve {request.pipeline_parallel}",
            "the per-layer slot offsets, the shared calibration store and the profiling "
            "probe are built for a rank that owns every layer, and no multi-rank run is "
            "covered",
            remedy=request.remedy,
        )
    if request.page_size is not None and caps.page_sizes is not None:
        if int(request.page_size) not in caps.page_sizes:
            _refuse(
                plan,
                f"supports page_size in {sorted(caps.page_sizes)} (got {int(request.page_size)})",
                "the page size is validated at those sizes only",
                remedy=request.remedy,
            )
    if request.mla and request.page_size is not None and caps.mla_page_sizes is not None:
        if int(request.page_size) not in caps.mla_page_sizes:
            _refuse(
                plan,
                f"serves an MLA model at page_size in {sorted(caps.mla_page_sizes)} only "
                f"(got {int(request.page_size)})",
                "the latent pool holds one token per page",
                remedy=request.remedy,
            )
    if check_layers:
        for layer in plan.adapter.layers():
            refuse_layer(plan, layer)


# ── calibration ──────────────────────────────────────────────────────────────


def _latent_kv_checkpoint(model: str | None) -> bool:
    "Return whether the model is an MLA checkpoint."
    if not model:
        return False
    try:
        cfg = json.loads((Path(model) / "config.json").read_text())
    except (OSError, ValueError):
        return False
    return any(
        isinstance(c, dict) and bool(c.get("kv_lora_rank")) for c in (cfg, cfg.get("text_config"))
    )


def prepare_calibration(
    plan: BootPlan,
    *,
    bootstrap: Callable[[], None],
    enforce: bool = True,
    strict: bool = True,
    see: str = "",
    model: str | None = None,
) -> None:
    "Prepare calibration before pool construction or refuse."
    plan._legal("prepare_calibration", Phase.CONFIG)
    if _latent_kv_checkpoint(model):
        # Nothing to require and nothing to fit: refusing here aborted the plugin
        # before it registered the tkv cache dtype (mla-serve-lane, 2026-10-12).
        logger.info(
            "TKV: %s is an MLA (latent-KV) checkpoint; its codec takes only TKV_BITS and no "
            "calibration store, so none is required or fitted.",
            model,
        )
        return
    flags = tkv_flags()
    if enforce and flags.calibration == "none":
        if flags.calibration_file:
            raise CalibrationRefused(
                "\n\nTURBO ATTENTION PRE-FLIGHT FAIL: TKV_CALIBRATION=none and "
                f"TKV_CALIBRATION_FILE={flags.calibration_file!r} contradict each other; "
                "set one.\n"
            )
        logger.warning(
            "TKV: serving the UNCALIBRATED codec (TKV_CALIBRATION=none). A calibrated store "
            "lowers the error at every width; unset TKV_CALIBRATION to serve it."
        )
    elif enforce and not flags.calibration_file:
        _choose_calibration(flags, model)
        flags = tkv_flags()
    if (
        enforce
        and flags.calibration_file
        and not os.path.exists(flags.calibration_file)
        and not flags.auto_calibrate_model
        and flags.auto_calibrate
        and model
    ):
        # A named file that is absent is fitted in place from the served model.
        os.environ["TKV_AUTO_CALIBRATE_MODEL"] = model
        flags = tkv_flags()
    cal = flags.calibration_file
    tail = f"\n{see}\n" if see else ""
    if enforce and cal and not os.path.exists(cal) and not flags.auto_calibrate_model:
        raise CalibrationRefused(
            f"\n\nTURBO ATTENTION PRE-FLIGHT FAIL: TKV_CALIBRATION_FILE={cal!r} does not "
            "exist and there is no model to fit one from in process.\n\nEither:\n"
            + _WAYS_OUT
            + tail
        )
    bootstrap()
    if enforce and strict and cal and not os.path.exists(cal):
        raise CalibrationRefused(
            "\n\nTURBO ATTENTION PRE-FLIGHT FAIL: the in-process calibration of "
            f"{flags.auto_calibrate_model!r} did not produce TKV_CALIBRATION_FILE={cal!r}; see "
            "the calibration error above.\n\nEither:\n" + _WAYS_OUT + tail
        )
    if enforce and cal and model and os.path.exists(cal):
        # Before any weights load: an old store, or one for another model, is
        # refused here, not deep in a kernel. The engine's full load repeats the
        # checks with its own config.
        refuse_store_for_model(cal, model)


def _unusable_store(path: str, model: str) -> str | None:
    "Return why a calibration store cannot serve the model, or None."
    import json

    try:
        with open(path, encoding="utf-8") as fh:
            json.load(fh)
    except ValueError:
        return "not valid JSON"
    except OSError as e:
        return str(e)
    try:
        refuse_store_for_model(path, model)
    except (RuntimeError, OSError) as e:
        return str(e)
    return None


def refuse_store_for_model(path: str, model: str) -> None:
    """Refuse the store at ``path`` if it predates the minimum version or does
    not fit ``model``'s geometry. Pure: reads the file and the model config."""
    import json

    from tkv.bundle.model_geometry import refuse_model_mismatch, refuse_old_store, try_geometry_of

    try:
        with open(path, encoding="utf-8") as fh:
            store = json.load(fh)
    except ValueError:
        return  # not JSON: the engine's full load names that
    refuse_old_store(store, path)
    geom = try_geometry_of(model)
    if geom is None:
        logger.warning(
            "TKV: could not read %r's config; %s was not checked against the model.", model, path
        )
        return
    refuse_model_mismatch(store, path, geom)


_WAYS_OUT = (
    "    - set TKV_CALIBRATION_FILE to the model's calibration store "
    "(`python -m tkv.auto_calibrate --model <model>` makes one), or\n"
    "    - enable the in-process fit: leave TKV_AUTO_CALIBRATE at its default of 1 and name "
    "the model (`--model-path`, `vllm serve <model>`, or TKV_AUTO_CALIBRATE_MODEL), or\n"
    "    - set TKV_CALIBRATION=none to serve the uncalibrated codec expressly.\n"
)


def _choose_calibration(flags: TkvFlags, model: str | None) -> None:
    """Point ``TKV_CALIBRATION_FILE`` at the served model's store: shipped, cached, or
    (for the bootstrap to fit) its cache path; refuse when none of these is possible."""
    model = flags.auto_calibrate_model or model
    found = calibrations.resolve(model) if model else None
    if found is not None:
        # A store the boot found by itself (shipped or cached) that is too old or
        # fits another model is not the operator's choice: it is set aside and
        # the model is fitted, rather than refusing the boot or serving it.
        why = _unusable_store(str(found), model)
        if why is None:
            os.environ["TKV_CALIBRATION_FILE"] = str(found)
            logger.info("TKV: calibrating %s from %s (TKV_CALIBRATION_FILE unset).", model, found)
            return
        logger.warning("TKV: not serving %s for %s: %s", found, model, why)
        if found == calibrations.cache_path(model):
            aside = found.with_name(found.name + ".rejected")
            os.replace(found, aside)
            logger.warning("TKV: moved the unusable cached store to %s; fitting a new one.", aside)
    if not flags.auto_calibrate:
        why = "TKV_AUTO_CALIBRATE=0 disables fitting one in process"
    elif not model:
        why = "no model is named to fit one from (the command line carries none)"
    else:
        why = ""
    if why:
        raise CalibrationRefused(
            "\n\nTURBO ATTENTION PRE-FLIGHT FAIL: no TKV_CALIBRATION_FILE is set, no store ships "
            f"for the served model, and {why}. A tkv deployment is never served uncalibrated "
            "by fallback.\n\nEither:\n" + _WAYS_OUT
        )
    target = calibrations.cache_path(model)
    os.environ["TKV_CALIBRATION_FILE"] = str(target)
    os.environ["TKV_AUTO_CALIBRATE_MODEL"] = model
    logger.info(
        "TKV: no calibration given and none ships for %s; fitting one in process into %s.",
        model,
        target,
    )


# ── autotune ─────────────────────────────────────────────────────────────────


def bound_autotune(plan: BootPlan) -> None:
    """Hold the decode autotune to the batches and contexts this deployment serves."""
    plan._legal("bound_autotune", Phase.MODEL_LOADED)
    shape = plan.adapter.shape()
    bound_autotune_to_deployment(
        max_batch=shape.max_num_seqs, max_context=shape.max_model_len, engine=plan.engine
    )


# ── memory ───────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class MemoryReport:
    "Memory held outside the KV pool and bytes booked."

    #: The recent ring of each slot space, in the order ``plan_memory`` was given
    #: the layer sets; None where that ring is off.
    rings: tuple[RingPlan | None, ...]
    items: TkvMemoryPlan
    #: Bytes the engine booked through :meth:`EngineAdapter.pay`, rounded up to
    #: its allocation unit.
    paid: int

    @property
    def ring(self) -> RingPlan | None:
        "The ring plan for the first slot space, if enabled."
        return self.rings[0] if self.rings else None

    def describe(self) -> str:
        return self.items.describe()


def _ring_plan(
    plan: BootPlan,
    layers: Mapping[Hashable, tuple[int, int]],
    *,
    max_tokens: int,
    kv_budget_bytes: int | None,
    sibling_bytes: int = 0,
) -> RingPlan | None:
    caps, shape = plan.adapter.caps, plan.adapter.shape()
    return RingPlan.for_engine(
        max_seqs=shape.max_num_seqs,
        max_tokens=max_tokens,
        shapes=layers,
        drafts=max(shape.draft_tokens - 1, 0),
        page_size=shape.page_size if "slot_keyed" in caps.ring_layouts else None,
        kv_budget_bytes=kv_budget_bytes,
        sibling_bytes=sibling_bytes,
        slots_only=caps.ring_slots_only,
    )


def _reserve_int8_scratch(plan: BootPlan, bits: tuple[int, int], *, bf16_slab: bool = False) -> int:
    "Reserve device scratch arenas for int8 prefill."
    # Imported here: these modules load the CUDA toolchain, which a CPU-only
    # process importing tkv.engine (the conformance suite) must not need.
    import torch

    from tkv.kernels.cuda.prefill.predec_scratch import reserve_predec_scratch_for_deployment
    from tkv.kernels.cuda.prefill.split_scratch import reserve_split_scratch_for_deployment

    shape = plan.adapter.shape()
    try:
        device = torch.device("cuda", torch.cuda.current_device())
        nbytes = 0
        if not bf16_slab:
            nbytes = reserve_predec_scratch_for_deployment(
                max_model_len=shape.max_model_len,
                num_kv_heads=shape.num_kv_heads,
                head_dim=shape.head_dim,
                device=device,
                max_num_seqs=shape.max_num_seqs,
            )
        nbytes += reserve_split_scratch_for_deployment(
            max_num_batched_tokens=shape.max_num_batched_tokens,
            max_model_len=shape.max_model_len,
            max_num_seqs=shape.max_num_seqs,
            num_q_heads=shape.num_q_heads,
            num_kv_heads=shape.num_kv_heads,
            head_dim=shape.head_dim,
            k_bit_width=bits[0],
            v_bit_width=bits[1],
            int8_prefill=not bf16_slab,
            mtp_block_m=max(shape.draft_tokens, 1),
            device=device,
        )
    except Exception as e:  # noqa: BLE001 - a reservation must never fail a servable boot
        logger.warning(
            "TKV int8 prefill: scratch not reserved (%s); prefill takes its fallbacks.", e
        )
        return 0
    return int(nbytes)


def _plan_stored_prefill(
    plan: BootPlan, bits: tuple[int, int], pairs: tuple[bool, bool]
) -> dict[str, int]:
    """Book and hold what the bf16 prefill over stored keys takes: keys decoded once, and partials.

    What the budget does not hold is not taken. The launches then decode in their groups or stay whole."""
    import torch

    from tkv.kernels.cuda.prefill import stored_scratch

    s = plan.adapter.shape()
    device = torch.device("cuda", torch.cuda.current_device())
    limit = stored_scratch.partials_limit(
        stored_scratch.predec_scratch_keys_for_deployment(s.max_model_len, None, s.max_num_seqs),
        num_kv_heads=s.num_kv_heads, head_dim=s.head_dim,
    )  # fmt: skip
    need = stored_scratch.demand_for_deployment(
        device=device, limit=limit, k_bits=bits[0], v_bits=bits[1], k_pairs=pairs[0], v_pairs=pairs[1],
        max_num_batched_tokens=s.max_num_batched_tokens, max_model_len=s.max_model_len,
        max_num_seqs=s.max_num_seqs, num_q_heads=s.num_q_heads, num_kv_heads=s.num_kv_heads, head_dim=s.head_dim,
    )  # fmt: skip
    items = {}
    for label, nbytes in (
        ("prefill_decoded_keys", need.decoded_keys),
        ("prefill_partials", need.partials),
    ):
        if nbytes and _pay(plan, nbytes, label) is not None:
            items[label] = nbytes
        elif nbytes:
            logger.warning(
                "TKV bf16 prefill: %s (%.1f MiB) exceeds the token budget.", label, nbytes / 2**20
            )
    partials = "prefill_partials" in items
    stored_scratch.reserve(
        device, decoded_keys=items.get("prefill_decoded_keys", 0),
        o_elems=need.o_elems * partials, lse_elems=need.lse_elems * partials, limit=limit,
    )  # fmt: skip
    return items


def _pay(plan: BootPlan, nbytes: int, label: str) -> int | None:
    """Book ``nbytes`` with the engine; None when it cannot."""
    try:
        return plan.adapter.pay(int(nbytes), label=label)
    except BudgetExceeded:
        return None


def plan_memory(
    plan: BootPlan,
    *,
    ring_layers: Mapping[Hashable, tuple[int, int]],
    ring_max_tokens: int,
    ring_off: str | None = None,
    extra_ring_layers: Sequence[Mapping[Hashable, tuple[int, int]]] = (),
    kv_budget_bytes: int | Callable[[], int | None] | None = None,
    int8_bits: tuple[int, int] = (8, 8),
    int8_prefill: bool | None = None,
    bf16_slab: bool = False,
    stored_prefill: bool = False,
    code_pairs: tuple[bool, bool] = (False, False),
) -> MemoryReport:
    "Plan, reserve, and book memory held outside the KV pool."
    plan._legal("plan_memory", Phase.MODEL_LOADED)
    items: dict[str, int] = {}
    paid = 0
    int8 = int8_prefill_requested() if int8_prefill is None else int8_prefill
    if bf16_slab:
        int8 = True
    if stored_prefill and not bf16_slab:
        int8 = False
        items |= _plan_stored_prefill(plan, int8_bits, code_pairs)
        paid += sum(items.values())
    if int8:
        scratch = _reserve_int8_scratch(plan, int8_bits, bf16_slab=bf16_slab)
        booked = _pay(plan, scratch, "int8_prefill_scratch") if scratch else 0
        if booked is None:
            logger.warning(
                "TKV int8 prefill: scratch (%.1f MiB) exceeds the token budget.",
                scratch / 2**20,
            )
        else:
            paid += booked
            if scratch:
                items["int8_prefill_scratch"] = scratch
    budget = kv_budget_bytes() if callable(kv_budget_bytes) else kv_budget_bytes
    rings: list[RingPlan | None] = []
    held = 0
    for layers in (ring_layers, *extra_ring_layers):
        ring = _ring_plan(
            plan,
            layers,
            max_tokens=ring_max_tokens,
            kv_budget_bytes=budget,
            sibling_bytes=held,
        )
        if ring is not None and ring_off is not None:
            logger.info("TKV recent ring: off (%s).", ring_off)
            ring = None
        if ring is not None:
            booked = _pay(plan, ring.nbytes, "recent_ring")
            if booked is None:
                logger.info(
                    "TKV recent ring: off (its %.1f MiB would take every token slot).",
                    ring.nbytes / 2**20,
                )
                ring = None
            else:
                paid += booked
                held += ring.nbytes
                logger.info("TKV recent ring: %s.", ring.why(budget))
        rings.append(ring)
    if held:
        items = {"recent_ring": held, **items}
    report = MemoryReport(rings=tuple(rings), items=TkvMemoryPlan(items=items), paid=paid)
    plan.memory = report
    logger.info("TKV memory outside the KV pool: %s", report.describe())
    _log_transients(plan, int8 and not bf16_slab)
    return report


def _log_transients(plan: BootPlan, int8: bool) -> None:
    """Log the transients the engine's budget does not include. Never fails a boot."""
    try:
        s = plan.adapter.shape()
        report = unbudgeted_transients(
            max_num_seqs=s.max_num_seqs,
            max_num_batched_tokens=s.max_num_batched_tokens,
            num_q_heads=s.num_q_heads,
            num_kv_heads=s.num_kv_heads,
            head_dim=s.head_dim,
            num_layers=s.num_layers,
            max_capture_rows=s.max_capture_rows,
            mtp_rows=max(s.draft_tokens, 1),
            oscar=True,
            int8_prefill=int8,
        )
        notes = []
        if int8:
            notes.append(
                predec_arena_note(
                    max_model_len=s.max_model_len,
                    num_kv_heads=s.num_kv_heads,
                    head_dim=s.head_dim,
                    max_num_seqs=s.max_num_seqs,
                    window=None,
                )
            )
        log_unbudgeted_transients(report, notes, engine=plan.engine)
    except Exception as e:  # noqa: BLE001 - a report must never break a servable boot
        logger.warning("TKV: unbudgeted-transient report skipped (%s)", e)


def ring_layer_shapes(
    layers: Iterable[tuple[Hashable, LayerFacts, tuple[int, int]]],
) -> dict[Hashable, tuple[int, int]]:
    "Return shapes for layers served by the recent ring."
    out: dict[Hashable, tuple[int, int]] = {}
    wide = 0
    for key, facts, (k_bits, v_bits) in layers:
        if facts.kv_shared_from is not None:
            continue
        why = ring_refusal(head_size=facts.head_dim, d_pad=padded_dim(facts.head_dim))
        if why is not None:
            logger.info("TKV recent ring: layer %s refused: %s", key, why)
            continue
        if not ring_serves_widths(k_bits, v_bits):
            wide += 1
            continue
        out[key] = (int(facts.num_kv_heads), int(facts.head_dim))
    if wide:
        logger.info(
            "TKV recent ring: %d layer(s) whose K and V codes are both %d bits or wider "
            "take no rows.",
            wide,
            RING_CODE_BITS,
        )
    return out


# ── o_proj fold ──────────────────────────────────────────────────────────────


@dataclass
class FoldReport:
    """The tally of one boot's o_proj folds, across every call."""

    counts: dict[str, int] = field(default_factory=dict)
    folded: set[int] = field(default_factory=set)
    #: ``layer_id -> (status, message)`` of the layer's one outcome.
    outcomes: dict[int, tuple[str, str]] = field(default_factory=dict)
    details: list[str] = field(default_factory=list)
    #: The o_projs already folded, by identity: a layer whose o_proj is here is not
    #: visited again, whatever id it carries.
    _folded_o_projs: set[int] = field(default_factory=set, repr=False)

    def summary(self) -> str:
        return ", ".join(f"{k}: {v}" for k, v in sorted(self.counts.items()))


def fold_o_proj(
    plan: BootPlan,
    ops_of: Callable[[LayerFacts], Any | None],
    layers: Iterable[LayerFacts] | None = None,
    *,
    log_summary: bool = True,
) -> FoldReport:
    "Fold each layer's V-side rotation into its o_proj."
    plan._legal("fold_o_proj", Phase.MODEL_LOADED, Phase.KV_BOOKED, Phase.KV_READY)
    report = plan.fold = plan.fold or FoldReport()
    if not tkv_flags().o_proj_fold:
        logger.info("TKV/%s o_proj-fold: disabled (TKV_O_PROJ_FOLD=off)", plan.engine)
        return report
    adapter = plan.adapter
    seen = 0
    layer_list = list(adapter.layers() if layers is None else layers)
    resolved: list[tuple[LayerFacts, Any, OProjTarget | None]] = []
    o_proj_refcount: dict[int, int] = {}
    for layer in layer_list:
        ops = ops_of(layer)
        if ops is None:
            continue
        target: OProjTarget | None = adapter.locate_o_proj(layer)
        resolved.append((layer, ops, target))
        if target is not None:
            oid = id(target.o_proj)
            o_proj_refcount[oid] = o_proj_refcount.get(oid, 0) + 1
    for layer, ops, target in resolved:
        if target is not None and id(target.o_proj) in report._folded_o_projs:
            continue
        seen += 1
        if target is None:
            folded, status, msg = False, "unresolved", f"layer {layer.layer_id}: no o_proj found"
        elif o_proj_refcount.get(id(target.o_proj), 0) > 1:
            folded, status, msg = (
                False,
                "shared_weight",
                f"layer {layer.layer_id}: shared o_proj across looped layers — "
                "runtime rotate_output remains active",
            )
        else:
            folded, status, msg = fold_o_proj_weight(
                target.o_proj,
                ops=ops,
                num_heads=target.num_heads,
                head_size=target.head_size,
                gated=target.gated,
                name=f"layer {layer.layer_id}",
            )
        report.counts[status] = report.counts.get(status, 0) + 1
        report.outcomes[layer.layer_id] = (status, msg)
        if folded:
            report.folded.add(layer.layer_id)
            report._folded_o_projs.add(id(target.o_proj))
            logger.debug("TKV/%s o_proj-fold: %s", plan.engine, msg)
        else:
            report.details.append(msg)
            level = logging.WARNING if status in ("skip", "unresolved") else logging.DEBUG
            logger.log(level, "TKV/%s o_proj-fold skipped (%s): %s", plan.engine, status, msg)
    if not log_summary:
        return report
    if seen:
        logger.info(
            "TKV/%s o_proj-fold summary: %s — folded layers skip the per-step rotate_output; "
            "gated/quant layers keep it active",
            plan.engine,
            report.summary(),
        )
    else:
        logger.info("TKV/%s o_proj-fold: no foldable attention layers found", plan.engine)
    return report


# ── core ─────────────────────────────────────────────────────────────────────


def build_core(plan: BootPlan, layer: LayerFacts, *, o_proj_folded: bool = False, **kwargs: Any):
    "Build a TKV core for one layer."
    refuse_layer(plan, layer)
    core = build_tkv_core(**kwargs)
    if o_proj_folded:
        core._o_proj_folded = True
    return core


# ── prewarm ──────────────────────────────────────────────────────────────────


def prewarm(
    plan: BootPlan,
    layers: Callable[[], Iterable[PrewarmLayer]],
    *,
    device: Any,
    dtype: Any,
    mtp_block_m: int | None = None,
    max_num_batched_tokens: int | None = None,
    page_size: int | None = None,
) -> None:
    "Prewarm the engine's prefill kernels."
    plan._legal("prewarm", Phase.KV_BOOKED, Phase.KV_READY)
    shape = plan.adapter.shape()
    try:
        prewarm_engine_prefill(
            layers(),
            device=device,
            page_size=page_size or shape.page_size,
            dtype=dtype,
            max_num_seqs=shape.max_num_seqs,
            max_num_batched_tokens=max_num_batched_tokens or shape.max_num_batched_tokens,
            max_model_len=shape.max_model_len,
            mtp_block_m=mtp_block_m,
            engine=plan.engine,
        )
    except Exception as e:  # noqa: BLE001 - a warm must never break a servable boot
        logger.warning("TKV prefill prewarm (%s) failed: %s", plan.engine, e)
