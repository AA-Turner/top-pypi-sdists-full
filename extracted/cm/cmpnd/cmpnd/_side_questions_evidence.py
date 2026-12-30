"""Check-pass evidence and @cmpnd/decisions serializer for local SideQuestions runs.

Builds the exact ``decision_evidence`` and ``@cmpnd/decisions`` wire shapes that
cmpnd-serve reads (matching ``optimizer/internal/search/side_evidence.go`` and
``serve/internal/platform/optdisplay/side_questions.go``), reusing the cached
probes and metric results from ``dspy_side_questions`` so computing evidence
makes no extra LM calls.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any
from uuid import UUID

from . import _reanchor_evidence

# Rounding tolerance for comparing two metric scores (matches optimizer/internal/search/side_evidence.go).
_SAME_SCORE = 1e-9
_CHANGED_EXAMPLES_PER_OUTPUT = 20
_SAMPLE_FIELDS = 8
_SAMPLE_TEXT_RUNES = 300
_WEIGHT_EPS = 1e-6


def _output_labels(orig: Any) -> list[str]:
    """Declared labels for one original decision question."""
    if orig.kind == "noul":
        return ["False", "True"]
    if orig.kind == "choice":
        return [str(label) for label in orig.labels]
    return [_reanchor_evidence._level_label(desc) for desc in (orig.criteria or [])]


def _effective_setting(orig: Any, config: dict[str, Any]) -> tuple[str, list[float]]:
    """(parameter_name, values_in_declared_order) for a decision field's config."""
    if orig.kind == "noul":
        return "threshold", [float(config.get("threshold", 0.5))]
    if orig.kind == "choice":
        weights = config.get("weights") or {}
        return "weights", [float(weights.get(str(label), 1.0)) for label in orig.labels]
    cuts = config.get("cuts")
    if cuts is None:
        cuts = [i + 0.5 for i in range(max(orig.size - 1, 0))]
    return "cuts", [float(c) for c in cuts]


def _normalize_coef(comb: Any) -> list[list[float]]:
    """Normalize Python Combiner.coef to 2D (always [][]float64 on the wire)."""
    if comb.kind == "choice":
        return [[float(v) for v in row] for row in comb.coef]
    return [[float(v) for v in comb.coef]]


def decisions_patch(event: dict[str, Any]) -> str:
    """Serialize the compiled @cmpnd/decisions JSON for the returned candidate.

    Matches the schema ``serve/internal/platform/optdisplay/side_questions.go``
    reads for both question weights/pulls and readable candidate diffs.
    """
    run = event["run"]
    kept = list(event["kept"])
    chosen: dict[str, str] = event["chosen"]
    combiners: dict[str, Any] = event["combiners"]
    configs: dict[str, dict[str, Any]] = event["configs"]

    changes: list[dict[str, Any]] = []
    side_combiners: dict[str, dict[str, Any]] = {}
    for name in run.names:
        mode = chosen[name]
        if mode == "reanchor_only":
            param, values = _effective_setting(run.originals[name], configs[name])
            changes.append({"predictor": run.path, "field": name, "parameter": param, "values": values})
        elif mode == "side_questions" and combiners.get(name) is not None:
            comb = combiners[name]
            entry: dict[str, Any] = {
                "coef": _normalize_coef(comb),
                "intercept": [float(v) for v in comb.intercept],
            }
            if comb.knots:
                entry["knots"] = [[float(pair[0]), float(pair[1])] for pair in comb.knots]
            side_combiners[name] = entry

    payload: dict[str, Any] = {"changes": changes}
    if kept and side_combiners:
        payload["side"] = {
            "questions": [q.to_side_json() for q in kept],
            "combiners": side_combiners,
        }
    return json.dumps(payload, sort_keys=True)


def _decided_index_and_value(orig: Any, decision: Any) -> tuple[int, float, list[float]]:
    """Extract (index, numeric_value, probabilities) from a decoded DSPy decision."""
    if orig.kind == "noul":
        idx = 1 if bool(decision.value) else 0
        return idx, float(idx), [float(decision.probability)]
    if orig.kind == "choice":
        labels = [str(label) for label in orig.labels]
        val_str = str(decision.value)
        idx = labels.index(val_str) if val_str in labels else 0
        probs = [float(decision.probabilities.get(lbl, 0.0)) for lbl in labels]
        return idx, float(idx), probs
    return int(decision.level), float(decision.value), []


