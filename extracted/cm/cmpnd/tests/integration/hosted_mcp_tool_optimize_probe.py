"""Optimize a program whose rollouts call an MCP tool, through the whole complement.

A sibling of ``hosted_optimize_probe.py`` rather than a mode on it, for the same
reason that file is a script rather than a pytest module: the caller owns the
processes and the assertions. That caller is ``serve/ci/hosted_worker_stack.py``,
which boots serve, the optimizer, the worker-wasm executor, the credential service,
the LM endpoint and the tool server, registers the tool server, runs this, and then
reads what the executor and the tool server recorded.

So this file asserts almost nothing. It drives the client path a user drives —
``cmpnd.mcp_tools``, ``cmpnd.Client.deploy_program``, ``optimize_deployment`` — and writes the ids it
produced to ``--out`` as JSON.

**A rollout, not an execute.** The deployed-program tool path already has a lane
(``serve/ci/mcp_web_search_demo.py``): serve resolves a deployment's tools and mints a
token per tool onto an execute. The path this drives is the other one — the optimizer
minting from the run's grant onto every rollout batch — and the only thing that can
tell them apart is which calls happened inside the window the caller measures. So
there is deliberately **no standalone execute here**: every tool call between this
script's first line and its last belongs to a rollout, and the caller's counter
difference means one thing rather than two.

# A deterministic stand-in, driving a model that writes code

``dspy.RLM`` works by having the model write Python and running it, and the local
complement's LM is a stand-in that fills declared fields — it cannot write code. What
makes this run anyway is the stand-in's one answer rule: **each field's value is the
one the prompt's last demo shows**. RLM's action signature declares ``reasoning`` and
``code``, so a demo carrying tool-calling code in ``code`` is parroted on every turn,
and the kernel executes it. `TOOL_CALLING_TURN` below is that demo.

That is a deliberate use of the stand-in's documented behaviour and not a trick played
on it: what this lane is about is whether a tool call a program makes reaches a tool
server, and nothing here depends on a model having *chosen* to make it. A lane about
the choosing needs a real model, which is what ``--real-model`` is for.

# ReAct and RLM

``--tool-module react`` drives the outer kernel import. The default RLM path drives
its interpreter. Both use the registered tool and scoped authority on every rollout.

    CMPND_ENDPOINT=... CMPND_API_KEY=... CMPND_DEV_LM_API_HOST=... \\
      CMPND_TOOL_SERVER_URL=... python hosted_mcp_tool_optimize_probe.py --out result.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

import dspy

import cmpnd

# The four questions the stand-in tool server's catalogue holds, answered by one word
# each. Small on purpose: every rollout is a metric call, every metric call is a fresh
# kernel and a tool call, and the budget is what this lane's wall clock is made of.
EXAMPLES: list[dict[str, str]] = [
    {"question": "What colour is the sky on a clear day?", "answer": "blue"},
    {"question": "How many legs does a spider have?", "answer": "eight"},
    {"question": "What is the capital of France?", "answer": "paris"},
    {"question": "What gas do plants take in?", "answer": "carbon dioxide"},
]

# The tool this program calls, by the name the server lists it under. A literal rather
# than a value read from the environment: this name is written into the demo's source
# below, reaches the kernel in the bundle, and has to be the same name the org granted —
# a name resolved differently on either side would leave the run calling nothing while
# looking entirely healthy.
TOOL = "catalog_answer"

# The packager replaces this runtime tool with its pinned declaration of the same name.
catalog_answer: Any = None


class Research(dspy.Module):
    def __init__(self):
        super().__init__()
        self.solve = dspy.ReAct("question -> answer", tools=[catalog_answer], max_iters=1)

    def forward(self, question):
        return self.solve(question=question)


# The litellm model both roles use, matching the sibling probe's default so one sealed
# credential serves both lanes. Its PREFIX is what the platform files the provider
# credential under.
MODEL = os.environ.get("CMPND_OPTIMIZE_PROBE_MODEL") or "openai/deterministic"

# The turn the model "writes", carried as a demo so the stand-in parrots it.
#
# THREE PROPERTIES, EACH LOAD-BEARING:
#
#   * `catalog_answer(question, "sentence")` is POSITIONAL. The inner sandbox's stub
#     forwards names only and binds nothing, so the ordered parameter list travels on
#     the wire and the worker binds against it (`worker-wasm/src/tools.rs`). A
#     keyword-only call would bind correctly with that list absent.
#   * `question` is the program's own input, which RLM puts in the REPL as a variable.
#     So the answer differs per example rather than being one constant the search could
#     reach without ever calling anything.
#   * NO BLANK LINE anywhere in it. The stand-in reads a demo's field value up to the
#     first blank line, so a paragraph break here would truncate the code mid-statement
#     and every turn would be a SyntaxError.
#
# The result is read defensively because what the tool's result document looks like is
# the tool server's business: the worker forwards it verbatim and uninspected, and a
# program that crashed on an unexpected shape would report "the tool was not called".
TOOL_CALLING_TURN = (
    f"found = {TOOL}(question, 'sentence')\n"
    "parts = found.get('content', []) if isinstance(found, dict) else []\n"
    "text = parts[0].get('text', '') if parts and isinstance(parts[0], dict) else str(found)\n"
    "SUBMIT(answer=text)"
)

# What the demo says it is doing. Never read by anything — the stand-in parrots it into
# `reasoning` and RLM records it on the trajectory — but a trajectory a person opens
# should say why the turn looks the way it does.
TOOL_CALLING_REASONING = "the catalogue holds this question; look it up rather than answering from memory"


class ShortAnswer(dspy.Signature):
    """Answer the question by looking it up in the catalogue tool, not from memory."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def build_program(tool_server: str, credential: str, timeout_s: float, module_kind: str = "rlm") -> dspy.Module:
    """The RLM under optimization, with its tools and the turn that calls one.

    ``cmpnd.mcp_tools`` connects to the server FROM HERE, which is what tells the deploy
    which tools it is referring to; the credential it uses is this process's, and the one
    a deployed call spends is the one the org registered. Neither the program nor the
    kernel ever holds the second.

    ``api_base`` serves this process's own calls. Hosted, the run spends the credential
    the stack sealed for the org, at that credential's address: ``cmpnd.Client.deploy_program`` sends
    no ``api_base``.
    """
    api_base = os.environ.get("CMPND_DEV_LM_API_HOST") or ""
    if not api_base:
        raise SystemExit("CMPND_DEV_LM_API_HOST is unset — the workers' broker needs an api_base")

    dspy.configure(
        lm=dspy.LM(
            MODEL,
            api_key=os.environ.get("CMPND_DEV_LM_API_KEY") or "",
            api_base=api_base,
            temperature=0.0,
            # RLM writes code, so its turns are longer than a Predict's.
            max_tokens=2000,
            # A cached completion never leaves this process, and what this lane is about
            # is what crosses the worker boundary.
            cache=False,
        )
    )

    # `None` rather than an empty `Bearer`, because a server wanting no credential is a
    # different thing from one presented an empty one: the second composes `Authorization:
    # Bearer ` onto the request, and the HTTP client refuses to send it at all.
    auth = cmpnd.Bearer(credential) if credential else None
    listed = cmpnd.mcp_tools(tool_server, auth=auth, timeout_s=timeout_s)
    named = sorted(tool.name for tool in listed)
    if TOOL not in named:
        raise SystemExit(
            f"the tool server at {tool_server} lists {named}, which does not include {TOOL!r} — "
            "the program's turn calls a tool this server does not hold, so no run could reach one"
        )

    # THE ONE TOOL THIS PROGRAM CALLS, not every tool the server listed. `cmpnd.mcp_tools`
    # returns the server's whole listing, and the deploy refuses a program declaring a tool
    # nobody has granted — which is a real refusal and the wrong one to be testing here. The
    # harness grants exactly this tool and leaves the server's other one ungranted on
    # purpose, so that registering a server is visibly not the same act as permitting its
    # tools.
    tools = [tool for tool in listed if tool.name == TOOL]

    if module_kind == "react":
        global catalog_answer
        catalog_answer = tools[0]
        program = Research()
        args = {"question": EXAMPLES[0]["question"], "style": "sentence"}
        # One demo in both lines' shapes, because the program runs on whichever line its
        # bundle states. DSPy 3.4's turn names its call in `next_tool_name` and
        # `next_tool_args`; DSPy 3.5's names it in `tool_calls`. Each line renders only
        # its own signature's fields, so the other line's keys never reach its prompt.
        program.solve.react.demos = [
            dspy.Example(
                question=EXAMPLES[0]["question"],
                trajectory="",
                next_thought="Look up the catalogue entry",
                next_tool_name=TOOL,
                next_tool_args=args,
                tool_calls={"tool_calls": [{"name": TOOL, "args": args}]},
            )
        ]
        return program

    # Two turns, not one: the first runs the demo's code and submits. The second exists
    # only so a turn that failed has somewhere to be retried from, which is what turns a
    # transient refusal into a slower rollout rather than a failed one.
    program = dspy.RLM(ShortAnswer, tools=tools, max_iters=2)

    # THE DEMO IS THE WHOLE MECHANISM. See the module docstring: the stand-in answers each
    # declared field with the last demo's value, so this is what the kernel's model
    # "writes" on every turn. It carries no `repl_history` and no `variables_info` —
    # dspy renders a demo missing some fields as an ordinary turn with those marked not
    # supplied, and supplying a REPLHistory here would put a non-literal value into the
    # program state `cmpnd.packaging` has to carry.
    program.generate_action.demos = [
        dspy.Example(iteration="1/2", reasoning=TOOL_CALLING_REASONING, code=TOOL_CALLING_TURN)
    ]
    return program


def feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    """GEPA's feedback metric, written self-contained.

    Every import is inside the body because ``cmpnd.packaging`` walks this function's
    globals and refuses a metric referencing a module the kernel will not have.

    The catalogue answers in a sentence, so an exactly-right answer is not reachable and
    the seed candidate stays off the ceiling — which is what stops GEPA exiting after one
    iteration. Partial credit for a present answer is what carries that.
    """
    import dspy

    got = str(getattr(pred, "answer", "") or "").strip().lower()
    want = str(getattr(gold, "answer", "") or "").strip().lower()

    if got == want:
        return dspy.Prediction(score=1.0, feedback="exactly right")
    if want and want in got:
        # The catalogue's own sentence carries the expected word inside it, so this is
        # the score a rollout that actually called the tool earns.
        return dspy.Prediction(
            score=0.5,
            feedback=f"the catalogue's answer carried {want!r}; answer with that one word alone",
        )
    if got:
        return dspy.Prediction(
            score=0.25,
            feedback=f"answered {got!r} but the expected answer is {want!r}; look it up in the catalogue",
        )
    return dspy.Prediction(score=0.0, feedback=f"answered nothing; the expected answer is {want!r}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Optimize a tool-calling program through serve, the optimizer and the executor."
    )
    p.add_argument("--tool-source", choices=("generated", "authored"), default="generated")
    p.add_argument("--tool-module", choices=("rlm", "react"), default="rlm")
    p.add_argument("--deploy-only", action="store_true", help="Stop after creating the tool-calling deployment")
    p.add_argument("--out", required=True, help="write the ids this run produced here, as JSON")
    p.add_argument(
        "--metric-calls",
        type=int,
        default=12,
        help=(
            "GEPA's budget. One metric call is one rollout is one fresh kernel and one tool call. "
            "The sibling probe's default, because the caller asserts on the same thing it does: a "
            "run that stops after its seed evaluation never proposes and so never reaches the "
            "reflection turn."
        ),
    )
    p.add_argument("--timeout", type=float, default=1800.0, help="seconds to wait for the run to settle")
    p.add_argument(
        "--tool-server",
        default=os.environ.get("CMPND_TOOL_SERVER_URL", ""),
        help="the MCP server's credential-free URL, already registered to this org",
    )
    p.add_argument(
        "--tool-server-timeout",
        type=float,
        default=30.0,
        help="seconds to let the tool server answer the listing this process reads at package time",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    endpoint = os.environ.get("CMPND_ENDPOINT")
    api_key = os.environ.get("CMPND_API_KEY")
    if not endpoint or not api_key:
        raise SystemExit("CMPND_ENDPOINT and CMPND_API_KEY are required")
    if not args.tool_server:
        raise SystemExit(
            "--tool-server or CMPND_TOOL_SERVER_URL is required: this program has nothing to call without one"
        )
    # The credential this process connects with. Empty is allowed and is what a server
    # wanting none takes; it is read from the environment rather than taken as a flag
    # because a secret on a command line lands in shell history and in `ps` output.
    credential = os.environ.get("CMPND_TOOL_SERVER_CREDENTIAL", "")

    cmpnd.configure(api_key=api_key, endpoint=endpoint, project_tags=["hosted-mcp-tool-optimize-probe"])

    program = build_program(args.tool_server, credential, args.tool_server_timeout, args.tool_module)
    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    print(f"deploying {args.tool_module} calling {TOOL} on {args.tool_server} to {endpoint}", flush=True)
    # Both tool sources optimize through this client, and the generated source also deploys with it.
    client = cmpnd.Client(api_key=api_key, endpoint=endpoint)
    if args.tool_source == "authored":
        if args.tool_module != "react":
            raise ValueError("the authored tool probe uses ReAct")
        from cmpnd import authored, configuration, deployment

        demo = dict(getattr(program, "solve").react.demos[0])
        source = "\n".join(
            [
                "import dspy",
                "import cmpnd",
                f"dspy.configure(lm=dspy.LM({MODEL!r}, api_base={os.environ['CMPND_DEV_LM_API_HOST']!r}, cache=False))",
                f"tools = [tool for tool in cmpnd.mcp_tools({args.tool_server!r}) if tool.name == {TOOL!r}]",
                "class Research(dspy.Module):",
                "    def __init__(self):",
                "        super().__init__()",
                "        self.solve = dspy.ReAct('question -> answer', tools=tools, max_iters=1)",
                "    def forward(self, question):",
                "        return self.solve(question=question)",
                "program = Research()",
                f"program.solve.react.demos = [dspy.Example(**{demo!r})]",
            ]
        )
        with tempfile.TemporaryDirectory(prefix="cmpnd-react-source-") as directory:
            path = Path(directory) / "research.py"
            path.write_text(source)
            prepared = authored.prepare_file(path, api_key=api_key, endpoint=endpoint)
            deployed = deployment.deploy_bundle(
                prepared.bundle,
                prepared.facts,
                timeout=600,
                program_name=f"hosted_mcp_tool_optimize_probe-{uuid.uuid4().hex[:8]}",
                config=configuration.Config(api_key=api_key, endpoint=endpoint),
            )
    else:
        # A fresh program name gives each run its own program.
        named = cmpnd.Program(
            f"hosted_mcp_tool_optimize_probe-{uuid.uuid4().hex[:8]}", module=program, lm=dspy.settings.lm
        )
        deployed = client.deploy_program(named, metric=feedback_metric, timeout=600)
    print(f"deployed {deployed}", flush=True)
    # The durable execution complement exercises this same deployed program
    # without running GEPA, so each model and tool call belongs to one run.
    if args.deploy_only:
        Path(args.out).write_text(json.dumps({"parent_deployment_id": str(deployed)}) + "\n")
        return 0

    examples = [dspy.Example(**row).with_inputs("question") for row in EXAMPLES]
    print(f"optimizing with a budget of {args.metric_calls} metric calls", flush=True)
    out: dict[str, Any] = {
        "started_at": started_at,
        "parent_deployment_id": str(deployed),
        "tool": TOOL,
        "tool_server": args.tool_server,
    }

    result = client.optimize_deployment(
        str(deployed),
        optimizer="gepa",
        trainset=examples,
        valset=examples,
        metric=feedback_metric,
        reflection_lm=MODEL,
        # The workers require exactly one budget term rather than defaulting one, so a
        # run's spend is always something the caller asked for.
        config={"max_metric_calls": args.metric_calls},
        # One generation: the client-side loop's extra steps re-run the whole search and
        # would multiply this lane's wall clock without reaching a new hop.
        poll_interval=3.0,
        timeout=args.timeout,
    )

    # What the CALLER got, asserted here because here is the only place it can be. The
    # tool assertions are the harness's, off the executor's and the tool server's own
    # counters; these two are what a client sees and nothing else reports.
    if not result.deployment_id:
        raise SystemExit("the optimization returned no deployment at all")
    if result.deployment_id == str(deployed):
        raise SystemExit(
            f"the optimization returned its own parent {deployed} as the result, so no optimized "
            "program was ever materialized — the run's poll named no result program"
        )

    out["result_deployment_id"] = result.deployment_id
    out["score"] = result.score
    Path(args.out).write_text(json.dumps(out, indent=2) + "\n")
    print(f"optimized: {json.dumps(out)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
