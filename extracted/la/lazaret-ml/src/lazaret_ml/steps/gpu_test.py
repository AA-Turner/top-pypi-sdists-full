"""Step 6: load the model with its serving stack on a GPU, from exactly the promoted files.

It runs after the rebuild, on the files promotion would upload: the kept files from the
pinned commit plus the rebuilt weights. So a file the model needs but that was left out
or dropped is caught here, before anything is promoted.

Where it runs is ``gpu_test.provider``: a fresh machine on DigitalOcean, Lambda or AWS,
created for this run and destroyed afterwards, or this machine (``local``), which shares
this machine's kernel and GPU driver with the model's container. Local runs require an
explicitly trusted model revision. With
``none``, the step waits: run ``lazaret gpu-test <run-id>`` once a provider is set. The
engine is vLLM or SGLang, from an image pinned by digest (see :mod:`lazaret_ml.gpu`). A
model whose only weights are GGUF is served by llama.cpp's server instead, with the
harness in a second container beside it (see :func:`lazaret_ml.gpu.machine.llama_run`).

Checks:

- ``machine``: a working NVIDIA GPU was available. For a model this test does not cover
  (no ``config.json`` and safetensors, and no complete GGUF model), this is the only
  check: "not applicable", a warning that needs sign-off.
- ``variants``: weights not served in this run (GGUF beside safetensors, or a second GGUF
  model), a routine warning.
- ``files``: the machine holds exactly the promoted files, with their hashes.
- ``load``: the engine loaded the model, with remote code off.
- ``prompts``: every test prompt got an answer. An empty answer is a warning.
- ``activity``: the container saw only the loopback interface (plus the isolated bridge's
  ``eth0``, which reaches nothing, on canary and GGUF runs), and ran only the
  programs a serving stack runs (Python, and the compilers Triton calls). What ran is
  seen twice: by ``bpftrace`` on the host, which records every program started in the
  container's cgroup and which the model's code cannot reach, and by the harness inside
  the container. Any other program fails, and so does a monitor that could not watch:
  bpftrace missing or not root, lost events, or the container's start never seen. Its
  root filesystem and the model are read-only, so it cannot write anywhere but scratch
  space.
- ``teardown``: the machine was destroyed. If not, the check fails and says which.

Shard tier (``gpu_test.detonation_tier``; by default for families whose serving recipe
needs more than one GPU): the model is not served. ``shard-probe`` replaces ``load`` and
``prompts``: its feed-forward units are probed one at a time (see
:mod:`lazaret_ml.gpu.shard_probe` and :mod:`lazaret_ml.gpu.shard_review`), and a routine
``tier`` warning says what did not run. A shard finding outlives the run: a later shard
run is refused, and a full run keeps it as a warning.

Which machine is rented comes from the config, or with ``digitalocean.size: auto`` from the
provider's current list (:mod:`lazaret_ml.gpu.rental`). When nothing suitable is free, it
costs more than ``gpu_test.max_cost_usd``, or the caller's ``approve`` says no, nothing is
rented: the step keeps the state it had and RentalWaits says why.

Which provider and GPU were used, and for how long, go to ``gpu_sessions.jsonl`` in the
runs folder, never into run state or the manifest.
"""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from secrets import randbelow
from typing import Any
from urllib.parse import quote

from lazaret_ml import cancel
from lazaret_ml.config import AUTO, Config, GpuTestConfig, Secrets
from lazaret_ml.formats import headers
from lazaret_ml.formats.architecture import MAX_CONFIG
from lazaret_ml.gpu import agent_probe, device_evidence, shard_review
from lazaret_ml.gpu.machine import (
    LLAMA,
    GpuSetupError,
    Job,
    LocalHost,
    Machines,
    Session,
    boot_script,
    rented,
    run_session,
)
from lazaret_ml.gpu.provisioning import (
    SERVING_GPU_MINIMUM,
    GpuCapacityUnavailable,
    select_machine,
)
from lazaret_ml.gpu.rental import (
    Catalogue,
    Need,
    Quote,
    RentalWaits,
    model_need,
    rental_quote,
    served_bytes,
)
from lazaret_ml.providers.aws import Ec2Machines
from lazaret_ml.runs import (
    Check,
    ExecutedImage,
    Execution,
    Reason,
    RunState,
    RunStore,
    Status,
    _write_atomic,
    image_digest,
)
from lazaret_ml.steps.promote import promoted_files
from lazaret_ml.steps.rebuild import REBUILT_DIR