def _stated_labels(example: Any, names: list[str], labels_by_field: list[list[str]]) -> list[str]:
    """Read each output's stated label off a DSPy Example, empty when absent."""
    try:
        label_dict = example.labels().toDict()
    except Exception:
        label_dict = example.toDict() if hasattr(example, "toDict") else {}
    out: list[str] = []
    for name, labels in zip(names, labels_by_field, strict=True):
        if name not in label_dict:
            out.append("")
            continue
        val = label_dict[name]
        if isinstance(val, bool):
            out.append("True" if val else "False")
        elif isinstance(val, str):
            out.append(val)
        elif isinstance(val, int) and 0 <= val < len(labels):
            out.append(labels[val])
        elif isinstance(val, (int, float)):
            out.append(str(val))
        else:
            out.append("")
    return out


def _sample_inputs(prober: Any, example: Any) -> list[dict[str, str]]:
    """Readable input fields for a changed example, preserving input order and truncation."""
    raw = prober.inputs_of(example)
    out: list[dict[str, str]] = []
    for name, value in raw.items():
        if len(out) >= _SAMPLE_FIELDS:
            break
        text = value if isinstance(value, str) else json.dumps(value, default=str)
        if len(text) > _SAMPLE_TEXT_RUNES:
            text = text[:_SAMPLE_TEXT_RUNES] + "…"
        out.append({"name": str(name), "text": text})
    return out


def _effect(after_score: float, before_score: float) -> int:
    diff = after_score - before_score
    if diff > _SAME_SCORE:
        return 1
    if diff < -_SAME_SCORE:
        return -1
    return 0


def _tally(helped: int, hurt: int, eff: int) -> tuple[int, int]:
    return helped + max(eff, 0), hurt + max(-eff, 0)


def _only_best(labels: list[str], scores: list[float]) -> str:
    if not scores:
        return ""
    best = max(scores)
    chosen = ""
    for idx, score in enumerate(scores):
        if best - score <= _SAME_SCORE:
            if chosen:
                return ""
            chosen = labels[idx] if idx < len(labels) else str(idx)
    return chosen


def _lean(
    orig: Any,
    without_rows: list[list[tuple[int, float, list[float]]]],
    with_rows: list[list[tuple[int, float, list[float]]]],
    row_indices: list[int],
    out_idx: int,
) -> dict[str, Any] | None:
    if not row_indices:
        return None
    if orig.kind == "score":
        n = float(len(row_indices))
        before = sum(without_rows[i][out_idx][1] for i in row_indices) / n
        after = sum(with_rows[i][out_idx][1] for i in row_indices) / n
        return {"toward": None, "before": before, "after": after}
    best_toward: int | None = None
    best_before = 0.0
    best_after = 0.0
    best_shift = 0.0
    for a in range(orig.n_answers):
        b_cnt = 0.0
        w_cnt = 0.0
        shift = 0.0
        for i in row_indices:
            b_idx, _, b_probs = without_rows[i][out_idx]
            w_idx, _, w_probs = with_rows[i][out_idx]
            if b_idx == a:
                b_cnt += 1.0
            if w_idx == a:
                w_cnt += 1.0
            if orig.kind == "choice" and a < len(w_probs) and a < len(b_probs):
                shift += w_probs[a] - b_probs[a]
        rise = w_cnt - b_cnt
        best_rise = best_after - best_before
        if rise > best_rise or (rise > 0 and rise == best_rise and shift > best_shift):
            best_toward, best_before, best_after, best_shift = a, b_cnt, w_cnt, shift
    return {"toward": best_toward, "before": best_before, "after": best_after}


