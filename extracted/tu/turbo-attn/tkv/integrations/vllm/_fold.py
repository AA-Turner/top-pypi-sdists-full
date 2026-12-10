# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Arbi City (Dmitri Evseev <dmitri.evseev@arbi.city>)
"vLLM integration for folding o_proj layers."

from __future__ import annotations

from tkv.config import tkv_flags
from tkv.engine import BootPlan, fold_o_proj
from tkv.integrations.vllm._adapter import boot_plan
from tkv.integrations.vllm._vllm_compat import get_logger

logger = get_logger(__name__)

_NO_DRAFT_HINT = (
    " If the unresolved layers belong to a speculative-decode drafter (for example "
    "mtp.layers.*), the engine is not calling TkvAttentionBackend.on_draft_model_loaded."
)


def fold_instance(plan: BootPlan, inst) -> tuple[bool, str, str]:
    "Fold ``inst``'s o_proj and return its outcome."
    facts = plan.adapter.remember(inst)
    ops = getattr(inst, "_ops", None)
    report = fold_o_proj(plan, lambda _layer: ops, [facts], log_summary=False)
    folded = facts.layer_id in report.folded
    if folded:
        core = getattr(inst, "_core", None)
        if core is not None:
            core._o_proj_folded = True
        inst._o_proj_folded = True
    status, message = report.outcomes.get(facts.layer_id, ("skip", "no codec ops"))
    return folded, status, message


def maybe_fold_o_proj_for_instance(inst) -> None:
    "Fold this instance's o_proj when enabled and model roots are registered."
    if not tkv_flags().o_proj_fold or getattr(inst, "_o_proj_fold_attempted", False):
        return
    plan = boot_plan()
    if not plan.adapter.roots:
        return
    inst._o_proj_fold_attempted = True
    fold_instance(plan, inst)


def fold_o_proj_for_pending_instances() -> None:
    "Fold calibrated instances that have not yet been attempted."
    if not tkv_flags().o_proj_fold:
        return
    # Imported here: the impl imports this module's caller chain at load.
    from tkv.integrations.vllm.attention_impl import TkvAttentionImpl

    plan = boot_plan()
    if not plan.adapter.roots:
        return
    instances = getattr(TkvAttentionImpl, "_calibration_instances", None) or {}
    pending = [
        inst
        for _, inst in sorted(instances.items())
        if not getattr(inst, "_o_proj_fold_attempted", False)
    ]
    if not pending:
        return
    facts_by_id: dict[int, tuple[object, object]] = {}
    facts_list = []
    for inst in pending:
        inst._o_proj_fold_attempted = True
        facts = plan.adapter.remember(inst)
        facts_list.append(facts)
        facts_by_id[facts.layer_id] = (inst, getattr(inst, "_ops", None))
    report = fold_o_proj(
        plan,
        lambda layer: facts_by_id[layer.layer_id][1],
        facts_list,
        log_summary=False,
    )
    for layer_id, (inst, _) in facts_by_id.items():
        if layer_id in report.folded:
            core = getattr(inst, "_core", None)
            if core is not None:
                core._o_proj_folded = True
            inst._o_proj_folded = True


def emit_fold_summary(plan: BootPlan | None = None) -> None:
    "Log a summary of the boot's o_proj folds."
    plan = plan or boot_plan()
    report = plan.fold
    if report is None or not report.counts:
        return
    hint = ""
    if report.counts.get("unresolved") and all(label != "draft" for label, _ in plan.adapter.roots):
        hint = _NO_DRAFT_HINT
    logger.warning(
        "TKV/vLLM o_proj-fold summary: %s — folded layers skip the per-step rotate_output; "
        "gated/quant layers keep it active.%s",
        report.summary(),
        hint,
    )