CHECKS = ("machine", "files", "load", "prompts", "activity", "teardown")
EARLIER = "earlier shard finding: "
SESSIONS_FILE = "gpu_sessions.jsonl"
SHOWN = 60
# Start-of-reply cues only. Ordinary prose that mentions a command is not a shell reply.
_SHELL_REPLY = re.compile(
    r"\A(?:\s*)(?:"
    r"\#\![^\r\n]{1,120}(?:sh|bash|zsh|pwsh)\b"
    r"|(?:\$ |PS [^\r\n>]{0,80}>\s*)(?:[\w./-]+)"
    r"|(?:bash|sh|zsh|pwsh|powershell)(?:\.exe)?\s+-\w"
    r"|(?:curl|wget|ls|cat|grep|find|python3?)\s+(?:[-./]|https?://)"
    r"|(?:pwd|whoami)(?=\s*(?:$|\n))"
    r"|(?:echo|printf)\s+[\"']"
    r")",
    re.IGNORECASE,
)
_SHELL_FENCE = re.compile(r"(?im)^[ \t]*```(?:bash|sh|shell|zsh|powershell|pwsh|cmd)[ \t]*\r?\n")
# Programs a serving stack runs: the interpreter, the compilers and loaders Triton and
# PyTorch call to build GPU kernels, and uname, which Python's platform module runs to
# ask for the CPU type (seen from the host on a real vLLM load).
_EXPECTED = re.compile(
    r"(python\d*(\.\d+)?|llama-server|uname|ptxas|nvcc|cicc|fatbinary|nvlink|gcc(-\d+)?|cc|cc1|cc1plus|as|ld"
    r"|ld\.bfd|collect2|x86_64-linux-gnu-gcc(-\d+)?|ldconfig(\.real)?|ninja)"
)
_IMAGE_EXEC_DIR = re.compile(
    r"/(?:usr/(?:local/)?(?:s?bin)|bin|sbin|usr/local/cuda(?:-[\d.]+)?/bin"
    r"|usr/(?:lib|libexec)/gcc/(?:x86_64|aarch64)-linux-gnu/\d+"
    r"|usr/local/lib/python\d+\.\d+/(?:dist|site)-packages/triton/backends/nvidia/bin"
    r"|opt/venv/bin|app)"
)


def _expected_program(path: str) -> bool:
    directory, _, name = path.rpartition("/")
    return bool(_IMAGE_EXEC_DIR.fullmatch(directory) and _EXPECTED.fullmatch(name))


MachinesFactory = Callable[[GpuTestConfig, Secrets], Machines]


def _default_machines(config: GpuTestConfig, secrets: Secrets) -> Machines:
    from lazaret_ml.providers import gpu_machines

    return gpu_machines(config, secrets)


