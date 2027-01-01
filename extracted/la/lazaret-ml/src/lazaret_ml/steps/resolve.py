"""Step 1, resolve and pin: Hub metadata only, nothing downloaded.

Checks, in order:

- ``commit``: the requested revision resolves to an exact commit hash, which is pinned.
- ``access``: the model is not disabled, and a gated model has an ``HF_TOKEN``.
- ``author``: the account exists. New accounts or namespaces, a repo newer than its
  account, an author with no other models, or a name that looks like a well-known
  org are warnings.
- ``license``: allowed by policy.
- ``formats``: every file is a supported, allowed format with a safe path. Copies of
  the weights in other runtimes' formats (ONNX, TF Lite, Keras, Flax, CoreML and so on)
  are left out, except ONNX models and their external data when ``onnx`` is an allowed
  format: those are kept, checked and rebuilt like any weights. Left-out files are
  never promoted, and listed in the run. So are TensorBoard training logs, which are
  also never downloaded, and the Trainer's ``training_args.bin``, which is
  downloaded and scanned like any pickle. Any other file Lazaret does not recognize fails the
  check.
- ``refused-files`` (only when ``formats`` refused the model): what is hostile in the
  files behind the refusal, such as a disguised pickle or a build file that runs a
  download (see :mod:`lazaret_ml.steps.refused_files`). A finding fails.
- ``remote-code``: ``.py`` files, or ``auto_map``, ``custom_pipelines`` or a custom
  sentence-transformers module, activation or tokenizer class in any config file
  (``*config.json``, ``config_sentence_transformers.json``, ``modules.json``,
  read from the files themselves), are a warning that needs sign-off. A class reference
  to another repo (``org/repo--module.Class``) fails and stops the run: transformers
  loads that code from the other repo's default branch, so it is never pinned or
  scanned. The
  text of each ``.py`` file is fetched (read as text, never run) and searched for code
  that loads custom kernels: Hub kernel repos (``get_kernel``, the ``kernels`` package,
  ``use_kernel_forward_from_hub``), compiled extensions (``torch.utils.cpp_extension``,
  ``load_inline``, ``torch.ops.load_library``), Triton or CuPy kernels, and native
  libraries through ``ctypes``. These are named in the warning, so whoever signs off
  knows the model brings its own GPU code. A ``get_kernel`` call without
  ``revision="<commit>"`` fails and stops the run: that kernel repo's code is fetched at
  whatever its branch or version points to at load time. Compiled kernel files (``.so``, ``.cu``,
  ``.ptx``, ``.cubin`` and so on) are not a recognized format and fail ``formats``.

- ``config-keys``: text in a ``config.json`` that no known setting explains, such as an
  unknown key holding a sentence, is a warning that needs sign-off. Unknown keys with
  numbers or short setting-like values are not reported.
- ``card-text``: a command in the model card that downloads a script and runs it is a
  warning that needs sign-off (see :mod:`lazaret_ml.steps.promoted_data`).
- ``code-review`` (only when the repo has ``.py`` files): the advisory LLM review of
  that code, with the model card beside it (see :mod:`lazaret_ml.review`). Malicious fails, suspicious is a warning,
  benign changes nothing: the remote code still needs sign-off. A review that cannot
  run (no ``review_model`` or ``REVIEW_MODEL_API_KEY``, the API failing) fails. The
  source of a private or gated model is sent to the review model's provider only with
  ``review_private_source``; otherwise nothing is sent, and the check is a warning that
  a person has to read the code.
- ``base-model`` (when the model card names a base): each base is pinned to a commit and
  judged by ``policy.trusted_base_orgs`` and ``policy.trusted_bases``. The card is the
  uploader's own claim, so only a trusted base is used as a reference by the template,
  tokenizer and weight diff checks; an untrusted one is listed, never compared with, and
  so never makes a check pass that would otherwise warn. A Hub error other than a missing
  or unreadable base fails.
- ``adapter-base`` (PEFT adapters only): each ``adapter_config.json`` names the base
  model the adapter is loaded on, by repo name. That base is pinned to a commit and
  recorded in the run and the manifest, so the adapter is used on the base that was
  checked, not whatever the name points to later. A base that is not on the Hub, or
  cannot be read, fails. A local path is replaced by the model card's single base, with
  a warning; a base that differs from the model card's is a warning.

A check that finds a problem with the model stops the run. A check that cannot run
because of setup (Hub unreachable, missing token) is failed, and the run continues.
"""

from __future__ import annotations

import fnmatch
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from pathlib import PurePosixPath

from lazaret_ml.config import Config, PolicyConfig, Secrets
from lazaret_ml.hub.client import LICENSE_JOIN, HubClient, HubError, ModelInfo, RepoFile
from lazaret_ml.review import Reviewer, ReviewError, make_reviewer
from lazaret_ml.runs import (
    AdapterBase,
    BaseRef,
    Check,
    Execution,
    PinnedFile,
    Reason,
    RunState,
    Status,
    reason_for,
)
from lazaret_ml.steps.promoted_data import ACTIVATIONS, card_findings, config_findings
from lazaret_ml.steps.refused_files import refused_findings

_COMMIT = re.compile(r"[0-9a-f]{40}")

