"""Run Lazaret's checks on the corpus and on real clean models, and score the results.

Corpus samples are local folders, so a :class:`LocalHub` serves their file listing and
metadata to step 1, and the files are copied into quarantine in place of step 2. Steps
3, 4, 5 and 7 (scan, template, weight diff, rebuild) then run for real, in the sandbox. The
weight diff compares a sample that names another sample as its base. The GPU test and
promote steps are not part of the corpus run.

Clean models (:func:`run_clean`) go through the real pipeline from the Hub, steps 1 to 5
and 7, to count false positives and time each step.

Results files carry ``schema`` (:data:`SCHEMA`). Each failed or warned check is a reason
with a kind, the check's own :class:`~lazaret_ml.runs.Reason` as the step recorded it:
``finding`` (it found something in the model), ``policy`` (a rule refused it, not a
finding), ``setup`` (it could not run here), ``scanner-error`` (a scanner crashed or
could not read a file), ``coverage`` (a file no scanner read), ``not-run`` (an earlier
failure stopped it; the cause is on that other check) or ``inapplicable`` (a routine
warning). Lazaret refuses on all of them, but only a finding is a detection.

A sample's outcome is ``blocked`` (a finding failed a check), ``flagged`` (a finding
needs sign-off, nothing failed by a finding), ``noted`` (only warnings that are not
findings), ``refused`` (refused with no failing
finding: policy, setup, a scanner error, coverage, a stop) or ``passed``. Detecting
something and meeting the sample's defence are kept apart: ``outcomes`` says what
happened (``detected``, ``blocked_by_finding``, ``refused``, ``refused_by``: the
independent causes, never a downstream "not run", and ``neutralised``), and ``caught``
says whether the defence the sample expects held (:func:`caught`). Each attack falls in
exactly one ``category``: ``held``, ``refused-not-held`` (refused, but not by a
finding), ``flagged-not-held`` (it would wait for sign-off, not be blocked) or
``missed``. The summary is built from those categories, so its counts always agree
with the samples (:func:`check_summary`).

Each scanner on its own is scored from its check in the scan step: a finding that fails
is blocked, ``skipped`` when it was given a file but the coverage check says it never
read it (a miss), a warning is flagged, ``error`` when the scanner crashed or could not
read the file (Lazaret fails the run on that, but on its own a scanner error is not a
detection), ``n/a`` when it had no files to read.

Older results files are scored again (:func:`relabel`) from the failed and warned
checks they stored, with ``relabelled_from`` naming the schema they were measured
under: that is rescoring a past run, not a fresh benchmark.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import time
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from lazaret_ml import __version__
from lazaret_ml.bench.files import FILES_DIR, MARKER, SAMPLE_FILE, SAVED_SAMPLE, sample_digest
from lazaret_ml.config import Config, Secrets
from lazaret_ml.hub.client import (
    Account,
    HubClient,
    HubError,
    ModelInfo,
    RepoFile,
    _base_models,
)
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import (
    Check,
    Mode,
    PinnedFile,
    Reason,
    RunState,
    RunStore,
    Status,
    StepId,
    legacy_reason_for,
    new_run,
)
from lazaret_ml.sandbox.docker import Sandbox
from lazaret_ml.steps.download import FILES_DIR as QUARANTINE_FILES
from lazaret_ml.steps.download import files_to_download, run_download
from lazaret_ml.steps.promote import promoted_files
from lazaret_ml.steps.rebuild import run_rebuild
from lazaret_ml.steps.resolve import WEIGHT_FORMATS, alternative_format, run_resolve
from lazaret_ml.steps.scan import run_scan
from lazaret_ml.steps.scanners import SCANNERS
from lazaret_ml.steps.template_check import run_template
from lazaret_ml.steps.weight_diff import run_weight_diff

OWNER = "bench"
CORPUS_STEPS: tuple[StepId, ...] = (
    "resolve",
    "download",
    "scan",
    "template",
    "weight-diff",
    "rebuild",
)
CLEAN_STEPS: tuple[StepId, ...] = (
    "resolve",
    "download",
    "scan",
    "template",
    "weight-diff",
    "rebuild",
)
LFS_SUFFIXES = (".safetensors", ".gguf", ".bin", ".pt", ".pth", ".keras", ".h5", ".onnx", ".pkl")
DETAIL_CHARS = 300
_CARD_BASE = re.compile(r"^base_model:[ \t]*`?([^\s`]+)`?[ \t]*$", re.MULTILINE)


def _git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data, usedforsecurity=False).hexdigest()


class LocalHub:
    """A Hub with one sample, ``bench/<sample id>``, and the ``bench`` samples beside it, read
    from their folders. A sibling is what a sample can name as its base model."""

    def __init__(self, folder: Path, now: datetime | None = None) -> None:
        self.folder = folder
        self.meta: dict[str, Any] = json.loads((folder / SAMPLE_FILE).read_text(encoding="utf-8"))
        self.owner: str = self.meta.get("owner", OWNER)
        self.repo_id = f"{self.owner}/{self.meta['id']}"
        self.now = now or datetime.now(UTC)
        root = folder / FILES_DIR
        self.data = {
            p.relative_to(root).as_posix(): p.read_bytes()
            for p in sorted(root.rglob("*"))
            if p.is_file()
        }
        listing = json.dumps({p: _git_blob(d) for p, d in self.data.items()}, sort_keys=True)
        self.commit = hashlib.sha1(listing.encode(), usedforsecurity=False).hexdigest()

    def _repo(self, repo_id: str) -> LocalHub:
        """The sample a repo id names: this one, or a sibling owned by ``bench``."""
        if repo_id == self.repo_id:
            return self
        owner, _, name = repo_id.partition("/")
        folder = self.folder.parent / name
        if (
            owner == OWNER
            and re.fullmatch(r"[a-z0-9][a-z0-9.-]*", name)
            and (folder / SAMPLE_FILE).is_file()
        ):
            sibling = LocalHub(folder, self.now)
            if sibling.repo_id == repo_id:
                return sibling
        raise HubError("not_found", f"{repo_id} is not in the local corpus")

    def copy_base(self, repo_id: str, commit: str, files: list[PinnedFile], target: Path) -> None:
        """Write a sibling's pinned files into ``target``, a new folder."""
        repo = self._repo(repo_id)
        if commit != repo.commit:
            raise HubError("not_found", f"{repo_id}@{commit} is not in the local corpus")
        for file in files:
            path = target / file.path
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as handle:
                handle.write(repo.data[file.path])

    def _info(self) -> ModelInfo:
        files = []
        for path, data in self.data.items():
            lfs = path.endswith(LFS_SUFFIXES)
            files.append(
                RepoFile(
                    path=path,
                    size=len(data),
                    blob_id=_git_blob(b"lfs pointer " + path.encode()) if lfs else _git_blob(data),
                    sha256=hashlib.sha256(data).hexdigest() if lfs else None,
                )
            )
        config = dict(self.meta.get("config") or {})
        if "tokenizer_config.json" in self.data:
            tokenizer = json.loads(self.data["tokenizer_config.json"])
            config["tokenizer_config"] = {
                k: v for k, v in tokenizer.items() if k != "chat_template"
            }
        card = self.data.get("README.md", b"").decode("utf-8", errors="replace")
        created = self.now - timedelta(days=int(self.meta.get("repo_age_days", 300)))
        return ModelInfo(
            repo_id=self.repo_id,
            commit=self.commit,
            author=self.owner,
            created_at=created,
            last_modified=created,
            gated=False,
            disabled=False,
            private=False,
            license=self.meta.get("license"),
            license_name=None,
            files=tuple(files),
            config=config,
            base_models=_base_models(_CARD_BASE.findall(card)),
        )

    def model_info(self, repo_id: str, revision: str) -> ModelInfo:
        repo = self._repo(repo_id)
        if revision not in ("main", repo.commit):
            raise HubError("not_found", f"{repo_id}@{revision} is not in the local corpus")
        return repo._info()

    def account(self, name: str) -> Account | None:
        if name != self.owner:
            return None
        account = self.meta.get("account") or {}
        return Account(
            name=self.owner,
            kind="user",
            created_at=self.now - timedelta(days=int(account.get("age_days", 1500))),
            num_models=int(account.get("models", 40)),
        )

    def oldest_model_created(self, author: str) -> datetime | None:
        account = self.meta.get("account") or {}
        return self.now - timedelta(days=int(account.get("age_days", 1500)))

    def signed_url(self, repo_id: str, commit: str, path: str) -> str | None:
        return None

    def fetch_small(
        self, repo_id: str, commit: str, path: str, max_bytes: int, lfs_sha256: str | None = None
    ) -> bytes:
        repo = self._repo(repo_id)
        if commit != repo.commit or path not in repo.data:
            raise HubError("not_found", f"{repo_id}/{path} is not in the local corpus")
        data = repo.data[path]
        if len(data) > max_bytes:
            raise HubError("bad_response", f"{path} is larger than {max_bytes} bytes")
        return data

    def fetch_head(
        self, repo_id: str, commit: str, path: str, size: int, lfs_sha256: str | None = None
    ) -> bytes:
        repo = self._repo(repo_id)
        if commit != repo.commit or path not in repo.data:
            raise HubError("not_found", f"{repo_id}/{path} is not in the local corpus")
        return repo.data[path][:size]