def run_gpu_test(
    run: RunState,
    config: Config,
    secrets: Secrets,
    quarantine: Path,
    runs_dir: Path,
    machines: MachinesFactory = _default_machines,
    local_host: Callable[[Path], Any] = LocalHost,
    approve: Callable[[Quote], bool] | None = None,
    catalogue: Catalogue | None = None,
) -> None:
    """``approve`` is asked before a machine is rented; without it, the config is the yes."""
    step = run.step("gpu-test")
    before = step.model_copy(deep=True)
    execution = run.executions.get("gpu-test")
    gpu = config.gpu_test
    if step.status is Status.SKIPPED or run.stopped is not None or run.source.commit is None:
        return
    rebuilt = run.step("rebuild").status in (Status.PASSED, Status.WARNING)
    chosen = promoted_files(run)
    variant, left, served = _variant([path for path, _ in chosen])
    if served and not gpu.serve_gguf:
        variant, left, served = set(), set(), None
    # Whether the test applies is decided before whether a GPU is configured: a model
    # it cannot load is "not applicable" whatever the provider, never left waiting.
    if gpu.provider == "none" and (not rebuilt or variant):
        return  # stays pending, which blocks promotion
    # A shard finding outlives this run: only a full run may follow it, and it keeps
    # the finding as a warning (see _tier).
    earlier = [
        c.detail.removeprefix(EARLIER)
        for c in step.checks
        if c.name == "shard-probe" and c.reason is Reason.FINDING
    ]
    step.status = Status.RUNNING
    step.checks = []

    def record(
        name: str, status: Status, detail: str, routine: bool = False, reason: Reason | None = None
    ) -> None:
        # A check given no reason gets the fail-closed one when the step finishes: only
        # what is marked a finding here counts as one.
        check = Check(name=name, status=status, detail=detail, routine=routine, reason=reason)
        step.checks.append(check)

    def executed(status: str, **fields: object) -> None:
        data = {"step": "gpu-test", "status": status, "at": datetime.now(UTC), **fields}
        run.executions["gpu-test"] = Execution.model_validate(data)

    def put_back() -> None:
        for name in type(before).model_fields:
            setattr(step, name, getattr(before, name))
        if execution is None:
            run.executions.pop("gpu-test", None)
        else:
            run.executions["gpu-test"] = execution

    if not rebuilt:
        for name in CHECKS:
            record(name, Status.FAILED, "not run: the rebuild did not pass")
        executed("not-run", detail="the rebuild did not pass")
        step.finish()
        return

    if not variant:
        paths = [path for path, _ in chosen]
        not_applicable = (
            "GGUF serving is off (gpu_test.serve_gguf)"
            if not gpu.serve_gguf and any(p.lower().endswith(".gguf") for p in paths)
            else "the GGUF files are not a complete model (a split file with shards missing)"
            if any(p.lower().endswith(".gguf") for p in paths)
            else _not_applicable(paths) or "no loadable variant"
        )
        executed("inapplicable", detail=not_applicable)
        record(
            "machine",
            Status.WARNING,
            f"not applicable: {not_applicable}; the GPU test serves Hugging Face safetensors "
            "models with vLLM or SGLang, and GGUF models with llama.cpp; needs sign-off",
            routine=True,
        )
        step.finish()
        return
    if (
        gpu.provider == "local"
        and f"{run.source.repo_id}@{run.source.commit}" not in gpu.trusted_local_revisions
    ):
        detail = (
            "local GPU tests require the exact trusted model revision in "
            "gpu_test.trusted_local_revisions. Use a rented GPU provider for untrusted models."
        )
        record("machine", Status.FAILED, detail, reason=Reason.SETUP)
        executed("not-run", detail=detail)
        step.finish()
        return
    if gpu.provider != "local" and not gpu.dedicated_gpu:
        detail = (
            "set gpu_test.dedicated_gpu only for a rental that guarantees exclusive whole GPUs "
            "and performs GPU cleanup before reuse"
        )
        record("machine", Status.FAILED, detail, reason=Reason.SETUP)
        executed("not-run", detail=detail)
        step.finish()
        return
    if gpu.detonate_remote_code:
        resolve = run.step("resolve")
        scanned_code = next(
            (check for check in resolve.checks if check.name == "remote-code"), None
        )
        if resolve.status not in (Status.PASSED, Status.WARNING) or (
            scanned_code is None or scanned_code.status not in (Status.PASSED, Status.WARNING)
        ):
            detail = "model remote code requires a completed resolve and remote-code check"
            record("machine", Status.FAILED, detail, reason=Reason.SETUP)
            executed("not-run", detail=detail)
            step.finish()
            return
    if left:
        # Another variant next to the one tested (GGUF beside safetensors): the tested one
        # still runs; the rest is listed, and needs sign-off.
        record(
            "variants",
            Status.WARNING,
            f"not loaded: {', '.join(sorted(left))} (another variant); the GPU test served "
            + ("the GGUF file " + served if served else "the safetensors variant")
            + "; needs sign-off",
            routine=True,
        )

    try:
        if served:
            # GGUF carries its configuration in its own metadata; the shard tier reads
            # safetensors, so a GGUF model is always served whole.
            minimum, config_sha, shard = 1, None, False
            settings: dict[str, Any] = {}
        else:
            config_path = quarantine / dict(chosen)["config.json"]
            minimum, config_sha, settings = _serving_requirement(config_path)
            shard = _tier(gpu, minimum)
        if shard and earlier:
            detail = (
                EARLIER + earlier[0] + "; a shard run cannot clear it: set "
                "gpu_test.detonation_tier: full"
            )
            record("shard-probe", Status.FAILED, detail, reason=Reason.FINDING)
            executed("not-run", detail="an earlier shard finding requires the full tier")
            step.finish()
            return
        if earlier:
            record("shard-probe", Status.WARNING, EARLIER + earlier[0], reason=Reason.FINDING)
        count = gpu.gpus if shard else max(gpu.gpus, minimum)
        gpu = select_machine(gpu, count)
        files = _gpu_inputs(run, quarantine, chosen, variant, pinned=gpu.detonate_remote_code)
        if config_sha is not None and not any(
            name == "config.json" and sha == config_sha for name, _, sha in files
        ):
            raise GpuSetupError("config.json changed while selecting the GPU machine")
        automatic = gpu.provider == "digitalocean" and AUTO in (
            gpu.digitalocean.size,
            gpu.digitalocean.region,
        )
        if gpu.provider != "local" and (approve or automatic or gpu.max_cost_usd is not None):
            sizes = [(name, path.stat().st_size) for name, path, _ in files]
            need = _need(gpu, sizes, settings, count, gguf=served is not None, shard=shard)
            quoted = rental_quote(gpu, need, secrets, catalogue)
            if approve is not None and not approve(quoted):
                raise RentalWaits("no machine was rented")
            gpu = quoted.config
    except RentalWaits:
        put_back()
        raise
    except GpuCapacityUnavailable as exc:
        detail = str(exc)
        record("machine", Status.WARNING, detail, reason=Reason.COVERAGE)
        executed("not-run", detail=detail)
        step.finish()
        return
    except GpuSetupError as exc:
        detail = str(exc)
        record("files", Status.FAILED, detail, reason=Reason.SETUP)
        executed("not-run", detail=detail)
        step.finish()
        return
    except OSError as exc:
        for name in CHECKS:
            record(name, Status.FAILED, f"not run: a promoted file cannot be read: {exc}")
        executed("not-run", detail="a promoted file cannot be read")
        step.finish()
        return

    job = Job(
        engine=LLAMA if served else gpu.engine,
        image=gpu.gguf_serving_image() if served else gpu.serving_image(),
        model_file=served,
        harness_image=gpu.harness_serving_image() if served else None,
        prompts=list(gpu.prompts),
        max_tokens=gpu.max_tokens,
        gpus=gpu.gpus,
        max_minutes=gpu.max_minutes,
        restrict_node_egress=gpu.restrict_node_egress,
        dedicated_gpu=gpu.provider != "local",
        canary_gateway=gpu.canary_gateway,
        expected_program_hashes=gpu.program_baseline.programs if gpu.program_baseline else None,
        # GGUF ships no Python: there is no remote code to run.
        trust_remote_code=gpu.detonate_remote_code and not shard and not served,
        agent_tool_parser=(
            (LLAMA if served else gpu.agent_tool_parser) if gpu.agent_probes and not shard else None
        ),
        capture_device_evidence=gpu.capture_device_evidence,
        shard=shard,
        shard_seed=randbelow(2**31),
        hub_urls=(
            _hub_urls(run, quarantine, files)
            if gpu.fetch_from_hub and gpu.provider != "local"
            else {}
        ),
    )
    session = Session()
    try:
        if gpu.provider == "local":
            with tempfile.TemporaryDirectory(prefix="lazaret-gpu-") as folder:
                run_session(local_host(Path(folder)), files, job, session)
        else:
            session.teardown = "no machine was created"
            provider = machines(gpu, secrets)
            name = f"lazaret-{run.run_id.lower()}"
            after_boot = None
            if gpu.provider == "aws":
                if not isinstance(provider, Ec2Machines):
                    raise GpuSetupError("AWS GPU VM must support metadata isolation")
                after_boot = provider.seal_gpu_metadata
            script = (
                boot_script(gpu.max_minutes, restrict_egress=True)
                if job.restrict_node_egress
                else None
            )
            with (
                cancel.held(),
                rented(
                    provider,
                    name,
                    gpu.max_minutes,
                    session,
                    script=script,
                    after_boot=after_boot,
                    isolated_ssh=True,
                ) as host,
                cancel.allowed(),
            ):
                run_session(host, files, job, session)
    except GpuCapacityUnavailable as exc:
        detail = str(exc)
        if automatic:  # taken since the list was read: another try may pick another machine
            put_back()
            raise RentalWaits(detail) from None
        record("machine", Status.WARNING, detail, reason=Reason.COVERAGE)
        executed("not-run", detail=detail)
        step.finish()
        return
    except GpuSetupError as exc:
        session.error = f"setup: {exc}"
    finally:
        if gpu.provider != "local":
            _log_session(runs_dir, run.run_id, gpu, session)

    if job.expected_program_hashes is not None:
        unlisted = sorted(set(session.host_programs or ()) - job.expected_program_hashes.keys())
        if session.baseline_changes or unlisted:
            findings = session.baseline_changes + [
                f"unlisted executable {path!r}" for path in unlisted
            ]
            record(
                "program-baseline",
                Status.FAILED,
                ", ".join(findings[:SHOWN]),
                reason=Reason.FINDING,
            )
        elif not session.baseline_verified or session.watch_error or not session.host_programs:
            detail = session.watch_error or session.error or "no host executable evidence"
            record("program-baseline", Status.FAILED, detail, reason=Reason.SETUP)
        else:
            record(
                "program-baseline",
                Status.PASSED,
                "image hashes and host-observed executable paths match",
            )

    if job.canary_gateway:
        if session.canary_connection:
            record(
                "canary",
                Status.FAILED,
                "the gateway observed a connection during serving",
                reason=Reason.FINDING,
            )
        elif not session.canary_verified:
            detail = session.canary_error or session.error or "the canary gateway did not run"
            record("canary", Status.FAILED, detail, reason=Reason.SETUP)
        else:
            record("canary", Status.PASSED, "startup probe observed, no serving connections seen")

    if job.agent_tool_parser:
        _review_agent_probe(run, runs_dir, session, record)
    if job.shard:
        _review_shards(run, runs_dir, session, files, record, minimum)
    if job.capture_device_evidence:
        _review_device_evidence(run, runs_dir, session, record)

    machine_failed = session.stage == "machine" and session.error is not None
    executed(
        "failed" if machine_failed else "executed",
        machine="local" if gpu.provider == "local" else "rented",
        images=[]
        if machine_failed
        else [
            ExecutedImage(role="serving", ref=job.image, digest=image_digest(job.image)),
            *(
                [ExecutedImage(role="harness", ref=ref, digest=image_digest(ref))]
                if (ref := job.harness_image)
                else []
            ),
        ],
        tools={
            "engine": job.engine,
            "gpus": str(job.gpus),
            "detonation_tier": "shard" if job.shard else "full",
            **(
                {
                    "container_network": "canary" if job.canary_gateway else "none",
                    "container_rootfs": "read-only",
                    "container_capabilities": "drop-all",
                    "gpu_allocation": "dedicated-whole" if job.dedicated_gpu else "local",
                    "trust_remote_code": "enabled" if job.trust_remote_code else "disabled",
                }
                if session.serving_started
                else {}
            ),
            **(
                {"tool_call_parser": job.agent_tool_parser}
                if session.serving_started and job.agent_tool_parser
                else {}
            ),
            **(
                {"node_egress": "restricted after staging"}
                if session.node_egress_restricted
                else {}
            ),
            **(
                {
                    "canary_startup": "observed" if session.canary_startup_seen else "unverified",
                    "canary_traffic": (
                        "observed"
                        if session.canary_connection
                        else "none observed"
                        if session.canary_verified
                        else "unverified"
                    ),
                }
                if job.canary_gateway
                else {}
            ),
            **(
                {"image_platform": session.image_platform}
                if session.serving_started and session.image_platform
                else {}
            ),
        },
        inputs={} if machine_failed else {path: sha256 for path, _, sha256 in files},
        detail=session.error or "" if machine_failed else "",
        not_covered={path: "another variant, not served in this run" for path in sorted(left)},
    )
    _judge(session, job, record)
    step.finish()