WEIGHT_FORMATS = {
    ".safetensors": "safetensors",
    ".gguf": "gguf",
    ".bin": "pytorch-pickle",
    ".pt": "pytorch-pickle",
    ".pth": "pytorch-pickle",
}
# Config and tokenizer files. Parsed as data, never executed.
DATA_SUFFIXES = frozenset({".json", ".txt", ".jinja", ".tiktoken"})
DATA_NAMES = frozenset(
    {"tokenizer.model", "tiktoken.model", "spiece.model", "sentencepiece.bpe.model"}
)
# Other runtimes' copies of the weights. Left out of the run rather than failing it;
# a serving stack that reads safetensors or GGUF never opens them.
ALTERNATIVE_SUFFIXES = {
    ".onnx": "onnx",
    ".onnx_data": "onnx",
    ".tflite": "tflite",
    ".h5": "keras",
    ".keras": "keras",
    ".msgpack": "flax",
    ".ot": "rust",
    ".mlmodel": "coreml",
    ".pb": "tensorflow",
    ".engine": "tensorrt",
    ".plan": "tensorrt",
}
# Kept when "onnx" is an allowed format: models, and the external data they point at.
ONNX_KIND = "onnx"
ONNX_DATA_KIND = "onnx-data"
ONNX_DATA_SUFFIXES = (".onnx_data", ".onnx.data")
# Folders that hold a whole model in another format, including files such as
# weight.bin that would otherwise look like PyTorch weights.
ALTERNATIVE_DIRS = {"onnx": "onnx", "coreml": "coreml", "openvino": "openvino"}
ALTERNATIVE_DIR_SUFFIXES = {".mlpackage": "coreml", ".mlmodelc": "coreml"}
# Training logs (TensorBoard event files). No loader reads them as a model, so they are
# left out and listed, and never downloaded or promoted.
TRAINING_LOG_KIND = "training-log"
_TRAINING_LOG = re.compile(r"events\.out\.tfevents\..+")
# The transformers Trainer's pickled arguments. No loader reads it as a model, so it is
# left out and never promoted, but it is still a pickle: downloaded and scanned by every
# pickle scanner, and a threat in it fails the run.
TRAINING_ARGS_KIND = "training-args"
TRAINING_ARGS_NAME = "training_args.bin"
# Files no loader reads.
DOC_SUFFIXES = frozenset({".md", ".png", ".jpg", ".jpeg", ".gif", ".webp"})
DOC_NAMES = frozenset({".gitattributes", "license", "notice"})

# Orgs whose names are worth impersonating. A close match that is not exact is a warning.
KNOWN_AUTHORS = (
    "meta-llama",
    "facebook",
    "google",
    "mistralai",
    "microsoft",
    "Qwen",
    "THUDM",
    "zai-org",
    "moonshotai",
    "MiniMaxAI",
    "deepseek-ai",
    "openai",
    "openai-community",
    "nvidia",
    "apple",
    "ibm-granite",
    "allenai",
    "tiiuae",
    "HuggingFaceTB",
    "stabilityai",
    "EleutherAI",
    "bigscience",
    "CohereLabs",
    "google-bert",
    "sentence-transformers",
    "unsloth",
    "bartowski",
    "TheBloke",
    "lmstudio-community",
    "ggml-org",
)


@dataclass
class _Outcome:
    status: Status
    detail: str
    stop: bool = False
    reason: Reason | None = None


def run_resolve(
    run: RunState,
    config: Config,
    secrets: Secrets,
    hub: HubClient,
    now: datetime | None = None,
    reviewer: Reviewer | None = None,
) -> None:
    """Run every resolve check, record the results, and pin the commit."""
    now = now or datetime.now(UTC)
    info = resolve_metadata(run, config, secrets, hub, now)
    if info is None:
        return
    record = _recorder(run)
    refused = next((c for c in run.step("resolve").checks if c.name == "formats"), None)
    if refused and refused.status is Status.FAILED and refused.reason is Reason.POLICY:
        record("refused-files", _check_refused_files(info, run, hub))
    remote, code = _check_remote_code(run.source.repo_id, info, hub)
    record("remote-code", remote)
    record("config-keys", _check_config_keys(info, hub))
    outcome, card = _check_card(info, hub)
    record("card-text", outcome)
    if code:
        outcome, run.executions["code-review"] = _check_code_review(
            info, code, config, secrets, reviewer, now, card
        )
        record("code-review", outcome)
    else:
        run.executions["code-review"] = Execution(
            step="code-review", status="inapplicable", at=now, detail="no Python code"
        )
    if info.base_models:
        outcome, run.source.bases = _check_base_models(info, hub, config.policy)
        record("base-model", outcome)
    adapters = sorted(f.path for f in info.files if PurePosixPath(f.path).name == ADAPTER_CONFIG)
    if adapters:
        outcome, run.source.adapter_bases = _check_adapter_base(info, adapters, hub)
        for base in run.source.adapter_bases:
            base.trusted = config.policy.trusts_base(base.repo_id) is not None
        record("adapter-base", outcome)
    run.step("resolve").finish()


def _recorder(run: RunState) -> Callable[[str, _Outcome], None]:
    step = run.step("resolve")

    def record(name: str, outcome: _Outcome) -> None:
        reason = outcome.reason or reason_for(name, outcome.status, outcome.detail)
        step.checks.append(
            Check(name=name, status=outcome.status, detail=outcome.detail, reason=reason)
        )
        if outcome.stop and run.stopped is None:
            run.stopped = f"resolve/{name}: {outcome.detail}"

    return record


def resolve_metadata(
    run: RunState, config: Config, secrets: Secrets, hub: HubClient, now: datetime
) -> ModelInfo | None:
    """Populate the metadata portion of resolve. Only run_resolve can finish a good step."""
    step = run.step("resolve")
    step.checks = []
    record = _recorder(run)
    try:
        info = hub.model_info(run.source.repo_id, run.source.requested_revision)
    except HubError as exc:
        # The Hub could not be asked (unreachable, no access): nothing was learned
        # about the model.
        record("commit", _Outcome(Status.FAILED, str(exc), stop=True, reason=Reason.SETUP))
        for name in (
            "access",
            "author",
            "license",
            "formats",
            "remote-code",
            "config-keys",
            "card-text",
        ):
            record(
                name,
                _Outcome(Status.FAILED, "not run: model info unavailable", reason=Reason.NOT_RUN),
            )
        step.finish()
        return None

    named = config.weight_diff.bases.get(run.source.repo_id)
    if named:
        info = replace(info, base_models=(named,))
    commit = _check_commit(run.source.repo_id, run.source.requested_revision, info)
    record("commit", commit)
    if commit.status is not Status.FAILED:
        run.source.commit = info.commit
    run.source.gated = info.gated
    run.source.private = info.private
    run.source.base_models = list(info.base_models)
    run.files = _pin_files(info.files, config.policy.allowed_formats, config.policy.onnx_models)

    record("access", _check_access(info, secrets))
    record("author", _check_author(run.source.repo_id, info, hub, config.policy.recent_days, now))
    record("license", _check_license(info, config.policy.allowed_licenses))
    formats, run.excluded_files = _check_formats(
        info.files, config.policy.allowed_formats, config.policy.onnx_models
    )
    record("formats", formats)
    return info


MAX_BASES = 20
UNTRUSTED = "not in policy.trusted_base_orgs or policy.trusted_bases"