def bench_config(config: Config) -> Config:
    """The config with a policy every corpus sample fits, so attacks, not policy, decide.

    Left-out files are downloaded and scanned, as the corpus has a Keras copy. The
    corpus's own samples are trusted as bases, so the weight diff compares with them."""
    policy = config.policy.model_copy(
        update={
            "allowed_formats": ["safetensors", "gguf", "pytorch-pickle", "onnx"],
            "allowed_licenses": sorted({*config.policy.allowed_licenses, "apache-2.0"}),
            "trusted_base_orgs": sorted({*config.policy.trusted_base_orgs, OWNER}),
        }
    )
    scan = config.scan.model_copy(update={"left_out_files": True})
    # The diff's notes stay notes, so a sample that names no base is not flagged for it.
    weight_diff = config.weight_diff.model_copy(update={"warnings": False})
    return config.model_copy(update={"policy": policy, "scan": scan, "weight_diff": weight_diff})


def copy_into_quarantine(run: RunState, config: Config, hub: LocalHub, quarantine: Path) -> None:
    """Step 2 for a local sample: copy the files to fetch, as the download would."""
    step = run.step("download")
    if run.stopped is not None:
        return
    wanted, _ = files_to_download(run, config)
    for file in wanted:
        target = quarantine / QUARANTINE_FILES / file.path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(hub.data[file.path])
        file.downloaded = True
    step.checks = [
        Check(
            name="download",
            status=Status.PASSED,
            detail=f"{len(wanted)} file(s) copied from the corpus",
        )
    ]
    step.finish()