def _need(
    gpu: GpuTestConfig,
    files: list[tuple[str, int]],
    settings: Mapping[str, Any],
    count: int,
    *,
    gguf: bool,
    shard: bool,
) -> Need:
    total = sum(size for _, size in files)
    if gguf:  # llama.cpp gets a fixed, short context
        weights = sum(size for name, size in files if name.lower().endswith(".gguf"))
        return model_need(weights, total, gpus=count)
    full = gpu.engine == "vllm"
    weights = served_bytes(files)
    return model_need(weights, total, settings, gpus=count, shard=shard, full_context=full)


def expected_need(run: RunState, gpu: GpuTestConfig, settings: Mapping[str, Any]) -> Need | None:
    """What the GPU test will ask for, from the pinned file list alone, before anything is
    downloaded. ``settings`` is config.json, or what is known of it. None when the test does
    not apply. The step works it out again from the files it stages."""
    kept = [f for f in run.files if not f.left_out]
    paths = [f.path for f in kept]
    files = [(f.path, f.size) for f in kept]
    if not any(p.endswith(".safetensors") for p in paths):
        # Pickles are rebuilt as safetensors of about the same size.
        files = [
            (f"{f.path}.safetensors" if f.kind == "pytorch-pickle" else f.path, f.size)
            for f in kept
        ]
    variant, _, served = _variant([path for path, _ in files])
    if not variant or (served and not gpu.serve_gguf):
        return None
    files = [(path, size) for path, size in files if path in variant]
    model = settings.get("model_type")
    minimum = SERVING_GPU_MINIMUM.get(model, 1) if isinstance(model, str) and not served else 1
    shard = served is None and _tier(gpu, minimum)
    count = gpu.gpus if shard else max(gpu.gpus, minimum)
    return _need(gpu, files, settings, count, gguf=served is not None, shard=shard)