def _check_base_models(
    info: ModelInfo, hub: HubClient, policy: PolicyConfig
) -> tuple[_Outcome, list[BaseRef]]:
    """Pin each base model the card names, and judge it by policy.

    The card is written by whoever uploaded the model, so a base is only trusted when the
    policy says so, judged on the repo the Hub returns (a redirect cannot dodge it). Only
    trusted bases are compared with later; the others are listed and never lower a check.
    """
    refs: list[BaseRef] = []
    for named in info.base_models[:MAX_BASES]:
        ref = BaseRef(named=named)
        refs.append(ref)
        if named.lower() == info.repo_id.lower():
            ref.reason = "the model itself"
            continue
        if not _HUB_REPO.fullmatch(named) or ".." in named:
            ref.reason = "not a Hub repo id"
            continue
        try:
            base = hub.model_info(named, "main")
        except HubError as exc:
            if exc.kind == "not_found":
                ref.reason = "not on the Hub"
                continue
            if exc.kind == "unauthorized":
                ref.reason = "gated or private, not readable"
                continue
            return _Outcome(
                Status.FAILED, f"cannot read the base {named}: {exc}", reason=Reason.SETUP
            ), []
        ref.repo_id, ref.commit = base.repo_id, base.commit
        if base.repo_id.lower() == info.repo_id.lower():
            ref.reason = "redirects to the model itself"
            continue
        why = policy.trusts_base(base.repo_id)
        ref.trusted, ref.reason = why is not None, why or UNTRUSTED
    lines = []
    for ref in refs:
        where = ref.named
        if ref.repo_id:
            moved = f" (now {ref.repo_id})" if ref.repo_id.lower() != ref.named.lower() else ""
            where = f"{ref.named}{moved} pinned at {ref.commit[:12]}"
        state = "trusted" if ref.trusted else "not trusted, not compared with"
        lines.append(f"{where}: {state} ({ref.reason})")
    if len(info.base_models) > MAX_BASES:
        lines.append(f"{len(info.base_models) - MAX_BASES} more not read")
    return _Outcome(Status.PASSED, "; ".join(lines)), refs


ADAPTER_CONFIG = "adapter_config.json"
MAX_ADAPTERS = 20
_HUB_REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}/[A-Za-z0-9][A-Za-z0-9._-]{0,95}")


def _check_adapter_base(
    info: ModelInfo, configs: list[str], hub: HubClient
) -> tuple[_Outcome, list[AdapterBase]]:
    """Pin the base model each PEFT adapter config names."""
    if len(configs) > MAX_ADAPTERS:
        return _Outcome(
            Status.FAILED,
            f"{len(configs)} adapter configs; at most {MAX_ADAPTERS}",
            reason=Reason.POLICY,
        ), []
    sizes = {f.path: f.size for f in info.files}
    pinned: list[AdapterBase] = []
    notes: list[str] = []
    for path in configs:
        if sizes.get(path, 0) > MAX_CONFIG_BYTES:
            return _Outcome(
                Status.FAILED,
                f"{path} is larger than {MAX_CONFIG_BYTES} bytes",
                reason=Reason.POLICY,
            ), []
        try:
            data = json.loads(hub.fetch_small(info.repo_id, info.commit, path, MAX_CONFIG_BYTES))
        except HubError as exc:
            return _Outcome(Status.FAILED, f"cannot read {path}: {exc}", reason=Reason.ERROR), []
        except ValueError:
            return _Outcome(Status.FAILED, f"{path} is not valid JSON", reason=Reason.FINDING), []
        if not isinstance(data, dict):
            return _Outcome(
                Status.FAILED, f"{path} is not a JSON object", reason=Reason.FINDING
            ), []
        named = data.get("base_model_name_or_path")
        revision = data.get("revision")
        revision = revision if isinstance(revision, str) and revision.strip() else "main"
        if not isinstance(named, str) or not named.strip():
            return _Outcome(
                Status.FAILED, f"{path} names no base model", stop=True, reason=Reason.POLICY
            ), []
        repo = named.strip()
        if not _HUB_REPO.fullmatch(repo) or ".." in repo:
            if len(info.base_models) != 1:
                return (
                    _Outcome(
                        Status.FAILED,
                        f"{path} names {repo[:120]!r}, not a Hub repo, and the model card does "
                        "not name a single base to use instead",
                        stop=True,
                        reason=Reason.POLICY,
                    ),
                    [],
                )
            notes.append(f"{path} names {repo[:120]!r}, not a Hub repo; using the card's base")
            repo, revision = info.base_models[0], "main"
        elif info.base_models and repo.lower() not in {b.lower() for b in info.base_models}:
            notes.append(f"{path} names {repo}, the model card {', '.join(info.base_models)}")
        if repo.lower() == info.repo_id.lower():
            return _Outcome(
                Status.FAILED,
                f"{path} names the model itself as its base",
                True,
                reason=Reason.FINDING,
            ), []
        try:
            base = hub.model_info(repo, revision)
        except HubError as exc:
            if exc.kind == "not_found":
                detail = f"the base {repo}@{revision} that {path} names is not on the Hub"
                return _Outcome(Status.FAILED, detail, stop=True, reason=Reason.FINDING), []
            if exc.kind == "unauthorized":
                detail = (
                    f"the base {repo} is gated or private: set HF_TOKEN for an account with access"
                )
                return _Outcome(Status.FAILED, detail, reason=Reason.SETUP), []
            return _Outcome(
                Status.FAILED, f"cannot read the base {repo}: {exc}", reason=Reason.SETUP
            ), []
        if _COMMIT.fullmatch(revision) and base.commit != revision:
            detail = f"{path} asks for {repo}@{revision} but the Hub returned {base.commit}"
            return _Outcome(Status.FAILED, detail, stop=True, reason=Reason.FINDING), []
        if base.repo_id.lower() != repo.lower():
            notes.append(f"{repo} now redirects to {base.repo_id}")
        pinned.append(
            AdapterBase(config=path, repo_id=base.repo_id, revision=revision, commit=base.commit)
        )
    shown = "; ".join(f"{b.repo_id} pinned at {b.commit[:12]}" for b in pinned)
    if notes:
        return _Outcome(
            Status.WARNING, f"{shown}; " + "; ".join(notes), reason=Reason.FINDING
        ), pinned
    return _Outcome(Status.PASSED, f"{shown} ({len(pinned)} adapter config(s))"), pinned


