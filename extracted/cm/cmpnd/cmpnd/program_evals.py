"""Platform evals: the checks, the bundle and the HTTP calls behind ``Client.push_eval``.

A platform eval is a ``dspy.Evaluate`` pushed to a program: its devset rows, its metric's
source and the judge models the metric spends. Serve stores them under an eval name, and a
run scores one deployment of the program with them.
"""

from __future__ import annotations

import dataclasses
import inspect
import io
import json
import math
import sys
import urllib.parse
import zipfile
from dataclasses import dataclass, field
from typing import Any

from . import _http, optimization, packaging

DEFAULT_JUDGE = "judge-lm"

# The optimizer holds an eval run's devset in memory under a fixed allowance per run, and
# refuses a devset whose measured size passes it: each row's JSON as it keeps it, and
# EXAMPLE_OVERHEAD_BYTES beside each row, plus the generated metric's text. These are
# optimization.DatasetAllowanceBytes and optimization.ExampleOverheadBytes in optimizer/,
# which docs/worker-api.yaml states. Serve refuses a count no devset can fit
# (programevalsapi.MaxEvalExamples).
DATASET_ALLOWANCE_BYTES = 16 << 20
EXAMPLE_OVERHEAD_BYTES = 256

_WRAP = "Wrap the metric in a module-level function, because a worker runs the metric from its source."


@dataclass(frozen=True)
class ProgramEval:
    """A pushed eval: its id, name, row count and the judges it recorded."""

    id: str
    name: str
    example_count: int
    judges: dict[str, dict[str, Any]] = field(default_factory=dict)


@dataclass(frozen=True)
class EvalRun:
    """One run of an eval on a deployment."""

    id: str
    status: str
    deployment_id: str | None = None
    scored: int | None = None
    total: int | None = None
    score: float | None = None
    error: str | None = None


@dataclass(frozen=True)
class CheckedEval:
    """A ``dspy.Evaluate`` that passed the push checks."""

    rows: list[dict[str, dict[str, Any]]]
    input_fields: list[str]
    label_fields: list[str]
    metric: Any
    failure_score: float


def check_evaluate(evaluate: Any) -> CheckedEval:
    """Refuse an ``Evaluate`` that cannot be pushed, before any request.

    The bundle builder checks the metric's source. ``build_eval_bundle`` writes the metric
    out alone, and an authored eval file ships whole with its includes.
    """
    devset = list(getattr(evaluate, "devset", None) or [])
    if not devset:
        raise ValueError("the evaluate has an empty devset, so there is nothing to score")
    metric = getattr(evaluate, "metric", None)
    if metric is None:
        raise ValueError("the evaluate has no metric. Pass metric= to dspy.Evaluate")
    if not callable(metric):
        raise ValueError(f"the evaluate's metric is not callable. {_WRAP}")
    qualname = getattr(metric, "__qualname__", None)
    if getattr(metric, "__name__", None) == "<lambda>" or (isinstance(qualname, str) and "<locals>" in qualname):
        raise ValueError(f"the metric is a lambda, a nested function or a closure. {_WRAP}")
    try:
        inspect.signature(metric).bind(None, None)
    except TypeError as exc:
        raise ValueError(f"the metric must accept (example, pred): {exc}") from None
    except ValueError:
        pass
    rows = optimization._split_rows(devset, "devset", None, argument=False)
    input_sets = {tuple(sorted(row["inputs"])) for row in rows}
    if len(input_sets) > 1:
        raise ValueError(
            "devset rows state different input fields: "
            + " and ".join(str(list(each)) for each in sorted(input_sets))
            + ". Every row must call with_inputs() with the same fields."
        )
    refuse_over_allowance(held_bytes(rows))
    label_fields = sorted({key for row in rows for key in row["labels"]})
    failure = getattr(evaluate, "failure_score", 0.0)
    failure_score = float(failure if failure is not None else 0.0)
    if not math.isfinite(failure_score):
        raise ValueError(f"failure_score must be a finite number, and the evaluate's is {failure_score}")
    return CheckedEval(
        rows=rows,
        input_fields=list(next(iter(input_sets))),
        label_fields=label_fields,
        metric=metric,
        failure_score=failure_score,
    )