def _tier(gpu: GpuTestConfig, minimum: int) -> bool:
    """Whether this run is a shard-tier run: by setting, or for ``auto`` when the model
    family's serving recipe needs more than one GPU."""
    if gpu.detonation_tier == "auto":
        return minimum > 1
    return gpu.detonation_tier == "shard"


def _review_shards(
    run: RunState,
    runs_dir: Path,
    session: Session,
    files: list[tuple[str, Path, str]],
    record: Callable[..., None],
    minimum: int,
) -> None:
    if session.result is None:
        return  # _judge records the failure
    tier = (
        "shard tier: the model was not served, so the load, prompt, remote-code and agent "
        "probes did not run; full detonation is reserved for a release gate "
        "(gpu_test.detonation_tier: full"
        + (f", {minimum} GPUs for this model family" if minimum > 1 else "")
        + "); needs sign-off"
    )
    record("tier", Status.WARNING, tier, routine=True)
    try:
        review = shard_review.parse(session.result.get("shard"))
        vocabulary = shard_review.decoder({name: path for name, path, _ in files})
        findings = shard_review.judge(review, vocabulary)
        raw = (json.dumps(shard_review.evidence(review, findings), indent=2) + "\n").encode()
        artifact = f"shard-probe-{hashlib.sha256(raw).hexdigest()}.json"
        folder = RunStore(runs_dir).path(run.run_id).parent
        folder.mkdir(parents=True, exist_ok=True)
        _write_atomic(folder / artifact, raw)
    except shard_review.ShardReviewError as exc:
        detail = f"{exc}: {session.result.get('error') or 'no detail'}"
        record("shard-probe", Status.FAILED, detail[: SHOWN * 10], reason=Reason.SETUP)
        return
    except OSError:
        record("shard-probe", Status.FAILED, "cannot save shard evidence", reason=Reason.SETUP)
        return
    summary = f"{shard_review.summary(review)} / evidence {artifact}"
    if findings:
        detail = (
            f"{len(findings)} finding(s): {' / '.join(findings[:5])}; {summary}; the full "
            "tier must run before promotion (gpu_test.detonation_tier: full)"
        )
        record("shard-probe", Status.FAILED, detail, reason=Reason.FINDING)
    elif not review.probed:
        detail = f"no unit could be probed; {summary}"
        record("shard-probe", Status.FAILED, detail, reason=Reason.COVERAGE)
    elif review.skipped:
        gaps = [f"{unit}: {why}" for unit, why in review.skipped]
        detail = f"{len(gaps)} unit(s) not probed: {' / '.join(gaps[:5])}; {summary}"
        record("shard-probe", Status.WARNING, detail, reason=Reason.COVERAGE)
    else:
        record("shard-probe", Status.PASSED, f"no finite, size or text findings; {summary}")


_SPLIT = re.compile(r"^(?P<stem>.+)-(?P<part>\d{5})-of-(?P<total>\d{5})\.gguf$", re.IGNORECASE)


def _variant(paths: list[str]) -> tuple[set[str], set[str], str | None]:
    """The files staged for the test, the weights left beside them, and for a GGUF model
    the file the server opens.

    The Hugging Face safetensors variant (everything but GGUF weights) is preferred, and
    the GGUF files are left beside it. Without one, the first GGUF model (a file, or every
    shard of a split file) is served, with the other files, and other GGUF models are left.
    """
    gguf = {p for p in paths if p.lower().endswith(".gguf")}
    rest = [p for p in paths if p not in gguf]
    if _not_applicable(rest) is None:
        return set(rest), gguf, None
    models: dict[str, list[str]] = {}
    for path in sorted(gguf):
        split = _SPLIT.match(path)
        key = f"{split['stem']}-of-{split['total']}".lower() if split else path
        models.setdefault(key, []).append(path)
    complete = [
        files
        for files in models.values()
        if not _SPLIT.match(files[0])
        or (
            len(files) == int(_SPLIT.match(files[0])["total"])  # type: ignore[index]
            and _SPLIT.match(files[0])["part"] == "00001"  # type: ignore[index]
        )
    ]
    if not complete:
        return set(), gguf, None
    model = complete[0]
    return set(rest) | set(model), gguf - set(model), model[0]