def _check_commit(repo_id: str, revision: str, info: ModelInfo) -> _Outcome:
    if _COMMIT.fullmatch(revision) and info.commit != revision:
        return _Outcome(
            Status.FAILED,
            f"asked for commit {revision} but the Hub returned {info.commit}",
            True,
            reason=Reason.FINDING,
        )
    detail = f"{revision} is {info.commit}"
    if info.repo_id.lower() != repo_id.lower():
        return _Outcome(
            Status.WARNING,
            f"{detail}; {repo_id} now redirects to {info.repo_id}",
            reason=Reason.FINDING,
        )
    return _Outcome(Status.PASSED, detail)


def _check_access(info: ModelInfo, secrets: Secrets) -> _Outcome:
    if info.disabled:
        return _Outcome(
            Status.FAILED, "the model is disabled on the Hub", stop=True, reason=Reason.POLICY
        )
    if info.gated and not secrets.is_set("HF_TOKEN"):
        return _Outcome(
            Status.FAILED,
            "gated model: set HF_TOKEN for an account with access",
            reason=Reason.SETUP,
        )
    if info.gated:
        return _Outcome(Status.PASSED, "gated model, HF_TOKEN set")
    return _Outcome(Status.PASSED, "private" if info.private else "public")


def _check_author(
    repo_id: str, info: ModelInfo, hub: HubClient, recent_days: int, now: datetime
) -> _Outcome:
    owner = repo_id.split("/", 1)[0]
    try:
        account = hub.account(owner)
    except HubError as exc:
        return _Outcome(Status.FAILED, f"cannot check the author: {exc}", reason=Reason.SETUP)
    if account is None:
        return _Outcome(
            Status.FAILED, f"account {owner} does not exist", stop=True, reason=Reason.FINDING
        )

    notes: list[str] = []
    if info.author and info.author.lower() != owner.lower():
        notes.append(f"the Hub lists the author as {info.author}, not {owner}")

    born = account.created_at
    if born is None:
        try:
            born = hub.oldest_model_created(owner)
        except HubError as exc:
            return _Outcome(Status.FAILED, f"cannot date the namespace: {exc}", reason=Reason.SETUP)
        what = "oldest model in the namespace"
    else:
        what = "account"
    if born is None:
        notes.append("cannot tell how old the namespace is")
    elif _days(born, now) < recent_days:
        notes.append(f"{what} is {_days(born, now)} days old")

    if account.created_at and info.created_at and info.created_at < account.created_at:
        notes.append("the repo is older than the account, so the name may have been re-registered")
    if info.created_at and _days(info.created_at, now) < recent_days:
        notes.append(f"repo is {_days(info.created_at, now)} days old")
    if account.num_models is not None and account.num_models <= 1:
        notes.append("the author has no other models")
    lookalike = _lookalike(owner)
    if lookalike:
        notes.append(f"{owner} looks like {lookalike}")

    if notes:
        return _Outcome(Status.WARNING, "; ".join(notes), reason=Reason.FINDING)
    return _Outcome(Status.PASSED, f"{account.kind} {owner}")


def _check_license(info: ModelInfo, allowed: Iterable[str]) -> _Outcome:
    allowed_lower = {item.lower() for item in allowed}
    license_ = info.license
    if license_ and license_.lower() == "other" and info.license_name:
        license_ = info.license_name
    if not license_:
        return _Outcome(Status.FAILED, "no license declared", stop=True, reason=Reason.POLICY)
    # Several licenses all apply, so each must be allowed.
    refused = [part for part in license_.split(LICENSE_JOIN) if part.lower() not in allowed_lower]
    if refused:
        names = ", ".join(refused)
        return _Outcome(
            Status.FAILED,
            f"license {names} is not allowed by policy",
            stop=True,
            reason=Reason.POLICY,
        )
    return _Outcome(Status.PASSED, license_)


def _check_formats(
    files: Iterable[RepoFile],
    allowed: Iterable[str],
    onnx_models: Iterable[str] = ("model.onnx",),
) -> tuple[_Outcome, list[str]]:
    """Return the outcome and the files left out because they are in other formats."""
    allowed_set = set(allowed)
    onnx_patterns = tuple(onnx_models)
    unsafe: list[str] = []
    unsupported: list[str] = []
    not_allowed: list[str] = []
    excluded: dict[str, str] = {}
    logs: list[str] = []
    args: list[str] = []
    pickles: list[str] = []
    weights: dict[str, int] = {}

    for file in files:
        path = file.path
        if not _safe_path(path):
            unsafe.append(repr(path))
            continue
        if training_log(path):
            logs.append(path)
            continue
        if PurePosixPath(path).name == TRAINING_ARGS_NAME:
            args.append(path)
            continue
        kept_onnx = kept_onnx_kind(path, onnx_patterns) if "onnx" in allowed_set else None
        if kept_onnx == ONNX_KIND:
            weights[ONNX_KIND] = weights.get(ONNX_KIND, 0) + 1
            continue
        if kept_onnx == ONNX_DATA_KIND:
            continue
        other = alternative_format(path)
        if other is not None:
            excluded[path] = other
            continue
        kind = classify(path)
        if kind is None:
            unsupported.append(path)
        elif kind == "pytorch-pickle":
            pickles.append(path)
        elif kind in WEIGHT_FORMATS.values():
            if kind not in allowed_set:
                not_allowed.append(f"{path} ({kind})")
            weights[kind] = weights.get(kind, 0) + 1

    # A PyTorch pickle is kept only when it is the model. When safetensors already
    # carries the weights, the pickle is a redundant copy: leave it out (never promoted)
    # so an incomplete scan of its tensor storage does not fail an otherwise clean model.
    # A real finding in it still fails the run, as for any left-out pickle. Kept in step
    # with the same rule in _pin_files.
    redundant: list[str] = []
    if pickles:
        if weights.get("safetensors"):
            redundant = pickles
        else:
            for path in pickles:
                if "pytorch-pickle" not in allowed_set:
                    not_allowed.append(f"{path} (pytorch-pickle)")
                weights["pytorch-pickle"] = weights.get("pytorch-pickle", 0) + 1

    notes = []
    if excluded:
        formats = ", ".join(sorted(set(excluded.values())))
        notes.append(f"left out {len(excluded)} file(s) in other formats ({formats})")
    if logs:
        notes.append(f"left out {len(logs)} training log(s)")
    if args:
        notes.append(f"left out {len(args)} training arguments file(s)")
    if redundant:
        notes.append(
            f"left out {len(redundant)} redundant PyTorch pickle copy(ies) "
            "of the safetensors weights"
        )
    left_out = "; ".join(notes)
    left_out_files = sorted([*excluded, *logs, *args, *redundant])

    problems = []
    if unsafe:
        problems.append(f"unsafe file paths: {', '.join(sorted(unsafe))}")
    if unsupported:
        problems.append(f"not supported yet: {', '.join(sorted(unsupported))}")
    if not_allowed:
        problems.append(f"format not allowed by policy: {', '.join(sorted(not_allowed))}")
    if not weights and not problems:
        problems.append("no supported model weights found")
        if left_out:
            problems.append(left_out)
    if problems:
        return _Outcome(
            Status.FAILED,
            "; ".join(problems),
            stop=True,
            reason=Reason.FINDING if unsafe else Reason.POLICY,
        ), left_out_files

    detail = ", ".join(f"{count} {kind}" for kind, count in sorted(weights.items()))
    if left_out:
        detail = f"{detail}; {left_out}"
    return _Outcome(Status.PASSED, detail), left_out_files


