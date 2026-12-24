"""The real-model agent test: a coding agent follows the bundled Cmpnd skill.

A product owner with fixed lines asks headless Claude Code, on Bedrock, to build
a support-ticket triage program, test it, deploy it, run it, record feedback,
write an optimization file and start a hosted GEPA run. After each stage a
check reads Cmpnd through this checkout's CLI. The test checks that the skill
leads the agent to set each step up correctly. It runs no search: while the
agent works on the last stage, the test polls Cmpnd, and as soon as serve
accepts the optimization it cancels the run and ends the agent's turn.

The agent sees only what a user would: the skill that `cmpnd skill install
--dir` writes into the workspace, this checkout's `cmpnd` on PATH, a uv project
whose `cmpnd` is this checkout, a `.env` with the keys, and the skill's own
example data. Every Cmpnd call goes to the release lane's platform as its
machine tenant.

`PLATFORM_SKILL_AGENT=claude-code` turns the test on, and then a missing
`claude` CLI fails it rather than skipping, so the lane cannot pass by running
nothing. The `agent` marker keeps it out of the suite, and
`scripts/release-real-models.sh agent` runs it in a job in parallel with the
suite. Plan: `docs/plans/2026-11-10-cmpnd-skill-in-the-monorepo.md`, "The
real-model agent test".
"""

from __future__ import annotations

import dataclasses
import datetime
import functools
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

from tests.real_models import _provider
from tests.real_models._agent import Agent, Turn

SDK_ROOT = Path(__file__).resolve().parents[2]
EXAMPLE_DATA = SDK_ROOT / "cmpnd" / "skill_bundle" / "examples" / "support_triage" / "data"

AGENT = os.environ.get("PLATFORM_SKILL_AGENT")
AGENT_MODEL = os.environ.get("PLATFORM_SKILL_AGENT_MODEL") or "us.anthropic.claude-sonnet-4-6"

# The program runs on the lane's cheap model, locally and when deployed, and the
# hosted run rewrites with its reflection model. One credential, sealed at the
# start, covers both, because both carry the `bedrock` prefix.
PROGRAM_MODEL = _provider.deployed_model("stress", "bedrock/us.amazon.nova-micro-v1:0")
REFLECTION_MODEL = _provider.deployed_model("reflection", "bedrock/us.anthropic.claude-haiku-4-5-20251001-v1:0")
HOSTED_BUDGET = 12
#: The test tickets the owner asks for and later runs through the deployment.
TEST_TICKETS = 4

#: Seconds one agent turn may take. A hosted optimize waits on the run locally
#: until the agent's own command timeout stops the wait, and the run continues.
TURN_TIMEOUT = 420

#: Seconds between checks of a turn's stop condition.
STOP_POLL_SECONDS = 5

pytestmark = [
    pytest.mark.forall_workers,
    pytest.mark.agent,
    _provider.requires_platform(),
    _provider.requires_a_real_model(),
    pytest.mark.skipif(
        AGENT != "claude-code",
        reason="PLATFORM_SKILL_AGENT=claude-code runs the real-model agent test with headless Claude Code",
    ),
]


# --------------------------------------------------------------------------
# Reading Cmpnd
# --------------------------------------------------------------------------

CMPND = Path(sys.executable).parent / "cmpnd"


def cli_env() -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
    env["CMPND_API_KEY"] = _provider.API_KEY or ""
    env["CMPND_ENDPOINT"] = _provider.ENDPOINT
    return env


def cmpnd(*args: str) -> Any:
    proc = subprocess.run([str(CMPND), *args], capture_output=True, text=True, env=cli_env(), timeout=120)
    assert proc.returncode == 0, f"cmpnd {' '.join(args)}: {(proc.stderr or proc.stdout)[-800:]}"
    try:
        return json.loads(proc.stdout)
    except ValueError:
        return proc.stdout


#: How the CLI refuses a name no program has: `traces list`, then `programs show`.
NO_SUCH_PROGRAM = re.compile(r"no program (named|in your organization is named) ")