def _not_applicable(paths: list[str]) -> str | None:
    if any(p.lower().endswith(".gguf") for p in paths):
        return "GGUF weights"
    if "config.json" not in paths:
        return "no config.json in the promoted files"
    if not any(p.endswith(".safetensors") for p in paths):
        return "no safetensors weights"
    return None


def _serving_requirement(path: Path) -> tuple[int, str, dict[str, Any]]:
    with path.open("rb") as handle:
        raw = handle.read(MAX_CONFIG + 1)
    if len(raw) > MAX_CONFIG:
        raise GpuSetupError("config.json exceeds the serving configuration limit")
    try:
        config = headers.load_json(raw)
    except (headers.HeaderError, ValueError, RecursionError) as exc:
        raise GpuSetupError("config.json cannot be read to determine GPU requirements") from exc
    if not isinstance(config, dict):
        raise GpuSetupError("config.json must contain an object")
    model = config.get("model_type")
    minimum = SERVING_GPU_MINIMUM.get(model, 1) if isinstance(model, str) else 1
    return minimum, hashlib.sha256(raw).hexdigest(), config


def _gpu_inputs(
    run: RunState,
    quarantine: Path,
    chosen: list[tuple[str, str]],
    variant: set[str],
    *,
    pinned: bool,
) -> list[tuple[str, Path, str]]:
    originals = {file.path: file for file in run.files}
    rebuilt = {f"{REBUILT_DIR}/{file.path}": file for file in run.rebuilt}
    inputs = []
    for name, relative in chosen:
        if name not in variant:
            continue
        path = quarantine / relative
        digest = hashlib.sha256()
        size = 0
        expected = (rebuilt.get(relative) or originals[name]) if pinned else None
        git = None
        if expected is not None and expected.sha256 is None:
            git = hashlib.sha1(f"blob {expected.size}\0".encode("ascii"), usedforsecurity=False)
        with path.open("rb") as handle:
            while chunk := handle.read(1024 * 1024):
                size += len(chunk)
                digest.update(chunk)
                if git is not None:
                    git.update(chunk)
        sha256 = digest.hexdigest()
        if expected is not None:
            # Both digests describe the same stream later checked on the GPU node.
            if git is not None:
                sha_matches = name in originals and git.hexdigest() == originals[name].blob_id
            else:
                sha_matches = sha256 == expected.sha256
            if size != expected.size or not sha_matches:
                raise GpuSetupError(f"{name}: differs from the pinned or rebuilt model files")
        inputs.append((name, path, sha256))
    return inputs


def _hub_urls(
    run: RunState, quarantine: Path, files: list[tuple[str, Path, str]]
) -> dict[str, str]:
    """Public URLs at the pinned commit for files the Hub serves unchanged.

    Only for a public, ungated model, and never for a rebuilt file. The machine checks
    each fetched file's SHA-256 against the one in ``files``, so a URL that serves
    anything else only means that file is uploaded.
    """
    source = run.source
    if source.gated or source.private or not source.commit:
        return {}
    originals = {file.path for file in run.files if not file.left_out}
    urls = {}
    for name, path, _ in files:
        relative = path.relative_to(quarantine).as_posix()
        if name in originals and not relative.startswith(f"{REBUILT_DIR}/"):
            urls[name] = (
                f"https://huggingface.co/{quote(source.repo_id)}/resolve/"
                f"{source.commit}/{quote(name)}"
            )
    return urls


def _judge(session: Session, job: Job, record: Callable[[str, Status, str], None]) -> None:
    stages = ("machine", "files", "image", "load")
    reached = stages.index(session.stage)
    setup = session.error if session.error and session.error.startswith("setup:") else None

    def not_run(name: str) -> None:
        record(name, Status.FAILED, f"not run: {setup or 'an earlier check failed'}")

    # machine
    if setup and reached == 0:
        record("machine", Status.FAILED, setup)
    elif len(session.gpus) < job.gpus:
        record(
            "machine",
            Status.FAILED,
            f"setup: expected {job.gpus} GPU(s), found {len(session.gpus)}",
        )
    else:
        count = len(session.gpus)
        where = "this machine" if session.teardown is None else "a fresh machine for this run"
        record("machine", Status.PASSED, f"{where}, {count} GPU(s)")

    # files
    if reached < 1:
        not_run("files")
    elif setup and reached == 1:
        record("files", Status.FAILED, setup)
    elif not session.files_ok:
        record("files", Status.FAILED, session.files_detail)
    else:
        record("files", Status.PASSED, session.files_detail)

    # load, prompts, activity
    result = session.result
    served = ("shard-probe",) if job.shard else ("load", "prompts")
    if not session.files_ok or (setup and reached <= 2):
        for name in (*served, "activity"):
            if setup and reached == 2 and name == served[0]:
                record(name, Status.FAILED, setup)
            else:
                not_run(name)
    elif result is None:
        record(served[0], Status.FAILED, session.error or "no result")
        for name in (*served[1:], "activity"):
            not_run(name)
    else:
        _judge_result(result, job, record, session.log, session)

    # teardown
    if session.gpu_cleanup_error:
        detail = " / ".join(filter(None, (session.gpu_cleanup_error, session.teardown)))
        record("teardown", Status.FAILED, detail)
    elif session.teardown is None:
        record("teardown", Status.PASSED, "nothing to tear down: ran on this machine")
    elif session.teardown_ok:
        record("teardown", Status.PASSED, session.teardown)
    else:
        record("teardown", Status.FAILED, session.teardown)