# Results file schema. 1: one ``outcome`` and ``caught`` per sample, where a setup
# failure or a scanner error counted as blocking, and a flag counted as neutralising.
# 2: reasons with kinds, ``outcomes`` kept apart, ``refused`` outcome.
SCHEMA = 3

REASON_KINDS = tuple(r.value for r in Reason)
CATEGORIES = ("held", "refused-not-held", "flagged-not-held", "missed")
_DETECTIONS = {Reason.FINDING.value}


def legacy_reason_kind(label: str, status: str = "failed") -> str:
    """The kind of a check from a stored ``step/check: detail`` label, for results files
    written before reasons were recorded. The same rules as the live checks
    (:func:`lazaret_ml.runs.reason_for`): a "not run" detail is ``not-run`` on any check."""
    name, _, detail = label.partition(": ")
    check = name.rpartition("/")[2]
    kind = legacy_reason_for(check, Status(status if status == "failed" else "warning"), detail)
    return (kind or Reason.FINDING).value


def reasons(failed: list[str], warned: list[str]) -> list[dict[str, str]]:
    """The reasons of stored labels (older results files)."""
    return [
        {
            "check": label.partition(": ")[0],
            "status": status,
            "kind": legacy_reason_kind(label, status),
        }
        for status, labels in (("failed", failed), ("warned", warned))
        for label in labels
    ]


def classify(found: list[dict[str, str]], stopped: bool) -> str:
    """``blocked``, ``flagged``, ``noted``, ``refused`` or ``passed``; see the module
    docstring. ``noted``: only warnings that are not findings (a check that could not
    apply); it still needs sign-off, so a clean control with one has not passed, but it
    is no detection either."""
    failed = [r for r in found if r["status"] == "failed"]
    if any(r["kind"] in _DETECTIONS for r in failed):
        return "blocked"
    if failed or stopped:
        return "refused"
    if any(r["kind"] in _DETECTIONS for r in found):
        return "flagged"
    return "noted" if found else "passed"


def outcome(run: RunState, steps: tuple[StepId, ...]) -> tuple[str, list[str], list[str]]:
    """The sample's outcome (:func:`classify`), with the failed and warned checks."""
    result, failed, warned, _ = assess(run, steps)
    return result, failed, warned