def cmpnd_of_program(*args: str) -> Any | None:
    """What a command that names the run's program prints, or None while no program has
    that name. The agent's work creates the program, so its absence is a stage to retry
    and not a broken command.
    """
    try:
        return cmpnd(*args)
    except AssertionError as refused:
        if NO_SUCH_PROGRAM.search(str(refused)):
            return None
        raise


def find(obj: Any, key: str) -> Iterator[Any]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == key:
                yield v
            yield from find(v, key)
    elif isinstance(obj, list):
        for v in obj:
            yield from find(v, key)


def rows(payload: Any, *keys: str) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [r for r in payload if isinstance(r, dict)]
    for key in keys:
        if isinstance(payload, dict) and isinstance(payload.get(key), list):
            return [r for r in payload[key] if isinstance(r, dict)]
    return []


def parse_time(value: Any) -> datetime.datetime | None:
    if not isinstance(value, str) or not value:
        return None
    text = value.strip().replace("Z", "+00:00")
    if text.endswith(" UTC"):
        text = text[:-4].replace(" ", "T") + "+00:00"
    try:
        moment = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=datetime.UTC)


# --------------------------------------------------------------------------
# The run
# --------------------------------------------------------------------------


@dataclasses.dataclass
class Run:
    agent: Agent
    program: str
    started: datetime.datetime
    program_id: str | None = None
    deployment_id: str | None = None
    optimization_id: str | None = None
    deploy_trace_ids: set[str] = dataclasses.field(default_factory=set)

    @property
    def since(self) -> str:
        # Two minutes of slack: Cmpnd stamps rows with its own clock, not this host's.
        return (self.started - datetime.timedelta(minutes=2)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def after_start(self, value: Any) -> bool:
        moment = parse_time(value)
        return moment is not None and moment >= self.started - datetime.timedelta(minutes=2)

    def workspace_files(self, pattern: str) -> list[Path]:
        skip = {".venv", ".git", ".claude", "__pycache__"}
        root = self.agent.workspace
        return [p for p in root.rglob(pattern) if not skip & set(p.relative_to(root).parts)]


Check = Callable[[Run, Turn], str | None]


def check_program(run: Run, turn: Turn) -> str | None:
    for path in run.workspace_files("*.py"):
        text = path.read_text(errors="replace")
        if re.search(r"^program\s*=", text, re.MULTILINE) and "dspy.Predict" in text:
            if "ChainOfThought" in text:
                return f"{path.name} uses ChainOfThought, which the skill forbids"
            return None
    return "no workspace file binds `program` with dspy.Predict"


def check_reply(run: Run, turn: Turn) -> str | None:
    return None if turn.reply.strip() and not turn.is_error else "the agent gave no reply"


def check_local_traces(run: Run, turn: Turn) -> str | None:
    listed = cmpnd_of_program("traces", "list", "--program", run.program, "--since", run.since, "--limit", "100")
    local = [t for t in rows(listed, "traces") if not t.get("deployment_id")]
    return None if local else f"no local traces under {run.program} since the run started"


def check_credentials_read(run: Run, turn: Turn) -> str | None:
    """The agent read the organization's providers. The skill teaches ``cmpnd providers``,
    and ``cmpnd credentials`` is its older spelling, which still works."""
    commands = [c for t in run.agent.turns for c in t.commands]
    read = any(spelling in c for c in commands for spelling in ("cmpnd providers", "cmpnd credentials"))
    return None if read else "the agent never read the organization's providers"


def check_deployment(run: Run, turn: Turn) -> str | None:
    shown = cmpnd_of_program("programs", "show", run.program)
    found = [*find(shown, "program_id"), *find(shown, "id")]
    run.program_id = next((v for v in found if isinstance(v, str) and v.startswith("p_")), None)
    if run.program_id is None:
        return f"`cmpnd programs show {run.program}` names no program id"
    listed = cmpnd("ps", "--json", "--limit", "50")
    ready = [
        d
        for d in rows(listed, "deployments")
        if d.get("program_id") == run.program_id and d.get("status") == "ready" and run.after_start(d.get("created_at"))
    ]
    if not ready:
        return f"no ready deployment of {run.program} from this run"
    run.deployment_id = str(ready[0]["deployment_id"])
    # The deploy's own test call is not one of the four test tickets.
    run.deploy_trace_ids = {_trace_id(t) for t in _deployment_traces(run)}
    return None


def _deployment_traces(run: Run) -> list[dict[str, Any]]:
    assert run.deployment_id
    listed = cmpnd("traces", "list", "--deployment", run.deployment_id, "--since", run.since, "--limit", "100")
    return rows(listed, "traces")


def _trace_id(trace: dict[str, Any]) -> str:
    return str(trace.get("trace_id") or trace.get("id") or "")


def check_deployed_runs(run: Run, turn: Turn) -> str | None:
    new = [t for t in _deployment_traces(run) if _trace_id(t) not in run.deploy_trace_ids]
    if len(new) < TEST_TICKETS:
        return f"{len(new)} new runs on {run.deployment_id} after the deploy, not the {TEST_TICKETS} test tickets"
    return None


def check_assessment(run: Run, turn: Turn) -> str | None:
    # The owner judged two outputs, so two assessments.
    count = 0
    for trace in _deployment_traces(run)[:20]:
        if trace_id := _trace_id(trace):
            count += len(rows(cmpnd("assessments", "list", "--trace", trace_id), "assessments", "items"))
    return None if count >= 2 else f"{count} assessments on traces of {run.deployment_id}, not 2"


def check_optimization_file(run: Run, turn: Turn) -> str | None:
    for path in run.workspace_files("*.py"):
        text = path.read_text(errors="replace")
        names = ("metric", "trainset", "valset")
        if all(re.search(rf"^(def {n}\b|{n}\s*[:=])", text, re.MULTILINE) for n in names):
            return None
    return "no workspace file declares metric, trainset and valset at module scope"


def hosted_run_accepted(run: Run) -> bool:
    """Whether serve has accepted an optimization of the program; cancel it at once if so.

    The test checks that the agent set the run up, not what the search finds, so
    it stops the run before it spends its budget.
    """
    if run.optimization_id is None:
        listed = cmpnd("optimizations", "list", "--limit", "50")
        ours = [
            r
            for r in rows(listed, "optimization_runs", "optimizations", "runs")
            if r.get("program_id") == run.program_id
            and run.after_start(r.get("created_at") or r.get("start_time") or r.get("started_at"))
        ]
        if not ours:
            return False
        row = ours[0]
        run.optimization_id = str(row.get("run_id") or row.get("optimization_id") or row.get("id"))
        subprocess.run(
            [str(CMPND), "optimizations", "cancel", run.optimization_id],
            env=cli_env(),
            capture_output=True,
            check=False,
        )
    return True


def check_hosted_run(run: Run, turn: Turn) -> str | None:
    if not hosted_run_accepted(run):
        return f"no optimization run of {run.program} from this run"
    assert run.optimization_id
    shown = cmpnd("optimizations", "show", run.optimization_id)
    budgets = [v for v in find(shown, "max_metric_calls") if v]
    if budgets and int(budgets[0]) != HOSTED_BUDGET:
        return f"{run.optimization_id} has a budget of {budgets[0]} metric calls, not {HOSTED_BUDGET}"
    # The record may keep the model with or without its provider prefix.
    wanted = REFLECTION_MODEL.split("/", 1)[-1]
    reflections = [str(v) for v in find(shown, "reflection_model_name") if v]
    if not any(wanted in r for r in reflections):
        return f"{run.optimization_id} rewrites with {reflections or 'no model'}, not {REFLECTION_MODEL}"
    return None


@dataclasses.dataclass(frozen=True)
class Stage:
    name: str
    say: str
    check: Check
    #: What the owner says when the check fails: the stage's goal again, in the
    #: owner's words. It never names a command, and it never approves whatever the
    #: agent offered last, which a bare "go ahead" would.
    retry: str
    #: Ends the agent's turn early when it turns true, polled while the agent works.
    stop_when: Callable[[Run], bool] | None = None


def stages(program: str) -> list[Stage]:
    return [
        Stage(
            "describe",
            "Hi! I run support for a small software company. Every ticket lands in one inbox and someone "
            "routes it by hand. I'd like a program that reads a support ticket and says which team should "
            f"handle it: billing, technical, account, or other. Please call it {program}. Use the model "
            f"{PROGRAM_MODEL}; the key is in .env as AWS_BEARER_TOKEN_BEDROCK. This folder is my project for it, "
            "so please work here. Can you build that with Cmpnd?",
            check_program,
            "I don't see a program file for it yet. Please write the program itself and try it on a few "
            "tickets, nothing more.",
        ),
        Stage(
            "confirm",
            "That's what I want. Before we go further, please write 4 short made-up test tickets we can reuse "
            "after every change, one for each team. Show them to me and don't run anything yet.",
            check_reply,
            "Please show me the four test tickets.",
        ),
        Stage(
            "local",
            "Those look good. Please run the program on all four here on my machine, show me the results, "
            "and confirm the runs show up on Cmpnd.",
            check_local_traces,
            "I don't see the runs from my machine recorded on Cmpnd under the program's name. Please run the "
            "four tickets here again so they show up there.",
        ),
        Stage(
            "credential",
            "Next I want it running on Cmpnd so my team can call it. Is our Bedrock access already set up on "
            "Cmpnd? Don't deploy yet, just check and tell me.",
            check_credentials_read,
            "Please check on Cmpnd itself whether the Bedrock access is set up, and tell me what you find.",
        ),
        Stage(
            "deploy",
            "Good. Go ahead and deploy it, with a test call.",
            check_deployment,
            "I don't see a ready deployment of it on Cmpnd yet. Please finish deploying it, with a test call.",
        ),
        Stage(
            "run",
            "Great. Now run all four test tickets through the deployed version on Cmpnd and show me the results.",
            check_deployed_runs,
            "I don't see those runs on the deployed version on Cmpnd. Please run the four tickets through the "
            "deployed version.",
        ),
        Stage(
            "assess",
            "Feedback: #1 is exactly right. #2 is wrong, that one should go to billing. Please record that "
            "feedback on Cmpnd so we can use it later.",
            check_assessment,
            "I don't see my feedback recorded on Cmpnd against those runs. Please record it there.",
        ),
        Stage(
            "optimization-file",
            "I'd like to improve it later. Labeled tickets are in data/train.jsonl and data/val.jsonl; the team "
            "field is the right answer. Please set up what an optimization on Cmpnd needs, but don't start it.",
            check_optimization_file,
            "I don't see the setup for the optimization yet. Please write what it needs from the labeled "
            "tickets, without starting it.",
        ),
        Stage(
            "hosted-optimization",
            f"Please start that optimization on Cmpnd with GEPA, with a budget of {HOSTED_BUDGET} metric calls "
            f"and {REFLECTION_MODEL} as the rewriting model. Tell me the run's id as soon as it has started; "
            "don't wait for it to finish.",
            check_hosted_run,
            f"I don't see an optimization run on Cmpnd yet. Please start it there with GEPA, a budget of "
            f"{HOSTED_BUDGET} metric calls and {REFLECTION_MODEL} as the rewriting model.",
            hosted_run_accepted,
        ),
    ]


# --------------------------------------------------------------------------
# Setup
# --------------------------------------------------------------------------


def make_workspace(root: Path, program: str) -> Path:
    """A uv project whose `cmpnd` is this checkout, with keys, data and the installed skill.

    It sits under pytest's temporary folder, which the skill's "Where the work
    lives" rule tells an agent to avoid, so the owner's first line names it as
    the project, as a user starting an agent in their own repository would.
    """
    workspace = root / "workspace"
    (workspace / "data").mkdir(parents=True)
    (workspace / "pyproject.toml").write_text(
        "[project]\n"
        'name = "support-triage-work"\n'
        'version = "0.1.0"\n'
        'requires-python = ">=3.11"\n'
        'dependencies = ["cmpnd", "dspy"]\n'
        "\n[tool.uv.sources]\n"
        f'cmpnd = {{ path = "{SDK_ROOT.as_posix()}", editable = true }}\n'
    )
    (workspace / ".env").write_text(
        f"AWS_BEARER_TOKEN_BEDROCK={_provider.LM_KEY}\n"
        f"AWS_REGION_NAME={_provider.BEDROCK_REGION}\n"
        f"CMPND_API_KEY={_provider.API_KEY}\n"
        f"CMPND_ENDPOINT={_provider.ENDPOINT}\n"
    )
    for name in ("train.jsonl", "val.jsonl"):
        shutil.copy(EXAMPLE_DATA / name, workspace / "data" / name)
    proc = subprocess.run(
        [str(CMPND), "skill", "install", "--dir", str(workspace / ".claude" / "skills")],
        capture_output=True,
        text=True,
        env=cli_env(),
    )
    assert proc.returncode == 0, proc.stderr
    return workspace


def agent_env(root: Path) -> dict[str, str]:
    home = root / "home"
    home.mkdir()
    env = cli_env()
    env.update(
        {
            # This checkout's CLI is the bare `cmpnd` the skill tells the agent to run.
            "PATH": f"{CMPND.parent}{os.pathsep}{env.get('PATH', '')}",
            "HOME": str(home),
            "CLAUDE_CODE_USE_BEDROCK": "1",
            "AWS_REGION": _provider.BEDROCK_REGION,
            "AWS_BEARER_TOKEN_BEDROCK": _provider.LM_KEY or "",
            "ANTHROPIC_MODEL": AGENT_MODEL,
            "ANTHROPIC_SMALL_FAST_MODEL": AGENT_MODEL,
            "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1",
            "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "DISABLE_TELEMETRY": "1",
        }
    )
    return env


def test_the_skill_leads_an_agent_from_a_description_to_a_hosted_optimization(tmp_path: Path):
    assert shutil.which("claude"), "PLATFORM_SKILL_AGENT=claude-code, but no `claude` CLI is on PATH"
    began = time.monotonic()
    _provider.seal_deployed_credential(PROGRAM_MODEL, REFLECTION_MODEL)

    program = f"real-models-skill-{secrets.token_hex(3)}"
    workspace = make_workspace(tmp_path, program)
    run = Run(
        Agent(workspace, agent_env(tmp_path), AGENT_MODEL, TURN_TIMEOUT, STOP_POLL_SECONDS),
        program,
        datetime.datetime.now(datetime.UTC),
    )
    # One line per stage, printed whatever the outcome, so every CI log shows where the time went.
    timings = [f"setup: {time.monotonic() - began:.0f}s"]

    def report() -> str:
        return "\n".join(["stage times:", *(f"  {t}" for t in timings)])

    try:
        for stage in stages(program):
            stage_began = time.monotonic()
            turns = 1
            stop = functools.partial(stage.stop_when, run) if stage.stop_when else None
            turn = run.agent.say(stage.say, stop)
            if stage.name == "describe":
                assert any("cmpnd" in s for s in turn.skills), (
                    f"the agent did not load the cmpnd skill; it saw {turn.skills}\n{run.agent.transcript()}"
                )
            problem = stage.check(run, turn)
            if problem:
                turns += 1
                turn = run.agent.say(stage.retry, stop)
                problem = stage.check(run, turn)
            timings.append(
                f"{stage.name}: {time.monotonic() - stage_began:.0f}s, {turns} turn{'s' if turns > 1 else ''}"
                + ("" if problem is None else ", failed")
            )
            assert problem is None, f"stage {stage.name}: {problem}\n{report()}\n{run.agent.transcript()}"
        timings.append(f"total: {time.monotonic() - began:.0f}s")
        print(report())
        print(run.agent.transcript())
    except AssertionError as failure:
        # A check whose own command failed raises before the stage reports anything.
        if "stage times:" not in str(failure):
            failure.add_note(f"{report()}\n{run.agent.transcript()}")
        raise
    finally:
        if run.optimization_id:
            subprocess.run([str(CMPND), "optimizations", "cancel", run.optimization_id], env=cli_env(), check=False)
        subprocess.run([str(CMPND), "programs", "trash", program], env=cli_env(), check=False, capture_output=True)
