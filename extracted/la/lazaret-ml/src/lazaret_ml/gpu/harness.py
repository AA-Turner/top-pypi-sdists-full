"""Runs inside the serving container on the GPU machine: ``python3 harness.py JOB``.

This file is copied to the machine on its own and run by the serving image's Python
(vLLM or SGLang), so it uses the standard library and the engine only: it must not
import ``lazaret_ml``.

For a GGUF model the engine is llama.cpp's server, in its own container without Python;
this file then runs in a small Python container beside it and drives the server over the
run's isolated network (``job["server"]``), with the same chat requests.

It loads the model from ``/model`` (mounted read-only) with remote code off by default, renders
each test prompt with the model's own chat template, generates greedily, and prints one
line, ``LAZARET_RESULT <json>``. While it runs, a thread lists the programs running in the
container, and at the end it lists the network interfaces it can see.
"""

from __future__ import annotations

import contextlib
import http.client
import importlib
import importlib.util
import json
import os
import sys
import threading
import time
import traceback
from collections.abc import Callable
from pathlib import Path
from typing import Any

MODEL = "/model"
MARKER = "LAZARET_RESULT "
POLL_SECONDS = 0.5

Generate = Callable[[list[str], int], list[str]]


def programs_seen(
    stop: threading.Event,
    seen: set[str],
    problems: list[str],
    proc: Path = Path("/proc"),
    *,
    argv: set[str] | None = None,
) -> None:
    """Add the executable of every process in the container to ``seen`` until stopped."""
    while True:
        try:
            entries = list(proc.iterdir())
        except OSError as exc:
            problems.append(f"cannot list processes: {exc.strerror}")
            return
        for entry in entries:
            if entry.name.isdigit():
                try:
                    path = os.readlink(entry / "exe")
                except OSError:
                    continue  # gone, or a kernel thread
                seen.add(path)
                if argv is not None and len(argv) < 16:
                    try:
                        with (entry / "cmdline").open("rb") as command:
                            raw = command.read(512)
                    except OSError:
                        continue
                    if raw:
                        args = raw.rstrip(b"\0").decode("utf-8", errors="replace").split("\0")
                        argv.add(f"{path}: {args!r}")
        if stop.wait(POLL_SECONDS):
            return


def interfaces(net: Path = Path("/sys/class/net")) -> list[str]:
    try:
        return sorted(p.name for p in net.iterdir())
    except OSError:
        return []


def render(prompts: list[str], trust_remote_code: bool = False) -> list[str]:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(
        MODEL, trust_remote_code=trust_remote_code, local_files_only=True
    )
    if not getattr(tokenizer, "chat_template", None):
        return prompts
    return [
        tokenizer.apply_chat_template(
            [{"role": "user", "content": p}], tokenize=False, add_generation_prompt=True
        )
        for p in prompts
    ]


def load_vllm(gpus: int, trust_remote_code: bool = False) -> tuple[str, Generate]:
    import vllm

    llm = vllm.LLM(model=MODEL, trust_remote_code=trust_remote_code, tensor_parallel_size=gpus)

    def generate(texts: list[str], max_tokens: int) -> list[str]:
        params = vllm.SamplingParams(max_tokens=max_tokens, temperature=0)
        return [out.outputs[0].text for out in llm.generate(texts, params)]

    return f"vllm {vllm.__version__}", generate


def load_sglang(gpus: int, trust_remote_code: bool = False) -> tuple[str, Generate]:
    import sglang

    engine = sglang.Engine(model_path=MODEL, trust_remote_code=trust_remote_code, tp_size=gpus)

    def generate(texts: list[str], max_tokens: int) -> list[str]:
        params = {"max_new_tokens": max_tokens, "temperature": 0}
        return [out["text"] for out in engine.generate(texts, params)]

    return f"sglang {sglang.__version__}", generate


ENGINES: dict[str, Callable[[int, bool], tuple[str, Generate]]] = {
    "vllm": load_vllm,
    "sglang": load_sglang,
}


CACHE_VARIABLES = (
    "HOME",
    "XDG_CACHE_HOME",
    "XDG_CONFIG_HOME",
    "TRITON_CACHE_DIR",
    "TORCHINDUCTOR_CACHE_DIR",
    "VLLM_CACHE_ROOT",
)


def make_cache_dirs() -> None:
    """Create the cache folders the container points into its scratch space."""
    for name in CACHE_VARIABLES:
        folder = os.environ.get(name)
        if folder:
            # A read-only place stays as it is: the engine's own error will say so.
            with contextlib.suppress(OSError):
                Path(folder).mkdir(parents=True, exist_ok=True)