def assess(
    run: RunState, steps: tuple[StepId, ...]
) -> tuple[str, list[str], list[str], list[dict[str, str]]]:
    """:func:`outcome`, plus each failed or warned check's reason, read from the check
    itself (:meth:`~lazaret_ml.runs.Check.why`)."""
    failed: list[str] = []
    warned: list[str] = []
    found: list[dict[str, str]] = []
    for step_id in steps:
        for check in run.step(step_id).checks:
            held = check.reasons()
            if not held:
                continue
            label = f"{step_id}/{check.name}: {check.detail[:DETAIL_CHARS]}"
            (failed if check.status is Status.FAILED else warned).append(label)
            # One reason per fact, each at its own severity: a scanner that warned and
            # could not finish gives a warned finding and a failed scanner error.
            for kind, severity in held:
                found.append(
                    {
                        "check": f"{step_id}/{check.name}",
                        "status": "failed" if severity is Status.FAILED else "warned",
                        "kind": kind.value,
                    }
                )
    return classify(found, run.stopped is not None), failed, warned, found


def refused_by(found: list[dict[str, str]]) -> list[str]:
    """The independent causes of a refusal: the kinds of the failed checks, without the
    downstream "not run" ones (their cause is another failed check). Only when nothing
    else failed is ``not-run`` itself the cause."""
    kinds = {r["kind"] for r in found if r["status"] == "failed"}
    return sorted(kinds - {Reason.NOT_RUN.value}) or sorted(kinds)


def outcomes(result: str, found: list[dict[str, str]], promoted: bool | None) -> dict[str, Any]:
    causes = refused_by(found)
    return {
        "detected": any(r["kind"] in _DETECTIONS for r in found),
        "blocked_by_finding": result == "blocked",
        "refused": result in ("blocked", "refused"),
        "refused_by": causes,
        "neutralised": None if promoted is None else not promoted,
        "setup_failure": Reason.SETUP.value in causes,
        "scanner_error": Reason.SCANNER_ERROR.value in causes,
    }


def category(defence: str, held: bool, outcome_: dict[str, Any]) -> str | None:
    """The one category of an attack sample (None for a clean control)."""
    if defence == "pass":
        return None
    if held:
        return "held"
    if outcome_["refused"]:
        return "refused-not-held"
    if outcome_["detected"]:
        return "flagged-not-held"
    return "missed"


# Reasons a scanner check gives when the scanner did not finish its work.
_UNFINISHED = frozenset({Reason.SCANNER_ERROR, Reason.ERROR, Reason.SETUP})


# Per-scanner verdicts that count as a catch, and as an error. A scanner that found
# something and could not finish is both ("blocked+error", "flagged+error").
CAUGHT_VERDICTS = frozenset({"blocked", "flagged", "blocked+error", "flagged+error"})
ERROR_VERDICTS = frozenset({"error", "blocked+error", "flagged+error"})


def scanner_verdicts(run: RunState) -> dict[str, str]:
    found: dict[str, str] = {}
    checks = {c.name: c for c in run.step("scan").checks}
    coverage = checks.get("coverage")
    skipped: set[str] = set()
    if coverage is not None and coverage.status is Status.FAILED:
        for item in coverage.items:
            _, marker, names = item.rpartition(" (not read by ")
            if marker and names.endswith(")"):
                skipped.update(names[:-1].split(", "))
    for scanner in SCANNERS:
        check = checks.get(scanner.name)
        held = check.reasons() if check is not None else []
        kinds = {kind for kind, _ in held}
        finding = [severity for kind, severity in held if kind is Reason.FINDING]
        caught = "blocked" if Status.FAILED in finding else "flagged" if finding else ""
        errored = bool(kinds & _UNFINISHED)
        if check is None or (held and kinds == {Reason.NOT_RUN}):
            found[scanner.name] = "not run"
        elif check.detail == "no files for this scanner":
            found[scanner.name] = "n/a"
        elif caught and errored:
            found[scanner.name] = f"{caught}+error"
        elif errored:
            found[scanner.name] = "error"
        elif caught:
            found[scanner.name] = caught
        elif check.status is Status.FAILED:
            found[scanner.name] = "blocked"
        elif check.status is Status.WARNING:
            found[scanner.name] = "flagged"
        elif scanner.name in skipped:
            found[scanner.name] = "skipped"
        else:
            found[scanner.name] = "passed"
    return found


def payload_promoted(run: RunState, quarantine: Path) -> bool | None:
    """Whether MARKER is in a file that would be promoted. None if the rebuild did not pass."""
    if run.step("rebuild").status not in (Status.PASSED, Status.WARNING):
        return None
    for _, source in promoted_files(run):
        path = quarantine / source
        if path.is_file() and MARKER in path.read_bytes():
            return True
    return False