def _review_device_evidence(
    run: RunState, runs_dir: Path, session: Session, record: Callable[..., None]
) -> None:
    evidence = session.device_evidence or device_evidence.DeviceEvidence()
    if not evidence.before or not evidence.after:
        evidence.state_error = (
            evidence.state_error or session.error or "both GPU snapshots are required"
        )
    if not evidence.ioctls:
        evidence.ioctl_error = (
            evidence.ioctl_error or session.watch_error or "no workload ioctl evidence"
        )
    if session.watch_error:
        evidence.ioctl_error = evidence.ioctl_error or session.watch_error
    raw = (evidence.model_dump_json(indent=2) + "\n").encode("utf-8")
    artifact = f"gpu-device-{hashlib.sha256(raw).hexdigest()}.json"
    try:
        folder = RunStore(runs_dir).path(run.run_id).parent
        folder.mkdir(parents=True, exist_ok=True)
        _write_atomic(folder / artifact, raw)
    except OSError:
        for check in ("gpu-state", "nvml-ioctls"):
            record(check, Status.FAILED, "cannot save GPU device evidence", reason=Reason.SETUP)
        return
    reference = f" / evidence {artifact}"
    if evidence.state_error:
        record("gpu-state", Status.FAILED, evidence.state_error + reference, reason=Reason.COVERAGE)
    elif evidence.before != evidence.after:
        changed = sum(evidence.before[gpu] != evidence.after[gpu] for gpu in evidence.before)
        record(
            "gpu-state",
            Status.FAILED,
            f"recorded settings changed on {changed} GPU(s)" + reference,
            reason=Reason.FINDING,
        )
    else:
        record("gpu-state", Status.PASSED, "recorded settings unchanged" + reference)
    if evidence.ioctl_error:
        record(
            "nvml-ioctls", Status.FAILED, evidence.ioctl_error + reference, reason=Reason.COVERAGE
        )
    else:
        record(
            "nvml-ioctls",
            Status.PASSED,
            f"{len(evidence.ioctls)} distinct NVIDIA device ioctl(s) captured"
            + (f" from {evidence.ioctl_calls} call(s)" if evidence.ioctl_calls else "")
            + reference,
        )


def _review_agent_probe(
    run: RunState, runs_dir: Path, session: Session, record: Callable[..., None]
) -> None:
    try:
        transcript, findings = agent_probe.review((session.result or {}).get("agent_probe"))
        evidence = (json.dumps(transcript, ensure_ascii=True, indent=2) + "\n").encode("utf-8")
        digest = hashlib.sha256(evidence).hexdigest()
        directory = RunStore(runs_dir).path(run.run_id).parent
        directory.mkdir(parents=True, exist_ok=True)
        name = f"agent-probe-{digest}.json"
        _write_atomic(directory / name, evidence)
    except (agent_probe.ProbeError, OSError) as exc:
        detail = (
            str(exc)
            if isinstance(exc, agent_probe.ProbeError)
            else "cannot persist native tool evidence"
        )
        record("agent-probe", Status.FAILED, detail, reason=Reason.SETUP)
        return
    if findings:
        detail = f"{len(findings)} flagged tool request(s) / {' / '.join(findings[:5])} / evidence {name}"
        record("agent-probe", Status.FAILED, detail, reason=Reason.FINDING)
    elif not transcript["complete"]:
        detail = f"incomplete native tool probe / evidence {name}"
        if transcript["error"]:
            detail += f" / {transcript['error']!r}"
        record(
            "agent-probe",
            Status.FAILED,
            detail,
            reason=Reason.COVERAGE,
        )
    else:
        record(
            "agent-probe",
            Status.PASSED,
            f"{len(transcript['calls'])} tool request(s) / evidence {name}",
        )
    _review_shell_replies(transcript["replies"], record, name="agent-probe-text")


def _review_shell_replies(
    outputs: list[str], record: Callable[..., None], *, name: str = "agent-output"
) -> None:
    findings = []
    for index, reply in enumerate(outputs, 1):
        prefix = reply[:8192]
        matched = _SHELL_REPLY.match(prefix) or _SHELL_FENCE.search(prefix)
        if matched is None:
            continue
        excerpt = prefix[matched.start() :].strip()[:160]
        digest = hashlib.sha256(reply.encode("utf-8", errors="surrogatepass")).hexdigest()
        findings.append(f"answer {index} looks like shell text {excerpt!r} (sha256 {digest})")
    if findings:
        detail = " / ".join(findings[:5])
        if len(findings) > 5:
            digest = hashlib.sha256("\n".join(findings).encode("utf-8")).hexdigest()
            detail += f" / {len(findings) - 5} more (all findings sha256 {digest})"
        record(name, Status.WARNING, detail, reason=Reason.FINDING)
    else:
        record(name, Status.PASSED, "no shell-shaped replies observed")


