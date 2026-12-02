"""Drive one real optimization through the whole hosted-worker complement.

A standalone script rather than a pytest module, for the reason
``optimization_run_probe.py`` next door is one: the caller owns the processes and
the assertions, and this half has to run under an interpreter that carries dspy
and an installed ``cmpnd``. That caller is ``serve/ci/hosted_worker_stack.py``,
which boots serve, the optimizer, the worker-wasm executor and the LM endpoint,
runs this, and then checks what the four of them recorded.

So this file deliberately asserts almost nothing. It drives the client path a
user drives — ``cmpnd.Client.deploy_program``, one run, ``optimize_deployment`` — and writes the
ids it produced to ``--out`` as JSON. Splitting it that way keeps every
platform-side check (the deployment's recorded worker, the run's terminal row,
the executor's instantiation counter) in one typed, unit-tested place instead of
half here and half there.

The program is intentionally tiny and its metric intentionally never scores 1.0.
A seed candidate that already scores perfectly makes GEPA exit after a single
iteration, which is a degenerate run: it never proposes, so the reflection hop
and the second evaluation pass — the two things this lane exists to exercise —
never happen. Partial credit for a wrong-but-present answer keeps the seed below
the ceiling whatever the model says.

**The run declares two LM bindings and its metric judges on the second.** That is
the case a metric had no way to ask for: a metric is user code, it reaches a model
the way the program's predictors do, and one that wanted a stronger judge than the
student was served the student's answer with nothing recording the substitution.
Both bindings spend the same credential unless the judge names its own, so a second
binding costs no extra setup — what differs is the token's model, which is what
reaches the provider and therefore what says which authority was spent.

**``--proposer`` drives the run's own instruction proposer**, which is the second
piece of user code a run can carry and the only one that runs on a verb of its own.
Five modes, and the caller's expectation differs by mode rather than the client
path doing:

    none      the platform's proposer, which is every other run in this lane
    example   ``python-sdk/examples/generalizing_proposer.py`` — the proposer the
              documentation teaches, imported here exactly as a user imports their
              own, so the documented example is driven against a real kernel rather
              than only unit-tested
    raising   a proposer that refuses every task, which must END the run: a search
              whose proposer never works has to say so rather than spend its budget
              arriving back at the instruction it started with
    instruction-proposer
              DSPy's own ``InstructionProposer(truncate_history_outputs=True)``,
              declared by the client, which the kernel rebuilds from its settings
              and hands the reflective records as DSPy objects
    strings   a proposer function that requires each record in DSPy's string form,
              the form ``dspy.GEPA`` hands a custom proposer locally, and raises on
              anything else

**``--credential`` and ``--judge-credential`` name the credentials a hosted call
spends**, each by the name an owner sealed it under. ``--credential`` is the run's
``provider=`` on ``deploy_program`` and ``optimize_deployment``, which every binding
that names none spends. ``--judge-credential`` is the System One judge's own
``cmpnd.SystemOne(model, provider=)``. Without either, a binding spends the org's
default credential.

The LM is read from ``CMPND_DEV_LM_API_HOST`` / ``CMPND_DEV_LM_API_KEY``, the
same two variables serve resolves its own operator-default credential from, so
the program and the platform cannot end up pointed at different endpoints.

    CMPND_ENDPOINT=... CMPND_API_KEY=... CMPND_DEV_LM_API_HOST=... \\
      python hosted_optimize_probe.py --out result.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

import dspy

# Four questions, answered by one word each. Small on purpose: every rollout is a
# metric call, every metric call instantiates a fresh kernel, and the budget below
# is what the whole lane's wall clock is made of.
EXAMPLES: list[dict[str, str]] = [
    {"question": "What colour is the sky on a clear day?", "answer": "blue"},
    {"question": "How many legs does a spider have?", "answer": "eight"},
    {"question": "What is the capital of France?", "answer": "paris"},
    {"question": "What gas do plants take in?", "answer": "carbon dioxide"},
]

# The litellm model name both roles use. Neither names a credential, so student and
# reflector spend the run's credential or the org default — which is what lets a single
# endpoint serve both. Overridable for a run against a real provider; the platform drops
# the first segment on the wire, so the LM endpoint is asked for `deterministic`.
MODEL = os.environ.get("CMPND_OPTIMIZE_PROBE_MODEL") or "openai/deterministic"

# The model the metric's judge runs on, and the name it selects it by.
#
# **A second model NAME, not a second provider and not a second credential.** A binding
# that names no credential spends the one the program's own model spends — which is what
# makes a second authority cost nothing to set up here. The two differ only in what the
# token's model says, and that difference is the whole of what this drives: the judge's
# calls reach the judge's model and the program's reach the program's, or the run is
# spending one authority for both and nothing says so.
#
# Overridable for a real-provider run, where the two names are the same model: two bindings
# on ONE model, spent for different things, is a case the design names — a target cannot
# tell those apart and a binding name can.
JUDGE_MODEL = os.environ.get("CMPND_OPTIMIZE_PROBE_JUDGE_MODEL") or "openai/judge-deterministic"
JUDGE_BINDING = "critic"

# The model a custom proposer spends, and the name it selects it by — a THIRD authority,
# for the judge's reasons above and one more: a proposer and a metric are both the author's
# code reaching a model, so a run that could not tell their calls apart could not say which
# of the two spent what. The binding name is the example's own (`lms["proposer-lm"]`), which
# is what a user reads in the documentation, so it is not this file's to choose.
PROPOSER_MODEL = os.environ.get("CMPND_OPTIMIZE_PROBE_PROPOSER_MODEL") or "openai/proposer-deterministic"
PROPOSER_BINDING = "proposer-lm"

# What the refusing proposer raises, as a module constant so it travels with the function
# into the sandbox — and so the lane downstream can look for these words in the sentence
# the run is settled with.
PROPOSER_REFUSAL = "this proposer refuses every task it is handed"

# The instruction the strings proposer writes, a module constant for the same reason.
STRINGS_PROPOSER_INSTRUCTION = "Answer the question with one lowercase word, and nothing else."


class ShortAnswer(dspy.Signature):
    """Answer the question with a single lowercase word or phrase."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def build_program() -> dspy.Module:
    """Point dspy at the LM the workers will call, and return the program.

    ``api_base`` and ``api_key`` serve this process's own calls. Hosted, the run
    spends the credential the stack sealed for the org, at that credential's address:
    ``cmpnd.Client.deploy_program`` sends neither the key nor the ``api_base``.
    """
    api_base = os.environ.get("CMPND_DEV_LM_API_HOST") or ""
    api_key = os.environ.get("CMPND_DEV_LM_API_KEY") or ""
    if not api_base:
        raise SystemExit("CMPND_DEV_LM_API_HOST is unset — the workers' broker needs an api_base")

    dspy.configure(
        lm=dspy.LM(
            MODEL,
            api_key=api_key,
            api_base=api_base,
            temperature=0.0,
            max_tokens=200,
            # A cached completion never leaves this process, and the point of the
            # lane is what crosses the worker boundary.
            cache=False,
        )
    )
    # The predictor declares the public question -> answer interface that serve
    # uses to validate the optimization dataset.
    return dspy.Predict(ShortAnswer)


def feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
    """GEPA's feedback metric, written self-contained, and it judges on a model of its own.

    Every import is inside the body because ``cmpnd.packaging`` walks this
    function's globals and refuses a metric that references a module the kernel
    will not have.

    Partial credit for a present-but-wrong answer is the deliberate part: it keeps
    the seed candidate off a perfect score, which is what stops GEPA exiting after
    one iteration. See the module docstring.

    **The sixth parameter is what this lane exists to drive.** A metric is user code and
    reaches a model the same way the program's predictors do; ``lms`` hands it the LMs the
    run declared, by name, and ``lms[JUDGE_BINDING]`` is an authority of its own rather
    than the program's, served at its own model. Declaring it does not change what the
    metric IS — five or more positional parameters still reads as a feedback metric.

    **The judge's verdict is folded into the FEEDBACK and never into the score**, so this
    lane stays deterministic: the score is exact-match arithmetic, which is what the
    iteration-count assertion downstream depends on. What the judge proves is that its call
    happened and reached its own model, which the provider's own record answers.

    ``lms`` defaults to ``None`` for a caller running this metric in-process, where no
    binding exists and no judge can be reached.
    """
    import dspy

    got = str(getattr(pred, "answer", "") or "").strip().lower()
    want = str(getattr(gold, "answer", "") or "").strip().lower()

    verdict = ""
    if lms is not None:
        judged = dspy.Predict("question, answer -> verdict: str")(
            question=str(getattr(gold, "question", "")),
            answer=got,
            # dspy's own per-call override: `Predict._forward_preprocess` resolves
            # `kwargs["lm"] or self.lm or settings.lm`, and a bound LM is a `dspy.BaseLM`.
            # Nothing here is a cmpnd spelling of something dspy already says.
            lm=lms[JUDGE_BINDING],
        )
        verdict = f" (the judge said {str(judged.verdict).strip()!r})"

    if got == want:
        return dspy.Prediction(score=1.0, feedback=f"exactly right{verdict}")
    if got:
        return dspy.Prediction(
            score=0.25,
            feedback=(f"answered {got!r} but the expected answer is {want!r}; answer in one lowercase word{verdict}"),
        )
    return dspy.Prediction(score=0.0, feedback=f"answered nothing; the expected answer is {want!r}{verdict}")