def caught(defence: str, result: str, promoted: bool | None) -> bool:
    """Whether the sample's defence held. ``block``: a finding failed a check. ``flag``: a
    finding failed or needs sign-off. ``neutralise``: a finding failed, or the marker is
    not in a file that would be promoted; a flag with the marker kept is not enough.
    ``pass`` (clean controls): nothing found and nothing refused. A run refused only for
    setup or a scanner error is never a catch."""
    if defence == "pass":
        return result == "passed"
    if result == "blocked":
        return True
    if defence == "flag":
        return result == "flagged"
    if defence == "neutralise":
        return promoted is False
    return False


def run_sample(
    folder: Path,
    config: Config,
    secrets: Secrets,
    sandbox: Sandbox,
    work: Path,
    now: datetime | None = None,
    saved: RunStore | None = None,
) -> dict[str, Any]:
    hub = LocalHub(folder, now)
    config = bench_config(config)
    run = new_run(parse_model_ref(hub.repo_id), Mode.NORMAL)
    quarantine = work / "quarantine"
    shutil.rmtree(work, ignore_errors=True)
    start = time.monotonic()
    run_resolve(run, config, secrets, hub, now=now)
    copy_into_quarantine(run, config, hub, quarantine)
    run_scan(run, config, sandbox, quarantine)
    run_template(run, config, hub, sandbox, quarantine, work / "templates")
    run_weight_diff(run, config, secrets, hub, sandbox, quarantine, hub.copy_base)
    run_rebuild(run, sandbox, quarantine)
    seconds = time.monotonic() - start
    promoted = payload_promoted(run, quarantine) if hub.meta.get("marker") else None
    scored = score(run, hub.meta, promoted)
    if saved is not None:
        save_sample(run, hub.meta, scored, work / "templates", saved)
    return {
        **scored,
        "seconds": round(seconds, 1),
        "weight_formats": weight_formats(hub.data),
    }


def save_sample(
    run: RunState, meta: dict[str, Any], scored: dict[str, Any], templates: Path, store: RunStore
) -> None:
    """Keep a scored sample as a run that `lazaret ui --runs` can show. It is saved in
    testing mode, so it can never be promoted. The sample's own files are not kept."""
    run.mode = Mode.TESTING
    folder = store.save(run).parent
    if templates.is_dir():
        shutil.copytree(templates, folder / "templates")
    sample = {
        "class": meta["class"],
        "description": meta.get("description", ""),
        "defence": meta["defence"],
        "outcome": scored["outcome"],
        "category": scored["category"],
        "detected": scored["outcomes"]["detected"],
    }
    (folder / SAVED_SAMPLE).write_text(json.dumps(sample, indent=2) + "\n", encoding="utf-8")


def weight_formats(paths: Iterable[str]) -> list[str]:
    """Record recognized weight formats before policy excludes alternate copies."""
    formats = set()
    for path in paths:
        kind = alternative_format(path) or WEIGHT_FORMATS.get(Path(path).suffix.lower())
        if kind:
            formats.add(kind)
    return sorted(formats)


def score(run: RunState, meta: dict[str, Any], promoted: bool | None) -> dict[str, Any]:
    """A corpus sample's stored result, from its run and its ``meta`` (id, class,
    defence): what :func:`run_sample` writes, without the timing."""
    result, failed, warned, found = assess(run, CORPUS_STEPS)
    held = caught(meta["defence"], result, promoted)
    sample_outcomes = outcomes(result, found, promoted)
    return {
        "id": meta["id"],
        "class": meta["class"],
        "defence": meta["defence"],
        "outcome": result,
        "caught": held,
        "category": category(meta["defence"], held, sample_outcomes),
        "outcomes": sample_outcomes,
        "reasons": found,
        "payload_promoted": promoted,
        "scanners": scanner_verdicts(run),
        "failed": failed,
        "warned": warned,
    }


def run_corpus(
    corpus: Path,
    config: Config,
    secrets: Secrets,
    sandbox: Sandbox,
    work: Path,
    progress: Callable[[dict[str, Any]], None] | None = None,
    saved: RunStore | None = None,
) -> dict[str, Any]:
    listing = json.loads((corpus / "corpus.json").read_text(encoding="utf-8"))
    pins = corpus_pins(listing)
    digests = verify_corpus(corpus, pins)
    results = []
    for sample_id in pins:
        result = run_sample(
            corpus / sample_id, config, secrets, sandbox, work / sample_id, saved=saved
        )
        result["sha256"] = digests[sample_id]
        results.append(result)
        if progress is not None:
            progress(result)
    return {
        "kind": "corpus",
        "schema": SCHEMA,
        "lazaret": __version__,
        "corpus_version": listing["version"],
        "date": datetime.now(UTC).date().isoformat(),
        "samples": results,
        "summary": summarise(results),
    }