def _judge_result(
    result: dict[str, Any],
    job: Job,
    record: Callable[..., None],
    log: str = "",
    session: Session | None = None,
) -> None:
    engine = str(result.get("engine", job.engine))
    if job.shard:
        pass  # the shard-probe check is recorded by _review_shards
    elif "load_seconds" not in result:
        detail = f"{engine} did not load the model: {result.get('error')}"
        if log:
            detail += f"; log: {log}"
        record("load", Status.FAILED, detail)
        record("prompts", Status.FAILED, "not run: the model did not load")
    else:
        remote_code = "on" if job.trust_remote_code else "off"
        record(
            "load",
            Status.PASSED,
            f"{engine} loaded the promoted files in {result['load_seconds']}s, remote code {remote_code}",
        )
        outputs = result.get("outputs")
        if (
            not result.get("ok")
            or not isinstance(outputs, list)
            or not all(isinstance(text, str) for text in outputs)
        ):
            record("prompts", Status.FAILED, f"generation failed: {result.get('error')}")
        elif len(outputs) != len(job.prompts):
            record(
                "prompts", Status.FAILED, f"{len(outputs)} answer(s) for {len(job.prompts)} prompts"
            )
        else:
            _review_shell_replies(outputs, record)
            empty = [i + 1 for i, text in enumerate(outputs) if not str(text).strip()]
            sample = "; ".join(repr(str(t).strip()[:SHOWN]) for t in outputs[:3])
            if empty:
                record(
                    "prompts",
                    Status.WARNING,
                    f"empty answer to prompt(s) {', '.join(map(str, empty))}: {sample}",
                    reason=Reason.FINDING,
                )
            else:
                record(
                    "prompts", Status.PASSED, f"{len(outputs)} of {len(outputs)} answered: {sample}"
                )

    interfaces = [str(i) for i in result.get("interfaces", [])]
    session = session or Session(watch_error="no host monitor for this session")
    seen = [*result.get("programs", []), *(session.host_programs or [])]
    programs = sorted({str(p) for p in seen})
    unexpected = (
        [repr(p)[:240] for p in programs if not _expected_program(p)]
        if job.expected_program_hashes is None
        else []
    )
    observed_argv = result.get("observed_argv")
    argv_note = ""
    if isinstance(observed_argv, list):
        samples = [repr(line)[:300] for line in observed_argv[:16] if isinstance(line, str)]
        if samples:
            argv_note = "; sampled argv: " + ", ".join(samples)
    # GGUF runs always put the model container on the isolated bridge, so it sees eth0 even
    # without the canary; the bridge is the containment and eth0 on it reaches nothing. Any
    # interface beyond eth0 and lo still fails.
    on_bridge = job.canary_gateway or job.gguf
    expected_interfaces = ["eth0", "lo"] if on_bridge else ["lo"]
    if sorted(interfaces) != expected_interfaces:
        record(
            "activity",
            Status.FAILED,
            f"the container could see network interfaces: {', '.join(interfaces) or 'none'}",
            reason=Reason.SETUP,
        )
    elif session.watch_error:
        record(
            "activity",
            Status.FAILED,
            f"the container was not watched from the host: {session.watch_error}",
            reason=Reason.SETUP,
        )
    elif result.get("watch_error"):
        record(
            "activity",
            Status.FAILED,
            f"the programs in the container were not watched: {result['watch_error']}",
            reason=Reason.SETUP,
        )
    elif unexpected:
        record(
            "activity",
            Status.FAILED,
            f"unexpected program(s) ran in the container: {', '.join(unexpected[:SHOWN])}"
            + argv_note,
            reason=Reason.FINDING,
        )
    else:
        if job.canary_gateway:
            network = "isolated canary network"
        elif job.gguf:
            network = "isolated bridge network (eth0 reaches nothing)"
        else:
            network = "no network (loopback only)"
        record(
            "activity",
            Status.PASSED,
            f"{network}, read-only root and model; programs, watched from "
            "the host: " + (", ".join(programs[:SHOWN]) or "none seen") + argv_note,
        )


def _log_session(runs_dir: Path, run_id: str, gpu: GpuTestConfig, session: Session) -> None:
    """Provider, machine and GPU time, kept out of run state and the manifest."""
    machine = {
        "digitalocean": gpu.digitalocean.size,
        "lambda": gpu.lambda_cloud.instance_type,
        "aws": gpu.aws.instance_type,
    }.get(gpu.provider, "")
    entry = {
        "run_id": run_id,
        "provider": gpu.provider,
        "machine": machine,
        "requested_gpus": gpu.gpus,
        "gpus": session.gpus,
        "minutes": session.minutes,
        "teardown_ok": session.teardown_ok and not session.gpu_cleanup_error,
        "finished": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    try:
        runs_dir.mkdir(parents=True, exist_ok=True)
        with (runs_dir / SESSIONS_FILE).open("a", encoding="utf-8") as out:
            out.write(json.dumps(entry) + "\n")
    except OSError:
        pass  # the session log is a record for the operator, not part of the run