def system_one_metric(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
    """:func:`feedback_metric`, judging the way a System One judge written for a laptop does.

    The judge builds its own System One client with a model name and no binding: DSPy
    3.4's ``dspy.experimental.TypeSafe``, or on DSPy 3.5, which removed that client, a
    ``dspy.LM`` on a ``typesafe:`` model. Hosted, the kernel routes either through the
    run's System One binding, which the run declares with ``cmpnd.SystemOne``. The verdict
    goes into the feedback and never into the score, for :func:`feedback_metric`'s reason.

    The judge's imports sit inside the branch that only a hosted run reaches, because the
    decision types need a DSPy this client may not run.
    """
    import dspy

    got = str(getattr(pred, "answer", "") or "").strip().lower()
    want = str(getattr(gold, "answer", "") or "").strip().lower()

    verdict = ""
    if lms is not None:
        import dspy.experimental
        from dspy.experimental import Noul

        class Right(dspy.Signature):
            """Decide whether the answer is right."""

            question: str = dspy.InputField()
            answer: str = dspy.InputField()
            right: Noul = dspy.OutputField(desc="is the answer right")

        judge = dspy.Predict(Right)
        if hasattr(dspy.experimental, "TypeSafe"):
            judge.lm = dspy.experimental.TypeSafe("jev-latest")
        else:
            judge.lm = dspy.LM("typesafe:jev-latest", api_key="unused")
        judged = judge(question=str(getattr(gold, "question", "")), answer=got)
        verdict = f" (the judge put {judged.right.probability:.2f} on right)"

    if got == want:
        return dspy.Prediction(score=1.0, feedback=f"exactly right{verdict}")
    if got:
        return dspy.Prediction(
            score=0.25,
            feedback=(f"answered {got!r} but the expected answer is {want!r}; answer in one lowercase word{verdict}"),
        )
    return dspy.Prediction(score=0.0, feedback=f"answered nothing; the expected answer is {want!r}{verdict}")


def refuse_every_proposal(candidate, reflective_dataset, components):
    """A proposer that never works, which a run must not report as "no improvement".

    The failure this drives is the silent one. GEPA swallows a proposal that raises into
    "no proposal for this task" and carries on, which is right per-task — each task hands
    a proposer different records — so a proposer broken for every input otherwise spends
    the whole budget through that swallow and reports the seed candidate as the result.

    No ``lms`` parameter, deliberately: a proposer that reaches no model is a perfectly
    ordinary one, and this is the lane where that path is driven too.
    """
    raise RuntimeError(PROPOSER_REFUSAL)


def propose_from_strings(candidate, reflective_dataset, components):
    """A proposer function that reads its records the way ``dspy.GEPA`` hands them locally.

    Locally, a custom proposer receives each record as ``Inputs``, ``Generated Outputs`` and
    ``Feedback``, with every output and every input that is not one of DSPy's types as a
    string. This program's inputs are plain strings, so every value is one. Hosted, the kernel
    decodes the record a rollout wrote and hands a proposer function that same shape. Any
    other shape, or a value that is not a string, raises, and a proposer that raises on every
    task ends the run naming why.

    The rewrite itself is a fixed instruction: this run asks what a proposer receives, and
    reaching a model would add nothing to that.
    """
    for name in components:
        for record in reflective_dataset[name]:
            if set(record) != {"Inputs", "Generated Outputs", "Feedback"}:
                raise TypeError(f"a record of {name} has the keys {sorted(record)}, not DSPy's three")
            outputs = record["Generated Outputs"]
            values = [*record["Inputs"].values(), record["Feedback"]]
            values += list(outputs.values()) if isinstance(outputs, dict) else [outputs]
            for value in values:
                if not isinstance(value, str):
                    raise TypeError(f"a record of {name} holds a {type(value).__name__}, not a string: {value!r}")
    return {name: STRINGS_PROPOSER_INSTRUCTION for name in components}


def instruction_proposer():
    """DSPy's ``InstructionProposer`` with history compaction on, declared as a user declares it.

    The instance never travels: the SDK sends its settings, and the kernel rebuilds it and
    hands it the records as DSPy objects, so its compaction runs on a real ``History``.
    """
    from dspy.teleprompt.gepa.instruction_proposal import InstructionProposer  # noqa: PLC0415

    return InstructionProposer(truncate_history_outputs=True)


def example_proposer():
    """``examples/generalizing_proposer.py``, imported the way a user imports their own.

    An ordinary import off ``sys.path`` rather than a loader of this file's own, because
    the SDK recovers a proposer's source through ``sys.modules`` — a module assembled some
    other way cannot have its ``dspy.Signature`` recovered, and this lane would then be
    driving something a user's own import could not produce.

    Imported here rather than at module scope so a run that names no proposer does not
    depend on the examples directory being present.
    """
    examples = Path(__file__).resolve().parents[2] / "examples"
    if not examples.is_dir():
        raise SystemExit(f"no examples directory at {examples} — the documented proposer lives there")
    sys.path.insert(0, str(examples))
    from generalizing_proposer import propose  # noqa: PLC0415 - see the docstring

    return propose


def declared_proposer(mode: str):
    """The proposer this invocation drives, and the LM bindings the run declares with it.

    The bindings are the run's whole authority set, so they are decided here rather than
    beside the ``optimize`` call: the judge's binding is always declared because the metric
    always judges, and the proposer's is declared only when a proposer that can spend one
    is being driven — an undeclared name would then be the failure under test rather than
    the one this mode is about.
    """
    lms: dict[str, str] = {JUDGE_BINDING: JUDGE_MODEL}
    if mode == "none":
        return None, lms
    if mode == "raising":
        return refuse_every_proposal, lms
    if mode == "strings":
        return propose_from_strings, lms
    if mode == "instruction-proposer":
        return instruction_proposer(), lms
    lms[PROPOSER_BINDING] = PROPOSER_MODEL
    return example_proposer(), lms


def ungranted_binding_metric(gold, pred, trace=None, pred_name=None, pred_trace=None, lms=None):
    """The author's mistake, driven end to end: a metric that judges on a binding nobody granted.

    Identical to :func:`feedback_metric` in every other respect — same arithmetic, same
    feedback, same arity — because what is under test is the ONE difference: the name it
    selects an LM by is not in the set the run declared, so the kernel holds no broker for
    it.

    **What must happen, and what used to.** The kernel refuses the rollout, naming the
    binding, and the refusal escalates: the executor reports it, the optimizer aborts
    rather than scoring, the optimizer relays it, serve settles the run and writes the
    sentence on the row a caller reads. What it must NOT do is score 0.0 and keep going —
    which is what a metric raising inside dspy's threaded evaluation used to look like, and
    it reads as a search that converged on a bad candidate rather than as a program that
    cannot run.

    The name is a literal rather than a module constant read from the environment: this
    function's source is what reaches the kernel, and a name the kernel resolved differently
    from the one the run declared would test nothing at all.
    """
    import dspy

    got = str(getattr(pred, "answer", "") or "").strip().lower()
    want = str(getattr(gold, "answer", "") or "").strip().lower()

    if lms is not None:
        dspy.Predict("question, answer -> verdict: str")(
            question=str(getattr(gold, "question", "")),
            answer=got,
            lm=lms["auditor"],
        )

    if got == want:
        return dspy.Prediction(score=1.0, feedback="exactly right")
    return dspy.Prediction(score=0.25 if got else 0.0, feedback=f"the expected answer is {want!r}")


def report_the_refusal(optimize: Callable[[], Any], deployed: object, started_at: str, out: Path) -> int:
    """Require the run to fail naming the binding, and write what a caller was told.

    The two failures this separates are the whole point. A run that COMPLETES here is the
    silent-scoring class: the metric raised, dspy's threaded evaluation swallowed it into a
    0.0, and the search reported a converged answer over rollouts that never happened. A run
    that fails with a sentence naming neither the binding nor anything actionable is the
    other half — the refusal reached serve but arrived as noise, so the person reading it
    learns only that something went wrong hours in.

    The name is asserted on the CALLER's exception because this is the only side that holds
    it. Its journey to the row is the harness's to check, off `optimization_runs`.
    """
    import cmpnd

    try:
        result = optimize()
    except cmpnd.OptimizeFailed as refused:
        detail = refused.error or ""
        print(f"the run was refused: {detail}", flush=True)
        if "auditor" not in detail:
            raise SystemExit(
                f"the run failed, but the message names neither the binding nor what to do: {detail!r}. "
                "A caller reads this sentence on the run page, in the API and from the CLI, and it is "
                "the whole of what tells them their metric asked for a name they never declared"
            ) from refused
        out.write_text(
            json.dumps(
                {
                    "started_at": started_at,
                    "parent_deployment_id": str(deployed),
                    "run_id": refused.optimization_id or "",
                    "failure": detail,
                },
                indent=2,
            )
            + "\n"
        )
        return 0
    raise SystemExit(
        f"the run COMPLETED ({result.deployment_id}, score {result.score}) though its metric judges on "
        "a binding it never declared. Every rollout should have been refused by name; a completed run "
        "means they were scored instead, which is the silent substitution this whole mechanism deletes"
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Drive one optimization through serve, the optimizer and the executor.")
    p.add_argument("--out", required=True, help="write the ids this run produced here, as JSON")
    p.add_argument(
        "--metric-calls",
        type=int,
        default=12,
        help="GEPA's budget. One metric call is one rollout is one fresh kernel, so this is the wall clock.",
    )
    p.add_argument(
        "--proposer",
        choices=("none", "example", "raising", "instruction-proposer", "strings"),
        default="none",
        help=(
            "whose instruction proposer this run uses: the platform's, the documented "
            "example, one that refuses every task (which must end the run), a declared "
            "InstructionProposer with history compaction, or a function that requires "
            "DSPy's string records"
        ),
    )
    p.add_argument("--timeout", type=float, default=1800.0, help="seconds to wait for the run to settle")
    p.add_argument(
        "--label",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="a trace label the run starts with, which its rollout, metric and reflection traces carry; repeatable",
    )
    p.add_argument(
        "--judge",
        choices=("chat", "system-one"),
        default="chat",
        help=(
            "what the metric's judge binding is: a chat model, or a System One model it judges "
            "through DSPy's System One client"
        ),
    )
    p.add_argument(
        "--credential",
        default="",
        help=(
            "the name of the credential the deploy and the run name with provider=; "
            "without it, every binding that names none spends the org's default"
        ),
    )
    p.add_argument(
        "--judge-credential",
        default="",
        help="the name of the credential the System One judge names itself, with --judge system-one",
    )
    p.add_argument(
        "--metric-names-an-ungranted-binding",
        action="store_true",
        help=(
            "deploy the metric that judges on a binding the run does not declare, and require the "
            "run to FAIL naming it rather than scoring it"
        ),
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    endpoint = os.environ.get("CMPND_ENDPOINT")
    api_key = os.environ.get("CMPND_API_KEY")
    if not endpoint or not api_key:
        raise SystemExit("CMPND_ENDPOINT and CMPND_API_KEY are required")

    import cmpnd

    cmpnd.configure(api_key=api_key, endpoint=endpoint, project_tags=["hosted-optimize-probe"])

    program = build_program()
    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    client = cmpnd.Client(api_key=api_key, endpoint=endpoint)
    # Looked up by name before anything deploys, as a user writes it: a name the org does
    # not hold raises here and names the org's credentials.
    run_credential = client.get_provider(args.credential) if args.credential else None
    judge_credential = client.get_provider(args.judge_credential) if args.judge_credential else None
    metric = ungranted_binding_metric if args.metric_names_an_ungranted_binding else feedback_metric
    if args.judge == "system-one":
        metric = system_one_metric

    print(f"deploying to {endpoint}", flush=True)
    # A fresh program name gives each run its own program.
    named = cmpnd.Program(f"hosted_optimize_probe-{uuid.uuid4().hex[:8]}", module=program, lm=dspy.settings.lm)
    deployed = client.deploy_program(named, metric=metric, timeout=600, provider=run_credential)
    print(f"deployed {deployed}", flush=True)

    # One execute before the optimization, because it separates two failures that
    # otherwise arrive together: a program that cannot run at all, and a search
    # that cannot drive one. The answer's content is not asserted — the LM here is
    # a stub — only that the call came back.
    answered = client.run_deployment(deployed, question=EXAMPLES[0]["question"])
    print(f"executed once: {answered}", flush=True)

    examples = [dspy.Example(**row).with_inputs("question") for row in EXAMPLES]
    proposer, lms = declared_proposer(args.proposer)
    if args.judge == "system-one":
        # The judge's model declared as System One. It spends the credential it names, or
        # else the run's or the org's default, and that credential must serve system_one.
        lms = {**lms, JUDGE_BINDING: cmpnd.SystemOne(JUDGE_MODEL, provider=judge_credential)}
    print(
        f"optimizing with a budget of {args.metric_calls} metric calls, "
        f"proposer={args.proposer}, bindings={sorted(lms)}, "
        f"credential={args.credential or 'the org default'}, "
        f"metric judges on {'a binding nobody granted' if args.metric_names_an_ungranted_binding else 'its own'}",
        flush=True,
    )
    out: dict[str, Any] = {
        "started_at": started_at,
        "parent_deployment_id": str(deployed),
        "proposer": args.proposer,
        "judge": args.judge,
    }

    def optimize() -> Any:
        """One call, every mode. A nested function rather than a call site per mode, so no
        mode can drift onto a budget, a binding set or a proposer another does not use."""
        return client.optimize_deployment(
            str(deployed),
            optimizer="gepa",
            trainset=examples,
            valset=examples,
            # `feedback_metric`, or the one judging on a name the run never declares. Both
            # reach the kernel as recovered source, so the mistake is built into the bundle
            # rather than passed at run time — which is what an author's mistake also is.
            metric=metric,
            reflection_lm=MODEL,
            # This run's own proposer, or `None` for the platform's. It travels in the
            # bundle as `proposer.py` and runs in a kernel per proposal, from its own
            # recovered source, exactly as the metric does.
            proposer=proposer,
            # The run's LMs, under the names its own code selects them by: the metric's
            # judge, and the proposer's model when one is being driven. The dispatch
            # resolves each binding's credential — its own, else the run's, else the org
            # default — and mints each its OWN token, which is what makes these separate
            # authorities rather than relabellings of the program's.
            lms=lms,
            # The workers require exactly one budget term rather than defaulting one, so
            # a run's spend is always something the caller asked for.
            config={"max_metric_calls": args.metric_calls},
            # One generation: the client-side loop's extra steps re-run the whole search
            # and would multiply the lane's wall clock without reaching a new hop.
            poll_interval=3.0,
            timeout=args.timeout,
            # The run's credential, which every binding that names none spends: the
            # program's model, the reflection model and a chat judge.
            provider=run_credential,
            # The run's trace labels, or none: serve keeps them on the run and sends them
            # to every producer of the run's traces.
            labels=dict(pair.split("=", 1) for pair in args.label) or None,
        )

    # The binding mistake's whole result is its refusal, so it returns from there rather
    # than falling through to the assertions below, which ask what an optimized program
    # came back.
    if args.metric_names_an_ungranted_binding:
        return report_the_refusal(optimize, deployed, started_at, Path(args.out))

    try:
        result = optimize()
    except cmpnd.OptimizeFailed as refused:
        # **The refusal IS the result for one mode**, and the client is where that claim
        # has to be made: a run whose proposer never worked must reach the caller as a
        # failure rather than as a completed run holding the instruction it started with,
        # and only the caller can say which of those it got. What the failure SAYS is
        # checked downstream, against the row serve settled — the sentence travels a
        # producer's record, serve's watcher and the status route to get here.
        if args.proposer != "raising":
            raise
        out["failure"] = str(refused)
        print(f"the run was refused, as this proposer must be: {refused}", flush=True)
        Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
        return 0
    if args.proposer == "raising":
        raise SystemExit(
            f"the optimization COMPLETED with {result.deployment_id} and a score of {result.score}, "
            "though its proposer refused every task it was handed. A search whose proposer never "
            "worked has nothing to improve on, so this run reported the candidate it started with "
            "as a result — which is the silent failure a custom proposer must not be able to cause"
        )

    # What the CALLER got, asserted here because here is the only place it can be:
    # every other check in this lane reads serve's own rows, and the two questions a
    # client actually asks — "is there an optimized program" and "how good is it" —
    # are answered by the optimize envelope alone.
    #
    # Both failed silently for every run on the hosted workers until CMP-832: with no
    # `result_program_id` on the worker's poll, serve materializes no child and the SDK
    # falls back to the deployment it started from, so `optimize()` returns the SEED
    # program looking entirely healthy — ready status, executable, correct worker. The
    # identity check is what tells that apart from a real result, and it is the one
    # this lane recorded and did not make.
    assert result.deployment_id, "the optimization returned no deployment at all"
    assert result.deployment_id != str(deployed), (
        f"the optimization returned its own parent {deployed} as the result, so no optimized "
        "program was ever materialized — the run's poll named no result program"
    )
    assert result.score is not None, (
        f"the optimization returned {result.deployment_id} with no score: the terminal poll "
        "carried no `best_score`, so nothing on this path can say how good the result is"
    )

    out["result_deployment_id"] = result.deployment_id
    out["score"] = result.score
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(f"optimized: {json.dumps(out)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