def _sample_changed_per_output(all_examples: list[dict[str, Any]], num_outputs: int) -> list[dict[str, Any]]:
    """Keep up to 20 changed examples per output and clear outputs outside each output's sample."""
    if len(all_examples) <= _CHANGED_EXAMPLES_PER_OUTPUT:
        return sorted(all_examples, key=lambda ex: -(ex["effect"] * ex["effect"]))
    kept_by_output: list[set[int]] = [set() for _ in range(num_outputs)]
    kept_any: set[int] = set()
    for j in range(num_outputs):
        indices = [i for i, ex in enumerate(all_examples) if ex["outputs"][j] is not None]
        indices.sort(key=lambda i: -(all_examples[i]["outputs"][j]["effect"] ** 2))
        for idx in indices[:_CHANGED_EXAMPLES_PER_OUTPUT]:
            kept_by_output[j].add(idx)
            kept_any.add(idx)
    out: list[dict[str, Any]] = []
    for i, ex in enumerate(all_examples):
        if i not in kept_any:
            continue
        trimmed = dict(ex)
        trimmed["outputs"] = [ex["outputs"][j] if i in kept_by_output[j] else None for j in range(num_outputs)]
        out.append(trimmed)
    out.sort(key=lambda ex: -(ex["effect"] * ex["effect"]))
    return out