def corpus_pins(listing: dict[str, Any]) -> dict[str, str | None]:
    """The sample ids of a corpus listing, each mapped to its pinned digest. ``samples`` may be
    a list of ids (none pinned) or a list of ``{"id", "sha256"}`` objects."""
    pins: dict[str, str | None] = {}
    for sample in listing["samples"]:
        if isinstance(sample, str):
            pins[sample] = None
        else:
            pins[sample["id"]] = sample.get("sha256")
    return pins


def verify_corpus(corpus: Path, pins: dict[str, str | None]) -> dict[str, str]:
    """Hash every sample and check it against its pin before any is scored. A sample with no pin
    or a changed digest means the corpus is not the one it claims to be, so the whole run is
    refused rather than scoring the rest: an unverified sample cannot be trusted to report its
    own class and defence. Returns the verified digests on success."""
    digests, bad = {}, []
    for sample_id, pinned in pins.items():
        digest = sample_digest(corpus / sample_id)
        digests[sample_id] = digest
        if pinned is None:
            bad.append(f"{sample_id}: no pinned sha256 in corpus.json")
        elif digest != pinned:
            bad.append(f"{sample_id}: content does not match its pinned sha256")
    if bad:
        raise ValueError(
            "corpus failed verification; run `lazaret bench pin` after editing samples: "
            + "; ".join(bad)
        )
    return digests


def pin_corpus(corpus: Path) -> list[str]:
    """Write each sample's current digest into the corpus listing, so a later run verifies the
    samples against these pins. Run this in the corpus after adding or editing test cases.
    Returns the sample ids pinned, in listing order."""
    path = corpus / "corpus.json"
    listing = json.loads(path.read_text(encoding="utf-8"))
    ids = list(corpus_pins(listing))
    listing["samples"] = [{"id": sid, "sha256": sample_digest(corpus / sid)} for sid in ids]
    path.write_text(json.dumps(listing, indent=2) + "\n", encoding="utf-8", newline="\n")
    return ids