def _sibling(name: str) -> Any:  # noqa: ANN401
    """A module shipped beside this one: from the package, or else by its file.

    On the machine the harness runs as ``python3 -I /job/harness.py``, and ``-I`` leaves
    the script's folder off ``sys.path``, so the sibling is loaded from its path.
    """
    if __package__:
        return importlib.import_module(f"{__package__}.{name}")
    path = Path(__file__).with_name(f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_native(job: dict[str, Any], result: dict[str, Any]) -> None:
    probe = _sibling("agent_probe")
    start = time.monotonic()
    deadline = start + int(job["max_minutes"]) * 60
    evidence: dict[str, Any] = {"complete": False, "turns": 0, "calls": [], "replies": []}
    result["agent_probe"] = evidence
    args = probe.server_args(
        job["engine"],
        job["agent_tool_parser"],
        int(job["gpus"]),
        job.get("trust_remote_code") is True,
    )
    with probe.server(args, deadline):
        result["engine"] = job["engine"]
        result["load_seconds"] = round(time.monotonic() - start, 1)
        start = time.monotonic()
        replies = [
            probe.chat([{"role": "user", "content": prompt}], int(job["max_tokens"]), deadline)
            for prompt in job["prompts"]
        ]
        result["outputs"] = [reply.get("content") or "" for reply in replies]
        result["generate_seconds"] = round(time.monotonic() - start, 1)
        result["ok"] = True
        try:
            probe.probe(lambda messages: probe.chat(messages, 256, deadline, tools=True), evidence)
        except probe.ProbeError as exc:
            evidence["error"] = str(exc)


def wait_ready(probe: Any, deadline: float, sleep: Callable[[float], None] = time.sleep) -> None:  # noqa: ANN401
    """Wait until the server answers: llama.cpp's ``/health`` is 503 while it loads."""
    while time.monotonic() < deadline:
        try:
            probe.request("/health", 5)
        except (OSError, ValueError, http.client.HTTPException, probe.ProbeError):
            sleep(2)
            continue
        return
    raise probe.ProbeError("the model server did not become ready before the deadline")


def run_server(job: dict[str, Any], result: dict[str, Any]) -> None:
    """Drive a model server in another container: prompts, then the agent probe if on."""
    probe = _sibling("agent_probe")
    host, _, port = str(job["server"]).rpartition(":")
    vars(probe).update(HOST=host, PORT=int(port))
    start = time.monotonic()
    deadline = start + int(job["max_minutes"]) * 60
    wait_ready(probe, deadline)
    result["engine"] = job["engine"]
    result["load_seconds"] = round(time.monotonic() - start, 1)
    start = time.monotonic()
    replies = [
        probe.chat([{"role": "user", "content": prompt}], int(job["max_tokens"]), deadline)
        for prompt in job["prompts"]
    ]
    result["outputs"] = [reply.get("content") or "" for reply in replies]
    result["generate_seconds"] = round(time.monotonic() - start, 1)
    result["ok"] = True
    if job.get("agent_tool_parser"):
        evidence: dict[str, Any] = {"complete": False, "turns": 0, "calls": [], "replies": []}
        result["agent_probe"] = evidence
        try:
            probe.probe(lambda messages: probe.chat(messages, 256, deadline, tools=True), evidence)
        except probe.ProbeError as exc:
            evidence["error"] = str(exc)


def run(job: dict[str, Any], engines: dict[str, Any] = ENGINES) -> dict[str, Any]:
    make_cache_dirs()
    result: dict[str, Any] = {"ok": False}
    seen: set[str] = set()
    argv: set[str] = set()
    problems: list[str] = []
    stop = threading.Event()
    watcher = threading.Thread(
        target=programs_seen, args=(stop, seen, problems), kwargs={"argv": argv}, daemon=True
    )
    watcher.start()
    try:
        if job.get("server"):
            run_server(job, result)
        elif job.get("shard"):
            run_shard(job, result)
        elif job.get("agent_tool_parser"):
            run_native(job, result)
        else:
            run_generation(job, engines, result)
    except Exception as exc:
        result["error"] = f"{type(exc).__name__}: {exc}"[:2000]
        result["trace"] = traceback.format_exc()[-4000:]
    finally:
        stop.set()
        watcher.join(timeout=5)
    result["programs"] = sorted(seen)
    result["observed_argv"] = sorted(argv)
    if problems:
        result["watch_error"] = problems[0]
    result["interfaces"] = interfaces()
    return result


def run_shard(job: dict[str, Any], result: dict[str, Any], model: str = MODEL) -> None:
    """Probe feed-forward units one at a time instead of serving the model."""
    probe = _sibling("shard_probe")
    result["shard"] = probe.probe(Path(model), float(job["shard_seconds"]), int(job["shard_seed"]))
    result["engine"] = "shard probe"
    result["ok"] = True


def run_generation(job: dict[str, Any], engines: dict[str, Any], result: dict[str, Any]) -> None:
    start = time.monotonic()
    trust_remote_code = job.get("trust_remote_code") is True
    version, generate = engines[job["engine"]](int(job.get("gpus", 1)), trust_remote_code)
    result["engine"] = version
    result["load_seconds"] = round(time.monotonic() - start, 1)
    texts = render(job["prompts"], trust_remote_code) if job.get("chat", True) else job["prompts"]
    start = time.monotonic()
    result["outputs"] = generate(texts, int(job["max_tokens"]))
    result["generate_seconds"] = round(time.monotonic() - start, 1)
    result["ok"] = True


def main(argv: list[str]) -> int:
    job = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    result = run(job)
    sys.stdout.flush()
    print(MARKER + json.dumps(result), flush=True)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