def build_evidence(
    event: dict[str, Any],
    *,
    probe_traces: dict[tuple[str, tuple[str, ...]], UUID] | None = None,
    trace_lookup: Callable[[str, tuple[str, ...]], UUID | None] | None = None,
) -> dict[str, Any]:
    """Build SideQuestions check-pass ``decision_evidence`` from ``on_check_complete``.

    Compares the returned program against a separate question-free baseline probe
    for per-output outcomes, and ablates each kept question against its check-set
    mean for per-question impacts.
    """
    import dspy
    import numpy as np
    from dspy_side_questions.backend import Prober  # pyright: ignore[reportMissingImports]
    from dspy_side_questions.decisions import (  # pyright: ignore[reportMissingImports]
        decide,
        forced_decision,
        uncorrected,
    )

    run = event["run"]
    checkset = list(event["checkset"])
    kept = list(event["kept"])
    unused = list(event["unused"])
    chosen: dict[str, str] = event["chosen"]
    combiners: dict[str, Any] = event["combiners"]
    configs: dict[str, dict[str, Any]] = event["configs"]
    prober = event["prober"]
    traces = probe_traces or {}

    def _default_lookup(eid: str, qk: tuple[str, ...]) -> UUID | None:
        return traces.get((eid, qk))

    lookup = trace_lookup or _default_lookup

    names: list[str] = list(run.names)
    originals = [run.originals[n] for n in names]
    labels_by_field = [_output_labels(orig) for orig in originals]
    mode_map = {"side_questions": "questions", "reanchor_only": "adjusted", "student": "original"}

    outputs_json: list[dict[str, Any]] = []
    for name, orig, labels in zip(names, originals, labels_by_field, strict=True):
        selected = mode_map.get(chosen[name], "original")
        entry: dict[str, Any] = {
            "predictor": run.path,
            "field": name,
            "kind": orig.kind,
            "labels": labels,
            "selected": selected,
        }
        if selected == "adjusted":
            param, start_vals = _effective_setting(orig, run.configs[name])
            _, fitted_vals = _effective_setting(orig, configs[name])
            entry["adjusted"] = {"parameter": param, "start": start_vals, "fitted": fitted_vals}
        outputs_json.append(entry)

    out: dict[str, Any] = {
        "kind": "side_questions",
        "examples": len(checkset),
        "outputs": outputs_json,
        "questions": [],
        "unused": [{"name": q.name, "text": q.instructions or q.name} for q in unused],
    }
    if not checkset:
        return out

    any_changed = bool(kept) or any(chosen[n] == "reanchor_only" for n in names)
    if not any_changed:
        return out

    # Separate question-free baseline probe (already cached by _options) and winner probe.
    base_raw = run.raw_answers(checkset)
    if kept:
        winner_all = prober.answers(checkset, originals + kept)
        winner_raw = dict(zip(names, winner_all[: len(names)], strict=True))
        side_matrix = np.column_stack([a[:, 0] for a in winner_all[len(names) :]])
        winner_q_key = Prober.request_key(originals + kept)
    else:
        winner_raw = base_raw
        side_matrix = np.zeros((len(checkset), 0))
        winner_q_key = Prober.request_key(originals)

    # Decode baseline (question-free + starting configs) and winner predictions.
    base_preds: list[dict[str, Any]] = []
    base_decided: list[list[tuple[int, float, list[float]]]] = []
    winner_preds: list[dict[str, Any]] = []
    winner_decided: list[list[tuple[int, float, list[float]]]] = []

    def _winner_decision(j: int, row_i: int, side_row: Any) -> Any:
        name = names[j]
        orig = originals[j]
        raw_vec = winner_raw[name][row_i]
        comb = combiners.get(name) if chosen[name] == "side_questions" else None
        if comb is not None:
            corrected = comb.predict(raw_vec[None, :], side_row[None, :] if comb.n_side else np.zeros((1, 0)))[0]
        else:
            corrected = uncorrected(orig, raw_vec)
        return decide(run.kinds[name], orig, configs[name], corrected, raw_vec)

    for i in range(len(checkset)):
        b_fields: dict[str, Any] = {}
        b_dec: list[tuple[int, float, list[float]]] = []
        w_fields: dict[str, Any] = {}
        w_dec: list[tuple[int, float, list[float]]] = []
        for j, (name, orig) in enumerate(zip(names, originals, strict=True)):
            b_raw = base_raw[name][i]
            b_ans = decide(run.kinds[name], orig, run.configs[name], uncorrected(orig, b_raw), b_raw)
            b_fields[name] = b_ans
            b_dec.append(_decided_index_and_value(orig, b_ans))

            w_ans = _winner_decision(j, i, side_matrix[i])
            w_fields[name] = w_ans
            w_dec.append(_decided_index_and_value(orig, w_ans))
        base_preds.append(b_fields)
        base_decided.append(b_dec)
        winner_preds.append(w_fields)
        winner_decided.append(w_dec)

    stated = [_stated_labels(ex, names, labels_by_field) for ex in checkset]

    score_cache: dict[tuple[int, tuple[str, ...]], float] = {}

    def _score_fields(i: int, field_map: dict[str, Any]) -> float:
        pred = dspy.Prediction(**field_map)
        key = (i, tuple(field_map[n].model_dump_json() for n in names))
        if key not in score_cache:
            score_cache[key] = run.result(checkset[i], pred)[0]
        return score_cache[key]

    # Per-output outcomes: compare each output's winner decision against the
    # question-free starting decision, holding other outputs at the winner.
    for j, (name, labels) in enumerate(zip(names, labels_by_field, strict=True)):
        changed_n = 0
        helped_n = 0
        hurt_n = 0
        before_hits = 0
        after_hits = 0
        all_stated = True
        for i in range(len(checkset)):
            b_idx = base_decided[i][j][0]
            w_idx = winner_decided[i][j][0]
            if b_idx != w_idx:
                changed_n += 1
                reverted = dict(winner_preds[i])
                reverted[name] = base_preds[i][name]
                eff = _effect(_score_fields(i, winner_preds[i]), _score_fields(i, reverted))
                helped_n, hurt_n = _tally(helped_n, hurt_n, eff)
            if not stated[i][j] or not labels:
                all_stated = False
            else:
                if 0 <= b_idx < len(labels) and labels[b_idx] == stated[i][j]:
                    before_hits += 1
                if 0 <= w_idx < len(labels) and labels[w_idx] == stated[i][j]:
                    after_hits += 1
        if all_stated:
            outputs_json[j]["before"] = before_hits / len(checkset)
            outputs_json[j]["after"] = after_hits / len(checkset)
        if changed_n:
            outputs_json[j]["changed"] = changed_n
        if helped_n:
            outputs_json[j]["helped"] = helped_n
        if hurt_n:
            outputs_json[j]["hurt"] = hurt_n

    if not kept:
        return out

    # Per-question ablation: replace question k's side probability with its check-set mean.
    mean_side = side_matrix.mean(axis=0)
    num_q = len(kept)
    without_preds: list[list[dict[str, Any]]] = [[{} for _ in range(len(checkset))] for _ in range(num_q)]
    without_decided: list[list[list[tuple[int, float, list[float]]]]] = [
        [[] for _ in range(len(checkset))] for _ in range(num_q)
    ]
    for k in range(num_q):
        for i in range(len(checkset)):
            ablated = side_matrix[i].copy()
            ablated[k] = mean_side[k]
            fields_k: dict[str, Any] = {}
            dec_k: list[tuple[int, float, list[float]]] = []
            for j, (name, orig) in enumerate(zip(names, originals, strict=True)):
                ans = _winner_decision(j, i, ablated)
                fields_k[name] = ans
                dec_k.append(_decided_index_and_value(orig, ans))
            without_preds[k][i] = fields_k
            without_decided[k][i] = dec_k

    # Pre-resolve trace IDs for check examples under the winner's question list
    # (read live via lookup so fresh probes for pruned kept questions are included).
    row_trace_ids: list[str] = []
    for ex in checkset:
        tid = lookup(prober.example_id_of(ex), winner_q_key)
        row_trace_ids.append(str(tid) if tid is not None else "")

    for k, q in enumerate(kept):
        yes_rows = [i for i in range(len(checkset)) if float(side_matrix[i, k]) >= 0.5]
        no_rows = [i for i in range(len(checkset)) if float(side_matrix[i, k]) < 0.5]

        q_outputs: list[dict[str, Any] | None] = [None] * len(names)
        for j, (name, orig) in enumerate(zip(names, originals, strict=True)):
            comb = combiners.get(name) if chosen[name] == "side_questions" else None
            if comb is not None and abs(float(comb.side_weights()[k])) > _WEIGHT_EPS:
                q_outputs[j] = {
                    "changed": 0,
                    "helped": 0,
                    "hurt": 0,
                    "yes": _lean(orig, without_decided[k], winner_decided, yes_rows, j),
                    "no": _lean(orig, without_decided[k], winner_decided, no_rows, j),
                }

        q_helped = 0
        q_hurt = 0
        changed_examples: list[dict[str, Any]] = []
        for i in range(len(checkset)):
            ex_outputs: list[dict[str, Any] | None] = [None] * len(names)
            any_flipped = False
            joint_without = dict(winner_preds[i])
            for j, (name, orig, labels) in enumerate(zip(names, originals, labels_by_field, strict=True)):
                if without_decided[k][i][j][0] == winner_decided[i][j][0]:
                    continue
                any_flipped = True
                joint_without[name] = without_preds[k][i][name]
                only_j = dict(winner_preds[i])
                only_j[name] = without_preds[k][i][name]
                eff_j = _effect(_score_fields(i, winner_preds[i]), _score_fields(i, only_j))
                correct = stated[i][j]
                if not correct:
                    forced_scores: list[float] = []
                    for ans_idx in range(orig.n_answers):
                        forced_map = dict(winner_preds[i])
                        forced_map[name] = forced_decision(run.kinds[name], orig, ans_idx)
                        forced_scores.append(_score_fields(i, forced_map))
                    correct = _only_best(labels, forced_scores)
                if q_outputs[j] is None:
                    q_outputs[j] = {
                        "changed": 0,
                        "helped": 0,
                        "hurt": 0,
                        "yes": _lean(orig, without_decided[k], winner_decided, yes_rows, j),
                        "no": _lean(orig, without_decided[k], winner_decided, no_rows, j),
                    }
                out_imp = q_outputs[j]
                assert out_imp is not None
                out_imp["changed"] += 1
                out_imp["helped"], out_imp["hurt"] = _tally(out_imp["helped"], out_imp["hurt"], eff_j)
                ex_outputs[j] = {
                    "before": without_decided[k][i][j][1],
                    "after": winner_decided[i][j][1],
                    "correct": correct,
                    "effect": eff_j,
                }
            if any_flipped:
                eff_all = _effect(_score_fields(i, winner_preds[i]), _score_fields(i, joint_without))
                q_helped, q_hurt = _tally(q_helped, q_hurt, eff_all)
                ex_entry: dict[str, Any] = {
                    "inputs": _sample_inputs(prober, checkset[i]),
                    "yes": float(side_matrix[i, k]) >= 0.5,
                    "effect": eff_all,
                    "outputs": ex_outputs,
                }
                if row_trace_ids[i]:
                    ex_entry["trace_id"] = row_trace_ids[i]
                changed_examples.append(ex_entry)

        # Clean up zero changed keys to match omitempty on Go wire structs.
        for imp in q_outputs:
            if imp is not None and imp["changed"] == 0:
                del imp["changed"]

        sampled = _sample_changed_per_output(changed_examples, len(names))
        out["questions"].append(
            {
                "name": q.name,
                "text": q.instructions or q.name,
                "yes": len(yes_rows),
                "no": len(no_rows),
                "helped": q_helped,
                "hurt": q_hurt,
                "outputs": q_outputs,
                "changed": {"count": len(changed_examples), "examples": sampled},
            }
        )

    return out