def _check_refused_files(info: ModelInfo, run: RunState, hub: HubClient) -> _Outcome:
    """What is hostile in the files that got the model refused. It adds a finding to the
    refusal and never lifts it."""
    unsupported = [f.path for f in run.files if f.kind == "unsupported"]
    try:
        found, read, unread = refused_findings(info, unsupported, run.excluded_files, hub)
    except HubError as exc:
        return _Outcome(Status.FAILED, f"cannot read a refused file: {exc}", reason=Reason.ERROR)
    if found:
        return _Outcome(Status.FAILED, "; ".join(found)[:1500], reason=Reason.FINDING)
    detail = f"nothing hostile found in {read} refused file(s) read; the model is still refused"
    if unread:
        shown = ", ".join(unread[:5]) + (", ..." if len(unread) > 5 else "")
        detail += f"; {len(unread)} not read in full: {shown}"
    return _Outcome(Status.PASSED, detail, reason=None if read else Reason.INAPPLICABLE)


# Code that loads GPU kernels or native code from somewhere other than the file itself.
KERNEL_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("get_kernel", re.compile(r"\bget_(?:local_)?kernel\s*\(")),
    ("kernels package", re.compile(r"^\s*(?:from\s+kernels\b|import\s+kernels\b)", re.M)),
    ("use_kernel_forward_from_hub", re.compile(r"\buse_kernel_forward_from_hub\b")),
    ("kernelize", re.compile(r"\bkernelize\s*\(")),
    ("cpp_extension", re.compile(r"\bcpp_extension\b")),
    ("load_inline", re.compile(r"\bload_inline\s*\(")),
    ("load_library", re.compile(r"\b(?:ops|classes)\.load_library\s*\(")),
    ("triton", re.compile(r"@triton\.(?:jit|autotune)|^\s*(?:import|from)\s+triton\b", re.M)),
    ("cupy kernel", re.compile(r"\bRaw(?:Kernel|Module)\s*\(")),
    ("ctypes", re.compile(r"\bctypes\b|\b(?:cdll|CDLL|windll|WinDLL)\b")),
)
KERNEL_REPO = re.compile(r"\bkernels-community/[\w.-]+")
# get_kernel("org/repo") takes any Hub repo, not only kernels-community.
KERNEL_CALL = re.compile(r"""\bget_kernel\s*\(\s*(?:repo_id\s*=\s*)?["']([\w.-]+/[\w.-]+)["']""")
MAX_CODE_FILES = 50
MAX_REVIEW_CHARS = 600_000
MAX_CODE_BYTES = 2 * 1024 * 1024
MAX_CARD_BYTES = 1024 * 1024

# Config files transformers, sentence-transformers and PEFT read class names from. Their
# real contents are fetched: the Hub API's config summary leaves most keys out (it shows
# tokenizer_config without auto_map, for one).
MAX_CONFIG_FILES = 200
MAX_CONFIG_BYTES = 1024 * 1024
# "org/repo--module.Class": transformers loads that code from the other repo at its
# default branch, never at a pinned commit.
CROSS_REPO = re.compile(r"([\w.-]+/[\w.-]+)--[\w.]+")
REMOTE_CODE_KEYS = ("auto_map", "custom_pipelines")


GET_KERNEL = re.compile(r"\bget_kernel\s*\(")
PINNED_REVISION = re.compile(r"""\brevision\s*=\s*["'][0-9a-f]{40}["']""")
MAX_CALL_CHARS = 2000


def unpinned_kernel_calls(text: str) -> list[str]:
    """``get_kernel`` calls not pinned to a commit with ``revision="<40 hex>"``.

    Without a pinned revision the kernel repo's code is fetched at whatever its branch
    or version tag points to when the model loads, so it can change after sign-off.
    """
    found = []
    for match in GET_KERNEL.finditer(text):
        depth, end = 1, None
        for index in range(match.end(), min(len(text), match.end() + MAX_CALL_CHARS)):
            depth += {"(": 1, ")": -1}.get(text[index], 0)
            if depth == 0:
                end = index
                break
        args = text[match.end() : end] if end is not None else ""
        if end is None or not PINNED_REVISION.search(args):
            shown = " ".join(args.split())[:80] if end is not None else "..."
            found.append(f"get_kernel({shown})")
    return list(dict.fromkeys(found))


def kernel_loading(text: str) -> list[str]:
    """What in this Python source loads custom kernels or native code."""
    found = [name for name, pattern in KERNEL_PATTERNS if pattern.search(text)]
    found += sorted(set(KERNEL_REPO.findall(text)) | set(KERNEL_CALL.findall(text)))
    return found