def judges_of(metric: Any, lms: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    """The judge bindings an eval records: ``judge-lm`` plus each LM in ``lms``.

    ``judge-lm`` is ``dspy.settings.lm`` when the push runs. An LM that holds a provider
    credential is refused, because a run spends the credentials the organization sealed.
    A metric reads a declared LM by name through its ``lms`` parameter, and the kernel passes
    ``lms`` only to a metric that names the parameter, so declaring ``lms`` for a metric
    without an explicit ``lms`` parameter is refused. ``**kwargs`` does not receive it.
    """
    import dspy

    from .lm_configuration import HostedLM, lm_binding, refuse_stated_model_type

    def bind(lm: Any, subject: str) -> dict[str, Any]:
        entry = lm_binding(lm, subject, sampling_keys=optimization.SAMPLING_KEYS)
        refuse_stated_model_type(lm, subject)
        if not isinstance(lm, (HostedLM, str)):
            optimization._refuse_credential_on(lm, entry["model"], subject)
        return entry

    judges: dict[str, dict[str, Any]] = {}
    if lms:
        optimization._lms_config({}, lms)
        if not _takes_lms(metric):
            raise ValueError(
                "lms= is declared, and the metric has no explicit `lms` parameter to select a judge by "
                "name. A worker passes the judges only to a parameter named `lms`, never to **kwargs. "
                "Add `lms=None` to the metric's signature"
            )
    default = dspy.settings.lm
    if default is not None:
        judges[DEFAULT_JUDGE] = bind(default, "the default LM")
    for name, lm in (lms or {}).items():
        judges[name] = bind(lm, f"lms[{name!r}]")
    return judges


def _takes_lms(metric: Any) -> bool:
    try:
        parameters = inspect.signature(metric).parameters.values()
    except (TypeError, ValueError):
        return True
    return any(
        p.name == "lms" and p.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
        for p in parameters
    )


def judge_declarations(lms: dict[str, Any] | None) -> dict[str, Any]:
    """The LM declarations of the judges a push records, by binding name.

    A ``cmpnd.SystemOne`` judge, or a DSPy LM DSPy reads as a System One model, declares the
    ``system_one`` protocol, and the kernel builds a System One client for its binding from
    the declaration.
    """
    import dspy

    from . import lm_configuration

    bindings: dict[str, Any] = {}
    if dspy.settings.lm is not None:
        bindings[DEFAULT_JUDGE] = dspy.settings.lm
    bindings.update(lms or {})
    return lm_configuration.resolve(bindings, require_all=False)


# Go's encoder escapes these for HTML, so a row the optimizer holds spells them as \uXXXX.
_GO_ESCAPES = {"<": "\\u003c", ">": "\\u003e", "&": "\\u0026", "\u2028": "\\u2028", "\u2029": "\\u2029"}


def held_bytes(rows: list[dict[str, dict[str, Any]]], code: str = "") -> int:
    """What the optimizer holds of a devset: each row's JSON and EXAMPLE_OVERHEAD_BYTES.

    The optimizer keeps each row re-encoded by Go's encoder: compact, keys sorted, and
    ``<``, ``>`` and ``&`` escaped. A number may be spelled a few bytes apart from Go's,
    which the per-row overhead dwarfs. ``code`` is the generated metric's text, which the
    optimizer counts too.
    """
    held = len(code.encode())
    for row in rows:
        text = json.dumps(row, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
        for raw, escaped in _GO_ESCAPES.items():
            text = text.replace(raw, escaped)
        held += len(text.encode()) + EXAMPLE_OVERHEAD_BYTES
    return held


def refuse_over_allowance(held: int) -> None:
    """Refuse a devset the optimizer would refuse at upload for its measured size."""
    if held > DATASET_ALLOWANCE_BYTES:
        raise ValueError(
            f"the evaluate's devset takes {held:,} bytes as the optimizer holds it, each example's JSON "
            f"and {EXAMPLE_OVERHEAD_BYTES} bytes beside it, more than the {DATASET_ALLOWANCE_BYTES >> 20} MiB "
            "each eval run may hold. Push a sample of the devset, or split it into several evals."
        )


def build_eval_bundle(
    rows: list[dict[str, dict[str, Any]]], metric: Any, declarations: dict[str, Any] | None = None
) -> bytes:
    """The eval's zip: ``devset.ndjson`` and ``metric.py``.

    ``metric.py`` ends by restoring ``declarations``, the judges' LM declarations, when there
    are any.
    """
    source = packaging._generate_metric_source(metric)
    if source is None:
        raise ValueError(f"could not recover source for metric {getattr(metric, '__name__', metric)!r}. {_WRAP}")
    if declarations:
        source += "\n" + optimization.lm_restore_preamble(declarations)
    refuse_over_allowance(held_bytes(rows, source))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("devset.ndjson", "\n".join(json.dumps(row) for row in rows) + "\n")
        zf.writestr("metric.py", source)
    return buf.getvalue()


def _eval_run(body: dict[str, Any]) -> EvalRun:
    return EvalRun(
        id=body["eval_run_id"],
        status=body["status"],
        deployment_id=body.get("deployment_id"),
        scored=body.get("scored"),
        total=body.get("total"),
        score=body.get("score"),
        error=body.get("error"),
    )


def push(
    api: _http.ApiClient,
    program_id: str,
    name: str,
    evaluate: Any,
    lms: dict[str, Any] | None,
    *,
    api_key: str,
    endpoint: str,
) -> ProgramEval:
    """Check ``evaluate``, create the eval on serve and upload its bundle."""
    checked = check_evaluate(evaluate)
    judges = judges_of(checked.metric, lms)
    return publish(
        api,
        program_id,
        name,
        bundle=build_eval_bundle(checked.rows, checked.metric, judge_declarations(lms)),
        example_count=len(checked.rows),
        input_fields=checked.input_fields,
        label_fields=checked.label_fields,
        judges=judges,
        failure_score=checked.failure_score,
        api_key=api_key,
        endpoint=endpoint,
    )


def publish(
    api: _http.ApiClient,
    program_id: str,
    name: str,
    *,
    bundle: bytes,
    example_count: int,
    input_fields: list[str],
    label_fields: list[str],
    judges: dict[str, dict[str, Any]],
    failure_score: float,
    api_key: str,
    endpoint: str,
) -> ProgramEval:
    """Create the eval on serve, upload its bundle and print each recorded judge."""
    created = api.post(
        f"/api/v1/programs/{program_id}/program-evals",
        json={
            "name": name,
            "example_count": example_count,
            "input_fields": input_fields,
            "label_fields": label_fields,
            "judges": judges,
            "failure_score": failure_score,
        },
    )
    upload_url = created.get("upload_url")
    if not upload_url:
        raise _http.ApiError("serve did not return an upload_url for the eval bundle")
    headers = {"Content-Type": "application/zip", **_http.upload_auth_headers(upload_url, endpoint, api_key)}
    with _http.new_client(timeout=api.configured_timeout()) as client:
        response = client.put(upload_url, content=bundle, headers=headers)
    if not response.is_success:
        raise _http.ApiError(
            f"failed to upload the bundle of eval {name!r} ({created['id']}): HTTP {response.status_code}: "
            f"{(response.text or '').strip()[:400]}. The eval is unfinished. Pushing again under the name "
            f"{name!r} replaces it.",
            status_code=response.status_code,
        )
    for binding, judge in judges.items():
        print(f"push_eval: {binding} judges with {judge['protocol']} {judge['model']}", file=sys.stderr)
    if DEFAULT_JUDGE not in judges:
        print(f"push_eval: no default LM is configured, so {DEFAULT_JUDGE} records no judge", file=sys.stderr)
    return ProgramEval(id=created["id"], name=created.get("name", name), example_count=example_count, judges=judges)


def list_evals(api: _http.ApiClient, program_id: str) -> list[ProgramEval]:
    """The ready evals of a program."""
    body = api.get(f"/api/v1/programs/{program_id}/program-evals")
    rows = body.get("program_evals", []) if isinstance(body, dict) else body
    return [
        ProgramEval(
            id=row["id"],
            name=row["name"],
            example_count=row.get("example_count", 0),
            judges=row.get("judges") or {},
        )
        for row in rows
    ]


class DeploymentOfAnotherProgram(ValueError):
    """The deployment an eval start names is a version of another program than the one stated."""


def run(api: _http.ApiClient, deployment_id: str, name: str, program_id: str, program: str | None = None) -> EvalRun:
    """Start the named eval on a deployment, stating the program the caller means.

    Serve refuses a deployment of another program, so the start needs no read of the
    deployment and no ``deployments:read``. ``program`` is how the refusal names the
    program, ``program_id`` when omitted.
    """
    path = f"/api/v1/deployments/{deployment_id}/program-evals/{urllib.parse.quote(name, safe='')}/runs"
    try:
        body = api.post(path, json={"program_id": program_id})
    except _http.ApiError as exc:
        if exc.error_code == "eval_of_another_program":
            named = program or program_id
            raise DeploymentOfAnotherProgram(
                f"deployment {deployment_id} is not a version of {named}, so it cannot run {named}'s evals"
            ) from None
        raise
    return dataclasses.replace(_eval_run(body), deployment_id=deployment_id)


def get_run(api: _http.ApiClient, run_id: str) -> EvalRun:
    """The state of an eval run."""
    return _eval_run(api.get(f"/api/v1/eval-runs/{run_id}"))


def cancel(api: _http.ApiClient, run_id: str) -> EvalRun:
    """Cancel a running or queued eval run, and return it cancelled.

    A run that already completed or failed raises the refusal `eval_run_settled`,
    whose values name its status.
    """
    return _eval_run(api.post(f"/api/v1/eval-runs/{run_id}/cancel"))