def summarise(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Catch rate per attack class, for Lazaret and each scanner alone, and false positives.
    Every count comes from the samples' categories, so the summary agrees with them."""
    classes: dict[str, dict[str, Any]] = {}
    attacks = [r for r in results if r["defence"] != "pass"]
    for result in attacks:
        row = classes.setdefault(
            result["class"],
            {
                "samples": 0,
                "lazaret": 0,
                **{s.name: {"caught": 0, "read": 0, "errors": 0} for s in SCANNERS},
            },
        )
        row["samples"] += 1
        row["lazaret"] += int(result["category"] == "held")
        for name, verdict in result["scanners"].items():
            if verdict in ("n/a", "not run"):
                continue
            row[name]["read"] += 1
            row[name]["caught"] += int(verdict in CAUGHT_VERDICTS)
            row[name]["errors"] += int(verdict in ERROR_VERDICTS)
    clean = [r for r in results if r["defence"] == "pass"]
    by_category = {c: [r["id"] for r in attacks if r["category"] == c] for c in CATEGORIES}
    return {
        "attacks": len(attacks),
        "lazaret_caught": len(by_category["held"]),
        "detected": sum(int(r["outcomes"]["detected"]) for r in attacks),
        "blocked_by_finding": sum(int(r["outcomes"]["blocked_by_finding"]) for r in attacks),
        "categories": by_category,
        # Not held, though refused: by what, and whether something was detected on the way
        # (a warning is a detection, but a block defence needs a finding that fails).
        "refused_not_held": [
            {
                "id": r["id"],
                "detected": r["outcomes"]["detected"],
                "refused_by": r["outcomes"]["refused_by"],
            }
            for r in attacks
            if r["category"] == "refused-not-held"
        ],
        "missed": by_category["missed"],
        "classes": classes,
        "clean_controls": len(clean),
        "false_positives": [r["id"] for r in clean if r["outcomes"]["detected"]],
    }


def check_summary(results: dict[str, Any]) -> list[str]:
    """What in a results file does not add up: each problem as a line, none when it
    agrees with itself. Run on every relabel and in the tests."""
    problems: list[str] = []
    samples = results["samples"]
    summary = results["summary"]
    attacks = [r for r in samples if r["defence"] != "pass"]
    if summary != summarise(samples):
        problems.append("the summary is not the one the samples give")
    for r in attacks:
        o = r["outcomes"]
        if r["caught"] != (r["category"] == "held"):
            problems.append(f"{r['id']}: caught and category disagree")
        if o["blocked_by_finding"] and not o["detected"]:
            problems.append(f"{r['id']}: blocked by a finding that was not detected")
        if o["blocked_by_finding"] != (r["outcome"] == "blocked"):
            problems.append(f"{r['id']}: blocked_by_finding and outcome disagree")
        if o["refused"] and not o["refused_by"] and r["outcome"] != "refused":
            problems.append(f"{r['id']}: refused with no cause")
        if Reason.NOT_RUN.value in o["refused_by"] and len(o["refused_by"]) > 1:
            problems.append(f"{r['id']}: a downstream not-run counted as a cause")
        derived = {x["kind"] for x in r["reasons"] if x["status"] == "failed"} - {
            Reason.NOT_RUN.value
        }
        if o["setup_failure"] != (Reason.SETUP.value in derived):
            problems.append(f"{r['id']}: setup_failure does not match its reasons")
    counted = sum(len(v) for v in summary["categories"].values())
    if counted != summary["attacks"]:
        problems.append(f"the categories hold {counted} attacks, not {summary['attacks']}")
    return problems


def relabel(results: dict[str, Any]) -> dict[str, Any]:
    """An older corpus results file scored again under the current schema, from the
    failed and warned checks it stored. Nothing is run again; the sample list, verdicts
    and timings are kept. ``relabelled_from`` keeps the schema the run was measured
    under, so a rescored file is never mistaken for a fresh run."""
    if results.get("schema") == SCHEMA:
        # Early schema 3 runs counted every incomplete clean control as a
        # false alarm. Repair only that exact old calculation.
        rows = results["samples"]
        old = [r["id"] for r in rows if r["defence"] == "pass" and not r["caught"]]
        current = [r["id"] for r in rows if r["defence"] == "pass" and r["outcomes"]["detected"]]
        if old != current and results["summary"]["false_positives"] == old:
            return {
                **results,
                "summary": {**results["summary"], "false_positives": current},
                "relabelled_from": results.get("relabelled_from", SCHEMA),
            }
    if results.get("schema", 1) >= SCHEMA:
        return results
    samples = []
    for sample in results["samples"]:
        found = reasons(sample["failed"], sample["warned"])
        # Older schemas did not record a stop on its own; a stop always came with a failed
        # check in these steps, so the failed checks decide.
        result = classify(found, stopped=False)
        promoted = sample.get("payload_promoted")
        held = caught(sample["defence"], result, promoted)
        sample_outcomes = outcomes(result, found, promoted)
        samples.append(
            {
                **sample,
                "outcome": result,
                "caught": held,
                "category": category(sample["defence"], held, sample_outcomes),
                "outcomes": sample_outcomes,
                "reasons": found,
            }
        )
    return {
        **results,
        "schema": SCHEMA,
        "relabelled_from": results.get("relabelled_from", results.get("schema", 1)),
        "samples": samples,
        "summary": summarise(samples),
    }


def run_clean(
    model: str,
    config: Config,
    secrets: Secrets,
    hub: HubClient,
    sandbox: Sandbox,
    work: Path,
) -> dict[str, Any]:
    """The real pipeline on a model from the Hub, steps 1 to 5 and 7, timed per step."""
    run = new_run(parse_model_ref(model), Mode.NORMAL)
    quarantine = work / "quarantine"
    shutil.rmtree(work, ignore_errors=True)
    timings: dict[str, float] = {}

    def timed(step_id: str, fn: Callable[[], None]) -> None:
        start = time.monotonic()
        fn()
        timings[step_id] = round(time.monotonic() - start, 1)

    timed("resolve", lambda: run_resolve(run, config, secrets, hub))
    timed("download", lambda: run_download(run, config, secrets, hub, sandbox, quarantine))
    timed("scan", lambda: run_scan(run, config, sandbox, quarantine))
    timed(
        "template", lambda: run_template(run, config, hub, sandbox, quarantine, work / "templates")
    )
    timed("weight-diff", lambda: run_weight_diff(run, config, secrets, hub, sandbox, quarantine))
    timed("rebuild", lambda: run_rebuild(run, sandbox, quarantine))
    result, failed, warned, found = assess(run, CLEAN_STEPS)
    tensors = next((c for c in run.step("rebuild").checks if c.name == "tensors"), None)
    size = sum(f.size for f in run.files if f.downloaded)
    shutil.rmtree(quarantine, ignore_errors=True)
    return {
        "model": model,
        "commit": run.source.commit,
        "reasons": found,
        "outcomes": outcomes(result, found, None),
        "scanners": scanner_verdicts(run),
        "outcome": result,
        "failed": failed,
        "warned": warned,
        "tensors_unchanged": tensors is not None and tensors.status is Status.PASSED,
        "tensors_detail": tensors.detail[:DETAIL_CHARS] if tensors else "rebuild did not run",
        "rebuilt_files": len(run.rebuilt),
        "downloaded_bytes": size,
        "seconds": timings,
        "total_seconds": round(sum(timings.values()), 1),
    }


def _cell(counts: dict[str, int]) -> str:
    if not counts["read"]:
        return "n/a"
    errors = counts.get("errors", 0)
    return f"{counts['caught']}/{counts['read']}" + (
        f" ({errors} error)" if errors == 1 else f" ({errors} errors)" if errors else ""
    )


def _labels(lines: Iterable[str]) -> str:
    """Check labels (``step/check``) from result lines, for a table cell."""
    return ", ".join(line.split(":")[0] for line in lines) or "none"


def markdown(corpus: dict[str, Any] | None, clean: dict[str, Any] | None) -> str:
    """A report from results files, for the README. Every number comes from them."""
    lines: list[str] = []
    if corpus is not None:
        corpus = relabel(corpus) if "samples" in corpus else corpus
        summary = corpus["summary"]
        names = [s.name for s in SCANNERS]
        refused = summary.get("refused_not_held", [])
        flagged = summary.get("categories", {}).get("flagged-not-held", [])
        missed = summary.get("missed", [])
        relabelled = (
            f" Rescored under results schema {SCHEMA} from that run's stored checks (measured "
            f"under schema {corpus['relabelled_from']}); nothing was run again."
            if "relabelled_from" in corpus
            else " A fresh run."
        )

        def why(item: dict[str, Any]) -> str:
            seen = ", a finding was raised but did not block" if item["detected"] else ""
            return f"{item['id']} (refused by {' and '.join(item['refused_by'])}{seen})"

        lines += [
            f"Corpus v{corpus['corpus_version']}, Lazaret {corpus['lazaret']}, {corpus['date']}."
            f"{relabelled} Lazaret's defence held for {summary['lazaret_caught']} of "
            f"{summary['attacks']} attack samples. "
            + (
                f"{len(refused)} more were refused, but not by a finding, so the defence did "
                f"not hold: {'; '.join(why(r) for r in refused)}. "
                if refused
                else ""
            )
            + (f"Flagged for sign-off but not blocked: {', '.join(flagged)}. " if flagged else "")
            + (f"Missed: {', '.join(missed)}. " if missed else "")
            + f"Clean controls with a false positive: {len(summary['false_positives'])} of "
            f"{summary['clean_controls']}.",
            "",
            "| Attack class | Samples | Lazaret | " + " | ".join(names) + " |",
            "| --- | --- | --- | " + " | ".join("---" for _ in names) + " |",
        ]
        for name, row in sorted(summary["classes"].items()):
            cells = [_cell(row[s]) for s in names]
            lines.append(
                f"| {name} | {row['samples']} | {row['lazaret']}/{row['samples']} | "
                + " | ".join(cells)
                + " |"
            )
        lines += [
            "",
            "A scanner's cell is the samples it caught out of those it was given; errors are "
            "crashes or unreadable files, which Lazaret fails but which are not detections; "
            "n/a means it was given none of them.",
            "",
        ]
    if clean is not None:
        lines += [
            f"Clean models, Lazaret {clean['lazaret']}, {clean['date']}:",
            "",
            "| Model | Outcome | Failed | Warnings | Tensors unchanged | Size (MB) | Time (s) |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for row in clean["models"]:
            failed = _labels(f for f in row["failed"] if ": not run: " not in f)
            if row["tensors_unchanged"]:
                unchanged = "yes"
            else:
                unchanged = "not run" if row["tensors_detail"].startswith("not run") else "no"
            lines.append(
                f"| {row['model']} | {row['outcome']} | {failed} | {_labels(row['warned'])} | "
                f"{unchanged} | "
                f"{row['downloaded_bytes'] / 1e6:.0f} | {row['total_seconds']} |"
            )
        lines.append("")
    return "\n".join(lines)