def is_code_config(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    return name.endswith("config.json") or name in {
        "modules.json",
        "config_sentence_transformers.json",
    }


# Settings sentence-transformers imports as a dotted path, some versions with no
# trust_remote_code: activations of rerankers and Dense layers, the tokenizer class of word
# embeddings, and the modules a Router or Asym maps in "types". A name with no dot is not
# imported (transformers uses such names for its own activations and tokenizers).
ACTIVATION_KEYS = frozenset(
    {"activation_fn", "activation_function", "sbert_ce_default_activation_function"}
)


def _named_code(key: str, value: object) -> list[str]:
    """Dotted paths under ``key`` that a loader would import and nothing vouches for."""
    if key in ACTIVATION_KEYS:
        return (
            [value] if isinstance(value, str) and "." in value and value not in ACTIVATIONS else []
        )
    named = [value] if key == "tokenizer_class" else []
    if key == "types" and isinstance(value, dict):
        named = list(value.values())
    return [
        n
        for n in named
        if isinstance(n, str) and "." in n and not n.startswith("sentence_transformers.")
    ]


@dataclass
class CodeReferences:
    """What a config file says about code: remote code, other repos' code, kernel repos."""

    remote: list[str]
    other_repos: list[str]
    kernels: list[str]
    # Modules auto_map names ("modeling_x" for "modeling_x.ModelX"): what transformers
    # imports itself with trust_remote_code.
    modules: list[str] = field(default_factory=list)


def _auto_map_modules(value: object) -> list[str]:
    names = value if isinstance(value, list) else [value]
    return [n.split("--")[-1].rsplit(".", 1)[0] for n in names if isinstance(n, str) and "." in n]


def code_references(path: str, data: object) -> CodeReferences:
    refs = CodeReferences([], [], [])
    stack: list[object] = [data]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                if key in REMOTE_CODE_KEYS and f"{key} in {path}" not in refs.remote:
                    refs.remote.append(f"{key} in {path}")
                for name in _named_code(key, value):
                    shown = f"{key} names {name[:100]!r} in {path}"
                    if shown not in refs.remote:
                        refs.remote.append(shown)
                if key == "auto_map" and isinstance(value, dict):
                    for item in value.values():
                        refs.modules.extend(_auto_map_modules(item))
                stack.append(value)
        elif isinstance(node, list):
            stack.extend(node)
        elif isinstance(node, str):
            match = CROSS_REPO.fullmatch(node)
            if match and match.group(1) not in refs.other_repos:
                refs.other_repos.append(match.group(1))
            refs.kernels.extend(k for k in KERNEL_REPO.findall(node) if k not in refs.kernels)
    if PurePosixPath(path).name.lower() == "modules.json" and isinstance(data, list):
        for module in data:
            kind = module.get("type") if isinstance(module, dict) else None
            if isinstance(kind, str) and not kind.startswith("sentence_transformers."):
                refs.remote.append(f"custom module {kind[:100]} in {path}")
    refs.other_repos.sort()
    return refs


def _check_config_keys(info: ModelInfo, hub: HubClient) -> _Outcome:
    """Text in config.json that no known setting explains, promoted as it is."""
    paths = sorted(f.path for f in info.files if PurePosixPath(f.path).name == "config.json")
    if not paths:
        return _Outcome(Status.PASSED, "no config.json", reason=Reason.INAPPLICABLE)
    found: list[str] = []
    for path in paths[:MAX_CONFIG_FILES]:
        try:
            data = json.loads(hub.fetch_small(info.repo_id, info.commit, path, MAX_CONFIG_BYTES))
        except HubError as exc:
            return _Outcome(Status.FAILED, f"cannot read {path}: {exc}", reason=Reason.ERROR)
        except (ValueError, RecursionError):
            return _Outcome(Status.FAILED, f"{path} is not valid JSON", reason=Reason.FINDING)
        found += config_findings(path, data)
    if len(paths) > MAX_CONFIG_FILES:
        found.append(f"{len(paths) - MAX_CONFIG_FILES} more config.json files not read")
    if found:
        return _Outcome(Status.WARNING, "; ".join(found)[:1500], reason=Reason.FINDING)
    return _Outcome(Status.PASSED, f"{len(paths)} config.json file(s), no unexplained text")


def _check_card(info: ModelInfo, hub: HubClient) -> tuple[_Outcome, str]:
    """Commands in the model card that run a download, and the card's text for the review."""
    file = next((f for f in info.files if f.path.lower() == "readme.md"), None)
    if file is None:
        return _Outcome(Status.PASSED, "no model card", reason=Reason.INAPPLICABLE), ""
    if file.size > MAX_CARD_BYTES:
        return _Outcome(
            Status.WARNING,
            f"{file.path} is {file.size} bytes, too large to check; a person has to read it",
            reason=Reason.COVERAGE,
        ), ""
    try:
        raw = hub.fetch_small(info.repo_id, info.commit, file.path, MAX_CARD_BYTES)
    except HubError as exc:
        return _Outcome(Status.FAILED, f"cannot read {file.path}: {exc}", reason=Reason.ERROR), ""
    text = raw.decode("utf-8", errors="replace")
    found = card_findings(file.path, text)
    if found:
        return _Outcome(Status.WARNING, "; ".join(found), reason=Reason.FINDING), text
    return _Outcome(Status.PASSED, "the model card runs no downloaded script"), text


def _check_code_review(
    info: ModelInfo,
    code: dict[str, str],
    config: Config,
    secrets: Secrets,
    reviewer: Reviewer | None,
    now: datetime,
    card: str = "",
) -> tuple[_Outcome, Execution]:
    """The advisory LLM review of the code, with the model card beside it when both fit.
    It can fail or warn a run, never clear one. Also what was done, for provenance: which reviewer actually answered, or why none did."""
    if (info.private or info.gated) and not config.review_private_source:
        kind = "private" if info.private else "gated"
        return _Outcome(
            Status.WARNING,
            f"not sent for review: this model is {kind}, and review_private_source is off, "
            f"so its {len(code)} Python file(s) were not sent to "
            f"{config.review_model or 'a review model'}; a person has to read them",
        ), Execution(
            step="code-review",
            status="not-run",
            at=now,
            detail=f"{kind} source, review_private_source is off",
        )
    size = sum(len(text) for text in code.values())
    sent = {"files": str(len(code)), "characters": str(size)}
    if size > MAX_REVIEW_CHARS:
        detail = (
            f"{len(code)} Python file(s), {size} characters: more than the review takes "
            f"({MAX_REVIEW_CHARS}); a person has to read them"
        )
        return _Outcome(Status.FAILED, detail, reason=Reason.COVERAGE), Execution(
            step="code-review", status="not-run", at=now, tools=sent, detail="too large to send"
        )
    files = code
    if card and size + len(card) <= MAX_REVIEW_CHARS:
        files = {**code, "README.md": card}
        sent["card_characters"] = str(len(card))
    name = ""
    try:
        reviewer = reviewer or make_reviewer(config, secrets)
        name = reviewer.name
        verdict = reviewer.review(info.repo_id, info.commit, files)
    except ReviewError as exc:
        attempted = {"reviewer": name, **sent} if name else sent
        return _Outcome(
            Status.FAILED, f"setup: the code review could not run: {exc}", reason=Reason.SETUP
        ), Execution(
            step="code-review",
            status="failed" if name else "not-run",
            at=now,
            tools=attempted,
            detail=str(exc)[:300],
        )
    ran = Execution(
        step="code-review",
        status="executed",
        at=now,
        tools={"reviewer": reviewer.name, **sent},
        detail=f"verdict {verdict.verdict}",
    )
    found = "; ".join(f"{f.path} ({f.severity}): {f.issue}" for f in verdict.findings[:5])
    detail = f"{reviewer.name} (advice only): {verdict.verdict}. {verdict.summary}"
    detail = f"{detail} Findings: {found}" if found else detail
    detail = detail[:2000]
    if verdict.verdict == "malicious":
        return _Outcome(Status.FAILED, detail, reason=Reason.FINDING), ran
    if verdict.verdict == "suspicious":
        return _Outcome(Status.WARNING, detail, reason=Reason.FINDING), ran
    return _Outcome(Status.PASSED, f"{detail} The remote code still needs sign-off."), ran


def _check_remote_code(
    repo_id: str, info: ModelInfo, hub: HubClient
) -> tuple[_Outcome, dict[str, str]]:
    """The outcome, and the text of each .py file for the code review."""
    outcome, texts = _remote_code(repo_id, info, hub)
    return outcome, texts if outcome.status is not Status.FAILED else {}


def _remote_code(repo_id: str, info: ModelInfo, hub: HubClient) -> tuple[_Outcome, dict[str, str]]:
    texts: dict[str, str] = {}
    code = sorted(f.path for f in info.files if f.path.lower().endswith(".py"))
    configs = sorted((f for f in info.files if is_code_config(f.path)), key=lambda f: f.path)
    if len(code) > MAX_CODE_FILES:
        return _Outcome(
            Status.FAILED,
            f"{len(code)} Python files; more than {MAX_CODE_FILES} cannot be checked for kernels",
            reason=Reason.COVERAGE,
        ), texts
    if len(configs) > MAX_CONFIG_FILES:
        return _Outcome(
            Status.FAILED,
            f"{len(configs)} config files; more than {MAX_CONFIG_FILES} cannot be checked",
            reason=Reason.COVERAGE,
        ), texts
    found = list(code)
    kernels: list[str] = []
    unpinned: list[str] = []
    other_repos: dict[str, list[str]] = {}
    modules: set[str] = set()

    def add(refs: CodeReferences, path: str) -> None:
        found.extend(r for r in refs.remote if r not in found)
        modules.update(refs.modules)
        if refs.kernels:
            kernels.append(f"{path} ({', '.join(refs.kernels)})")
        for repo in refs.other_repos:
            other_repos.setdefault(repo, []).append(path)

    # The API's summary, in case config.json itself is not in the listing.
    summary = {k: v for k, v in info.config.items() if k != "tokenizer_config"}
    add(code_references("config.json", summary), "config.json")
    tokenizer = info.config.get("tokenizer_config")
    add(code_references("tokenizer_config.json", tokenizer), "tokenizer_config.json")
    for path in code:
        try:
            raw = hub.fetch_small(repo_id, info.commit, path, MAX_CODE_BYTES)
        except HubError as exc:
            return _Outcome(
                Status.FAILED,
                f"cannot read {path} to check for kernels: {exc}",
                reason=Reason.ERROR,
            ), texts
        texts[path] = raw.decode("utf-8", errors="replace")
        hits = kernel_loading(texts[path])
        if hits:
            kernels.append(f"{path} ({', '.join(hits)})")
        unpinned.extend(f"{path}: {call}" for call in unpinned_kernel_calls(texts[path]))
    for file in configs:
        if file.size > MAX_CONFIG_BYTES:
            return _Outcome(
                Status.FAILED,
                f"{file.path} is too large to check for remote code",
                reason=Reason.COVERAGE,
            ), texts
        try:
            raw = hub.fetch_small(repo_id, info.commit, file.path, MAX_CONFIG_BYTES)
        except HubError as exc:
            return _Outcome(
                Status.FAILED,
                f"cannot read {file.path} to check for remote code: {exc}",
                reason=Reason.ERROR,
            ), texts
        try:
            data = json.loads(raw)
        except (ValueError, RecursionError):
            return _Outcome(
                Status.FAILED, f"{file.path} is not valid JSON", stop=True, reason=Reason.FINDING
            ), texts
        add(code_references(file.path, data), file.path)

    if other_repos:
        listed = "; ".join(
            f"{repo} (from {', '.join(dict.fromkeys(paths))})"
            for repo, paths in sorted(other_repos.items())
        )
        return _Outcome(
            Status.FAILED,
            f"loads code from another repo at an unpinned revision: {listed}. "
            "That code is never scanned and can change after sign-off",
            stop=True,
            reason=Reason.FINDING,
        ), texts
    if unpinned:
        return _Outcome(
            Status.FAILED,
            f"loads Hub kernels not pinned to a commit: {'; '.join(unpinned[:5])}. "
            'That code can change after sign-off; pin it with revision="<commit>"',
            stop=True,
            reason=Reason.FINDING,
        ), texts
    if not found and not kernels:
        return _Outcome(Status.PASSED, "no remote code"), texts
    detail = f"remote code needs human sign-off: {', '.join(found)}" if found else ""
    # A .py file auto_map does not name is not imported by transformers on its own: a
    # helper the model code imports, or a plugin for a serving engine (a vLLM tool call
    # parser, say). It is reviewed all the same; loading it is a separate decision.
    unnamed = [p for p in code if PurePosixPath(p).stem not in modules]
    if unnamed:
        detail += (
            f"; not named in auto_map, so transformers does not import it on its own "
            f"(a helper, or a plugin for a serving engine): {', '.join(unnamed)}"
        )
    if kernels:
        loads = f"loads custom kernels: {'; '.join(dict.fromkeys(kernels))}"
        detail = f"{detail}; {loads}" if detail else f"needs human sign-off: {loads}"
    return _Outcome(Status.WARNING, detail, reason=Reason.FINDING), texts


def _pin_files(
    files: Iterable[RepoFile],
    allowed: Iterable[str] = (),
    onnx_models: Iterable[str] = ("model.onnx",),
) -> list[PinnedFile]:
    """Record the commit's file list. Files with unsafe paths are never recorded."""
    pinned = []
    keep_onnx = ONNX_KIND in set(allowed)
    onnx_patterns = tuple(onnx_models)
    roles = [
        (file, *file_role(file.path, keep_onnx, onnx_patterns))
        for file in files
        if _safe_path(file.path)
    ]
    # Leave out a PyTorch pickle that only duplicates kept safetensors weights; see the
    # matching rule and reasoning in _check_formats.
    has_safetensors = any(kind == "safetensors" and not left_out for _, kind, left_out in roles)
    for file, kind, left_out in roles:
        if has_safetensors and kind == "pytorch-pickle" and not left_out:
            left_out = True
        pinned.append(
            PinnedFile(
                path=file.path,
                size=file.size,
                blob_id=file.blob_id,
                sha256=file.sha256,
                kind=kind,
                left_out=left_out,
            )
        )
    return pinned


def file_role(path: str, keep_onnx: bool, onnx_models: Iterable[str]) -> tuple[str, bool]:
    """A file's kind and whether it is left out. The one classifier for both the intake
    (resolve) and ``lazaret rescan``, so the two read a file the same way."""
    kept = kept_onnx_kind(path, onnx_models) if keep_onnx else None
    if kept is not None:
        return kept, False
    other = left_out_kind(path)
    return other or classify(path) or "unsupported", other is not None


def left_out_kind(path: str) -> str | None:
    """The kind of a file that is left out (never promoted), or None for a kept file."""
    if training_log(path):
        return TRAINING_LOG_KIND
    if PurePosixPath(path).name == TRAINING_ARGS_NAME:
        return TRAINING_ARGS_KIND
    return alternative_format(path)


def onnx_kind(path: str) -> str | None:
    """``onnx`` for an ONNX model, ``onnx-data`` for ONNX external data, else None."""
    name = PurePosixPath(path).name.lower()
    if name.endswith(".onnx"):
        return ONNX_KIND
    if name.endswith(ONNX_DATA_SUFFIXES):
        return ONNX_DATA_KIND
    return None


def kept_onnx_kind(path: str, patterns: Iterable[str]) -> str | None:
    """:func:`onnx_kind` for an ONNX model whose file name matches one of ``patterns``,
    or for that model's external data (``model.onnx_data`` goes with ``model.onnx``);
    None for any other file, which is then left out."""
    kind = onnx_kind(path)
    if kind is None:
        return None
    name = PurePosixPath(path).name
    if kind == ONNX_DATA_KIND:
        for suffix in ONNX_DATA_SUFFIXES:
            if name.lower().endswith(suffix):
                name = name[: -len(suffix)] + ".onnx"
                break
    return kind if any(fnmatch.fnmatchcase(name, p) for p in patterns) else None


def training_log(path: str) -> bool:
    """Return whether a file is a TensorBoard training log."""
    return _TRAINING_LOG.fullmatch(PurePosixPath(path).name) is not None


def alternative_format(path: str) -> str | None:
    """Return the runtime a file belongs to if it is another runtime's copy of the model."""
    parts = [part.lower() for part in PurePosixPath(path).parts]
    if parts and len(parts) > 1 and parts[0] in ALTERNATIVE_DIRS:
        return ALTERNATIVE_DIRS[parts[0]]
    for part in parts[:-1]:
        for suffix, runtime in ALTERNATIVE_DIR_SUFFIXES.items():
            if part.endswith(suffix):
                return runtime
    name = parts[-1] if parts else ""
    if name.startswith("openvino_"):
        return "openvino"
    if name.endswith(".onnx.data"):
        return "onnx"
    return ALTERNATIVE_SUFFIXES.get(PurePosixPath(name).suffix)


def classify(path: str) -> str | None:
    """Return the file's kind: a weight format, ``data``, ``docs``, ``code``, or None."""
    pure = PurePosixPath(path)
    name = pure.name.lower()
    suffix = pure.suffix.lower()
    if suffix in WEIGHT_FORMATS:
        return WEIGHT_FORMATS[suffix]
    if suffix == ".py":
        return "code"
    if suffix in DATA_SUFFIXES or name in DATA_NAMES:
        return "data"
    if suffix in DOC_SUFFIXES or name in DOC_NAMES or pure.stem.lower() in DOC_NAMES:
        return "docs"
    return None


def _safe_path(path: str) -> bool:
    if not path or len(path) > 512 or "\\" in path or ":" in path:
        return False
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in path):
        return False
    if path.startswith("/"):
        return False
    return all(part not in {"", ".", ".."} for part in path.split("/"))


def _lookalike(owner: str) -> str | None:
    for known in KNOWN_AUTHORS:
        if owner.lower() == known.lower():
            return None
    folded = _fold(owner)
    for known in KNOWN_AUTHORS:
        if folded == _fold(known) or (
            len(known) >= 5 and _within_one_edit(owner.lower(), known.lower())
        ):
            return known
    return None


def _fold(name: str) -> str:
    """Collapse characters that are easy to confuse, and separators."""
    name = name.lower().replace("rn", "m").replace("vv", "w")
    name = name.translate(str.maketrans("01i|5", "ollls"))
    return re.sub(r"[-_.]", "", name)


def _within_one_edit(a: str, b: str) -> bool:
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b, strict=True)) == 1
    short, long_ = sorted((a, b), key=len)
    return any(long_[:i] + long_[i + 1 :] == short for i in range(len(long_)))


def _days(then: datetime, now: datetime) -> int:
    if then.tzinfo is None:
        then = then.replace(tzinfo=UTC)
    return max(0, (now - then).days)
