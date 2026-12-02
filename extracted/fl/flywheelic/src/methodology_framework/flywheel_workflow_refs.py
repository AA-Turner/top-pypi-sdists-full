"""Utilities for Flywheel version refs.

A Flywheel ref is either a reusable workflow ref
(``invoice-cloud/Flywheel/.github/workflows/<name>.yml@<ref>``) or a composite
action ref (``invoice-cloud/Flywheel/.github/actions/<name>@<ref>``, as pinned by
the consumer materialize caller). Both are compared to ``.flywheel/version``.
"""

from __future__ import annotations

import io
import json
import re
import urllib.request
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

VERSION_FILE = Path(".flywheel") / "version"
RELEASE_POLICY_FILE = Path(".flywheel") / "release-policy.json"
PACKAGED_RELEASE_POLICY_RESOURCE = ("release_policy", "release-policy.json")
PYPI_PACKAGE_NAME = "FlywheelIC"
PYPI_PROJECT_JSON_URL = f"https://pypi.org/pypi/{PYPI_PACKAGE_NAME}/json"
WHEEL_RELEASE_POLICY_PATH = "methodology_framework/" + "/".join(PACKAGED_RELEASE_POLICY_RESOURCE)
PACKAGED_WRAPPER_TEMPLATE_RESOURCE = ("templates", "github_workflows", "wrappers")
WORKFLOWS_DIR = Path(".github") / "workflows"
WRAPPER_GLOB = "flywheel-*.yml"

VERSION_RE = re.compile(r"^v\d+\.\d+\.\d+$")
UPSTREAM_REF_RE = re.compile(
    r"(?P<owner>invoice-cloud)/(?P<repo>Flywheel)/"
    r"(?P<workflow_path>\.github/workflows/[-A-Za-z0-9_.]+\.yml)"
    r"@(?P<ref>[^\s\"']+)",
    re.IGNORECASE,
)
UPSTREAM_ACTION_REF_RE = re.compile(
    r"(?P<owner>invoice-cloud)/(?P<repo>Flywheel)/"
    r"(?P<action_path>\.github/actions/[-A-Za-z0-9_.]+)"
    r"@(?P<ref>[^\s\"']+)",
    re.IGNORECASE,
)
FLYWHEEL_VERSION_RE = re.compile(
    r"(?P<indent>[ \t]*)flywheel_version:\s*[\"'](?P<version>[^\"']+)[\"']"
)


@dataclass(frozen=True, order=True)
class Version:
    """Stable Flywheel release version."""

    major: int
    minor: int
    patch: int

    def __str__(self) -> str:
        return f"v{self.major}.{self.minor}.{self.patch}"


@dataclass(frozen=True)
class ReleasePolicy:
    """Flywheel release freshness policy."""

    latest: str
    minimum_supported: str
    max_minor_lag: int
    blocked_versions: tuple[str, ...]
    warning_versions: tuple[str, ...]


@dataclass(frozen=True)
class LiveReleasePolicy:
    """A release policy read from the latest published Flywheel package."""

    package_version: str
    policy: ReleasePolicy


@dataclass(frozen=True)
class FlywheelRef:
    """A Flywheel reusable workflow ref found in a wrapper file."""

    wrapper_file: Path
    workflow_path: str
    ref: str
    raw: str


@dataclass(frozen=True)
class FlywheelVersionInput:
    """A flywheel_version input found in a wrapper file."""

    wrapper_file: Path
    version: str
    raw: str


@dataclass(frozen=True)
class CheckResult:
    """Result of comparing wrapper refs to the repo's version file."""

    expected_version: str
    wrapper_files: tuple[Path, ...]
    refs: tuple[FlywheelRef, ...]
    mismatches: tuple[FlywheelRef, ...]
    version_inputs: tuple[FlywheelVersionInput, ...]
    version_input_mismatches: tuple[FlywheelVersionInput, ...]
    missing_version_inputs: tuple[Path, ...] = ()


@dataclass(frozen=True)
class FreshnessResult:
    """Result of comparing a repo version to the release policy."""

    current_version: str
    policy: ReleasePolicy
    minor_lag: int
    effective_max_minor_lag: int
    failures: tuple[str, ...]
    warnings: tuple[str, ...]


@dataclass(frozen=True)
class UpdateResult:
    """Result of updating wrapper refs and the version file."""

    version: str
    changed_files: tuple[Path, ...]
    dry_run: bool


def display_path(path: Path) -> str:
    """Return a stable repo-relative path string for CLI output."""
    return path.as_posix()


def _reject_unsafe_path_text(path: Path) -> None:
    path_text = str(path)
    if "\x00" in path_text or "\n" in path_text or "\r" in path_text:
        raise ValueError(f"Invalid path: {path}")


def _resolve_repo_root(repo_root: Path) -> Path:
    _reject_unsafe_path_text(repo_root)
    return repo_root.expanduser().resolve(strict=False)


def _repo_path(repo_root: Path, relative: Path) -> Path:
    """Return a normalized path guaranteed to stay inside repo_root."""
    _reject_unsafe_path_text(relative)
    root = _resolve_repo_root(repo_root)
    candidate = (
        relative.expanduser().resolve(strict=False)
        if relative.is_absolute()
        else (root / relative).resolve(strict=False)
    )
    if not candidate.is_relative_to(root):
        raise ValueError(f"Path escapes repository root: {display_path(relative)}")
    return candidate


def _repo_relative_path(repo_root: Path, path: Path) -> Path:
    root = _resolve_repo_root(repo_root)
    return _repo_path(root, path).relative_to(root)


def normalize_version_ref(version: str) -> str:
    """Strip outer whitespace and validate a Flywheel release ref."""
    normalized = version.strip()
    parse_version_ref(normalized)
    return normalized


def parse_version_ref(version: str) -> Version:
    """Parse a stable Flywheel version ref."""
    normalized = version.strip()
    if not VERSION_RE.fullmatch(normalized):
        raise ValueError(
            f"Invalid Flywheel version ref '{version}'. Expected a stable ref like v0.4.6."
        )
    major, minor, patch = (int(part) for part in normalized.removeprefix("v").split("."))
    return Version(major=major, minor=minor, patch=patch)


def read_version_file(repo_root: Path) -> str:
    """Read and validate .flywheel/version."""
    version_path = _repo_path(repo_root, VERSION_FILE)
    if not version_path.exists():
        raise FileNotFoundError(f"Missing Flywheel version file: {display_path(VERSION_FILE)}")
    return normalize_version_ref(version_path.read_text(encoding="utf-8"))


def discover_wrapper_files(repo_root: Path) -> tuple[Path, ...]:
    """Return local Flywheel wrapper workflow paths, repo-relative."""
    workflows_dir = _repo_path(repo_root, WORKFLOWS_DIR)
    if not workflows_dir.exists():
        return ()
    root = _resolve_repo_root(repo_root)
    return tuple(
        sorted(
            path.resolve(strict=False).relative_to(root)
            for path in workflows_dir.glob(WRAPPER_GLOB)
            if path.is_file()
        )
    )


def find_flywheel_refs(text: str, wrapper_file: Path) -> tuple[FlywheelRef, ...]:
    """Find upstream Flywheel reusable workflow refs and composite action refs.

    Structured reusable-job refs take precedence when present. Otherwise every
    workflow ref and action ref in ``text`` is returned in file order; an action
    ref's ``workflow_path`` holds its ``.github/actions/<name>`` path.
    """
    structured_refs = _find_flywheel_refs_in_reusable_jobs(text, wrapper_file)
    if structured_refs:
        return structured_refs

    matches = sorted(
        [
            *((match, "workflow_path") for match in UPSTREAM_REF_RE.finditer(text)),
            *((match, "action_path") for match in UPSTREAM_ACTION_REF_RE.finditer(text)),
        ],
        key=lambda item: item[0].start(),
    )
    return tuple(
        FlywheelRef(
            wrapper_file=wrapper_file,
            workflow_path=match.group(path_group),
            ref=match.group("ref"),
            raw=match.group(0),
        )
        for match, path_group in matches
    )


def is_action_ref(ref: FlywheelRef) -> bool:
    """Return whether ``ref`` is a composite action ref rather than a workflow ref."""
    return UPSTREAM_ACTION_REF_RE.fullmatch(ref.raw) is not None


def find_flywheel_version_inputs(
    text: str, wrapper_file: Path
) -> tuple[FlywheelVersionInput, ...]:
    """Find flywheel_version input values in a wrapper file."""
    structured_inputs = _find_flywheel_version_inputs_in_reusable_jobs(text, wrapper_file)
    if structured_inputs is not None:
        return structured_inputs

    inputs: list[FlywheelVersionInput] = []
    for match in FLYWHEEL_VERSION_RE.finditer(text):
        inputs.append(
            FlywheelVersionInput(
                wrapper_file=wrapper_file,
                version=match.group("version"),
                raw=match.group(0),
            )
        )
    return tuple(inputs)


def _load_workflow_mapping(text: str) -> Mapping[Any, Any] | None:
    try:
        loaded = yaml.safe_load(text)
    except yaml.YAMLError:
        return None
    if not isinstance(loaded, Mapping):
        return None
    return loaded


def _flywheel_reusable_jobs(text: str) -> tuple[tuple[Mapping[Any, Any], re.Match[str]], ...]:
    workflow = _load_workflow_mapping(text)
    if workflow is None:
        return ()

    jobs = workflow.get("jobs")
    if not isinstance(jobs, Mapping):
        return ()

    reusable_jobs: list[tuple[Mapping[Any, Any], re.Match[str]]] = []
    for job in jobs.values():
        if not isinstance(job, Mapping):
            continue
        uses = job.get("uses")
        if not isinstance(uses, str):
            continue
        match = UPSTREAM_REF_RE.fullmatch(uses.strip())
        if match is not None:
            reusable_jobs.append((job, match))
    return tuple(reusable_jobs)


def _find_flywheel_refs_in_reusable_jobs(text: str, wrapper_file: Path) -> tuple[FlywheelRef, ...]:
    refs: list[FlywheelRef] = []
    for _job, match in _flywheel_reusable_jobs(text):
        refs.append(
            FlywheelRef(
                wrapper_file=wrapper_file,
                workflow_path=match.group("workflow_path"),
                ref=match.group("ref"),
                raw=match.group(0),
            )
        )
    return tuple(refs)


def _find_flywheel_version_inputs_in_reusable_jobs(
    text: str, wrapper_file: Path
) -> tuple[FlywheelVersionInput, ...] | None:
    reusable_jobs = _flywheel_reusable_jobs(text)
    if not reusable_jobs:
        return None

    inputs: list[FlywheelVersionInput] = []
    for job, _match in reusable_jobs:
        with_inputs = job.get("with")
        if not isinstance(with_inputs, Mapping) or "flywheel_version" not in with_inputs:
            continue
        version = str(with_inputs["flywheel_version"])
        inputs.append(
            FlywheelVersionInput(
                wrapper_file=wrapper_file,
                version=version,
                raw=f'flywheel_version: "{version}"',
            )
        )
    return tuple(inputs)


def _wrapper_file_tuple(repo_root: Path, wrapper_file: Path | None) -> tuple[Path, ...]:
    if wrapper_file is None:
        wrapper_files = discover_wrapper_files(repo_root)
        if not wrapper_files:
            raise FileNotFoundError(
                "No Flywheel wrapper files found under "
                f"{display_path(WORKFLOWS_DIR / WRAPPER_GLOB)}"
            )
        return wrapper_files

    relative = _repo_relative_path(repo_root, wrapper_file)
    if not _repo_path(repo_root, relative).exists():
        raise FileNotFoundError(f"Flywheel wrapper file not found: {display_path(relative)}")
    return (relative,)


def check_workflow_refs(repo_root: Path, wrapper_file: Path | None = None) -> CheckResult:
    """Validate every local wrapper ref against .flywheel/version."""
    expected = read_version_file(repo_root)
    expected_package = expected.removeprefix("v")
    wrapper_files = _wrapper_file_tuple(repo_root, wrapper_file)

    refs: list[FlywheelRef] = []
    version_inputs: list[FlywheelVersionInput] = []
    for wrapper_file in wrapper_files:
        text = _repo_path(repo_root, wrapper_file).read_text(encoding="utf-8")
        wrapper_refs = find_flywheel_refs(text, wrapper_file)
        if not wrapper_refs:
            raise ValueError(
                "No upstream Flywheel reusable workflow refs found in "
                f"{display_path(wrapper_file)}"
            )
        refs.extend(wrapper_refs)
        version_inputs.extend(find_flywheel_version_inputs(text, wrapper_file))

    mismatches = tuple(ref for ref in refs if ref.ref != expected)
    version_input_mismatches = tuple(vi for vi in version_inputs if vi.version != expected_package)

    # Detect wrappers that have upstream refs but no flywheel_version input.
    wrappers_with_version = {vi.wrapper_file for vi in version_inputs}
    # Action-only files (the consumer materialize caller) pass the version to the
    # action through a dispatch input, so only workflow refs require the input.
    wrappers_with_refs = {ref.wrapper_file for ref in refs if not is_action_ref(ref)}
    missing_version_inputs = tuple(sorted(wrappers_with_refs - wrappers_with_version))

    return CheckResult(
        expected_version=expected,
        wrapper_files=wrapper_files,
        refs=tuple(refs),
        mismatches=mismatches,
        version_inputs=tuple(version_inputs),
        version_input_mismatches=version_input_mismatches,
        missing_version_inputs=missing_version_inputs,
    )


def _tuple_of_version_refs(value: object, field_name: str) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise ValueError(f"Release policy field '{field_name}' must be a list.")
    refs: list[str] = []
    for item in value:
        if not isinstance(item, str):
            raise ValueError(f"Release policy field '{field_name}' must contain strings.")
        refs.append(normalize_version_ref(item))
    return tuple(refs)


def parse_release_policy(data: object) -> ReleasePolicy:
    """Validate and normalize release policy JSON data."""
    if not isinstance(data, dict):
        raise ValueError("Release policy must be a JSON object.")

    required_fields = {
        "latest",
        "minimum_supported",
        "max_minor_lag",
        "blocked_versions",
        "warning_versions",
    }
    missing = sorted(required_fields.difference(data))
    if missing:
        raise ValueError(f"Release policy missing required field(s): {', '.join(missing)}")

    latest = data["latest"]
    minimum_supported = data["minimum_supported"]
    max_minor_lag = data["max_minor_lag"]
    if not isinstance(latest, str):
        raise ValueError("Release policy field 'latest' must be a string.")
    if not isinstance(minimum_supported, str):
        raise ValueError("Release policy field 'minimum_supported' must be a string.")
    if not isinstance(max_minor_lag, int) or max_minor_lag < 0:
        raise ValueError("Release policy field 'max_minor_lag' must be a non-negative integer.")

    return ReleasePolicy(
        latest=normalize_version_ref(latest),
        minimum_supported=normalize_version_ref(minimum_supported),
        max_minor_lag=max_minor_lag,
        blocked_versions=_tuple_of_version_refs(data["blocked_versions"], "blocked_versions"),
        warning_versions=_tuple_of_version_refs(data["warning_versions"], "warning_versions"),
    )


def load_release_policy_file(policy_file: Path, *, repo_root: Path | None = None) -> ReleasePolicy:
    """Load release policy JSON from disk."""
    safe_policy_file = _repo_path(repo_root or Path.cwd(), policy_file)
    if not safe_policy_file.exists():
        raise FileNotFoundError(f"Missing Flywheel release policy file: {policy_file}")
    return parse_release_policy(json.loads(safe_policy_file.read_text(encoding="utf-8")))


def load_packaged_release_policy() -> ReleasePolicy:
    """Load the Flywheel release policy shipped with the installed package."""
    policy_resource = resources.files("methodology_framework").joinpath(
        *PACKAGED_RELEASE_POLICY_RESOURCE
    )
    try:
        payload = policy_resource.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        packaged_path = "/".join(PACKAGED_RELEASE_POLICY_RESOURCE)
        raise FileNotFoundError(
            f"Missing packaged Flywheel release policy: {packaged_path}"
        ) from exc
    return parse_release_policy(json.loads(payload))


def fetch_release_policy(policy_url: str, *, timeout: float = 10.0) -> ReleasePolicy:
    """Fetch release policy JSON from a URL."""
    with urllib.request.urlopen(policy_url, timeout=timeout) as response:
        payload = response.read().decode("utf-8")
    return parse_release_policy(json.loads(payload))


def _fetch_pypi_project_metadata(project_json_url: str, timeout: float) -> Mapping[str, Any]:
    with urllib.request.urlopen(project_json_url, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"Unexpected PyPI JSON payload for {PYPI_PACKAGE_NAME}.")
    return payload


def _latest_stable_version(metadata: Mapping[str, Any]) -> str:
    info = metadata.get("info")
    version = info.get("version") if isinstance(info, Mapping) else None
    if not isinstance(version, str) or not version.strip():
        raise ValueError(f"PyPI metadata for {PYPI_PACKAGE_NAME} has no info.version.")
    return version.strip()


def _wheel_url_for_version(metadata: Mapping[str, Any], version: str) -> str:
    releases = metadata.get("releases")
    candidate = releases.get(version) if isinstance(releases, Mapping) else None
    if not isinstance(candidate, list):
        candidate = metadata.get("urls")
    files: list[Any] = candidate if isinstance(candidate, list) else []
    for entry in files:
        if not isinstance(entry, Mapping) or entry.get("yanked"):
            continue
        if entry.get("packagetype") != "bdist_wheel":
            continue
        url = entry.get("url")
        if isinstance(url, str) and url:
            return url
    raise ValueError(f"No wheel published for {PYPI_PACKAGE_NAME} {version} on PyPI.")


def _read_policy_from_wheel(wheel_url: str, timeout: float) -> ReleasePolicy:
    with urllib.request.urlopen(wheel_url, timeout=timeout) as response:
        wheel_bytes = response.read()
    try:
        with zipfile.ZipFile(io.BytesIO(wheel_bytes)) as archive:
            payload = archive.read(WHEEL_RELEASE_POLICY_PATH).decode("utf-8")
    except KeyError as exc:
        raise ValueError(
            f"Published {PYPI_PACKAGE_NAME} wheel does not contain {WHEEL_RELEASE_POLICY_PATH}."
        ) from exc
    except zipfile.BadZipFile as exc:
        raise ValueError(
            f"Published {PYPI_PACKAGE_NAME} wheel is not a readable zip: {exc}"
        ) from exc
    return parse_release_policy(json.loads(payload))


def fetch_latest_published_release_policy(
    *,
    project_json_url: str = PYPI_PROJECT_JSON_URL,
    timeout: float = 10.0,
) -> LiveReleasePolicy:
    """Read the release policy shipped in the latest stable Flywheel release on PyPI.

    The policy file itself is read from the published wheel rather than synthesized from the
    version string: ``blocked_versions``, ``warning_versions`` and ``max_minor_lag`` only
    exist in the file.
    """
    metadata = _fetch_pypi_project_metadata(project_json_url, timeout)
    version = _latest_stable_version(metadata)
    policy = _read_policy_from_wheel(_wheel_url_for_version(metadata, version), timeout)
    return LiveReleasePolicy(package_version=version, policy=policy)


def format_live_policy_summary(resolution: LiveReleasePolicy) -> str:
    """Format the audit line naming the release whose policy was applied."""
    return (
        "Flywheel release policy resolved live from PyPI: "
        f"{PYPI_PACKAGE_NAME} {resolution.package_version} "
        f"(latest {resolution.policy.latest}, "
        f"minimum supported {resolution.policy.minimum_supported})."
    )


def format_packaged_policy_fallback_warning(reason: str) -> str:
    """Format the loud warning emitted when live policy resolution is unavailable."""
    return (
        "::warning::Flywheel release policy FELL BACK to the packaged copy inside the "
        f"installed {PYPI_PACKAGE_NAME} — live resolution from PyPI failed: {reason}. "
        "The packaged copy ships with the very version being judged, so a raised "
        "minimum_supported or a newly blocked version in a later release is invisible here: "
        "this run may be green against stale policy."
    )


def calculate_minor_lag(current: Version, latest: Version, max_minor_lag: int) -> int:
    """Return a conservative minor-version lag distance."""
    if current >= latest:
        return 0
    if current.major == latest.major:
        return max(0, latest.minor - current.minor)
    if current.major < latest.major:
        return (latest.major - current.major) * (max_minor_lag + 1) + latest.minor
    return 0


def evaluate_version_freshness(
    current_version: str,
    policy: ReleasePolicy,
    *,
    max_minor_lag: int | None = None,
) -> FreshnessResult:
    """Evaluate whether a repo version is allowed by release policy."""
    normalized = normalize_version_ref(current_version)
    current = parse_version_ref(normalized)
    latest = parse_version_ref(policy.latest)
    minimum_supported = parse_version_ref(policy.minimum_supported)
    effective_max_lag = policy.max_minor_lag if max_minor_lag is None else max_minor_lag
    if effective_max_lag < 0:
        raise ValueError("max_minor_lag must be non-negative.")

    failures: list[str] = []
    warnings: list[str] = []
    if normalized in policy.blocked_versions:
        failures.append(f"{normalized} is blocked by Flywheel release policy.")
    if current < minimum_supported:
        failures.append(
            f"{normalized} is below the minimum supported Flywheel version "
            f"{policy.minimum_supported}."
        )

    lag = calculate_minor_lag(current, latest, effective_max_lag)
    if lag > effective_max_lag:
        failures.append(
            f"{normalized} is {lag} minor versions behind {policy.latest}, "
            f"which exceeds the allowed lag of {effective_max_lag}."
        )

    if normalized in policy.warning_versions:
        warnings.append(f"{normalized} is marked as warning-only by Flywheel release policy.")

    return FreshnessResult(
        current_version=normalized,
        policy=policy,
        minor_lag=lag,
        effective_max_minor_lag=effective_max_lag,
        failures=tuple(failures),
        warnings=tuple(warnings),
    )


def format_freshness_failure(result: FreshnessResult) -> str:
    """Format release-policy failure output."""
    lines = [
        "Flywheel version too old",
        "",
        "Current repo version:",
        f"  {result.current_version}",
        "",
        "Latest Flywheel version:",
        f"  {result.policy.latest}",
        "",
        "Minimum supported version:",
        f"  {result.policy.minimum_supported}",
        "",
        "Allowed minor-version lag:",
        f"  {result.effective_max_minor_lag}",
        "",
        f"This repo is {result.minor_lag} minor versions behind.",
    ]
    if result.failures:
        lines.extend(["", "Policy failure(s):"])
        lines.extend(f"  {failure}" for failure in result.failures)
    lines.extend(
        [
            "",
            "Fix:",
            f"  python -m methodology_framework.update_flywheel_workflow_refs --version "
            f"{result.policy.latest}",
        ]
    )
    return "\n".join(lines)


def format_freshness_summary(result: FreshnessResult) -> str:
    """Format a successful freshness summary."""
    return (
        "Flywheel version freshness passed: "
        f"{result.current_version} is within policy "
        f"(latest {result.policy.latest}, max minor lag {result.effective_max_minor_lag})."
    )


def format_mismatch(result: CheckResult) -> str:
    """Format a clear stale-wrapper failure message."""
    lines = [
        "Flywheel wrapper version mismatch",
        "",
        f"{display_path(VERSION_FILE)} says: {result.expected_version}",
    ]
    if result.mismatches:
        lines.extend(["", "But workflow refs use:"])
        for mismatch in result.mismatches:
            lines.append(f"  {display_path(mismatch.wrapper_file)} -> {mismatch.ref}")
    if result.version_input_mismatches:
        expected_package = result.expected_version.removeprefix("v")
        lines.extend(["", f'But flywheel_version inputs should be "{expected_package}":'])
        for vi in result.version_input_mismatches:
            lines.append(f'  {display_path(vi.wrapper_file)} -> flywheel_version: "{vi.version}"')
    if result.missing_version_inputs:
        lines.extend(["", "Wrappers missing required flywheel_version input:"])
        for wrapper in result.missing_version_inputs:
            lines.append(f"  {display_path(wrapper)}")
    lines.extend(
        [
            "",
            "Fix:",
            "  Run the Flywheel workflow ref updater, or update all flywheel wrapper refs "
            f"to {result.expected_version}.",
        ]
    )
    return "\n".join(lines)


def format_check_summary(result: CheckResult) -> str:
    """Format a successful alignment summary."""
    return (
        "Flywheel wrapper refs aligned: "
        f"{len(result.refs)} ref(s) across {len(result.wrapper_files)} wrapper file(s) "
        f"match {result.expected_version}."
    )


def _replace_ref(match: re.Match[str], version: str) -> str:
    return f"invoice-cloud/Flywheel/{match.group('workflow_path')}@{version}"


def _load_packaged_wrapper_template(wrapper_file: Path) -> str | None:
    """Return the packaged template for a known wrapper filename, if one exists."""
    template_resource = resources.files("methodology_framework").joinpath(
        *PACKAGED_WRAPPER_TEMPLATE_RESOURCE,
        wrapper_file.name,
    )
    try:
        return template_resource.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def stamp_workflow_version(text: str, version: str) -> str:
    """Stamp Flywheel reusable workflow refs and package-version inputs in text."""
    package_version = version.removeprefix("v")
    updated = UPSTREAM_REF_RE.sub(lambda match: _replace_ref(match, version), text)
    return FLYWHEEL_VERSION_RE.sub(
        lambda match: f'{match.group("indent")}flywheel_version: "{package_version}"',
        updated,
    )


def stamp_action_version(text: str, version: str) -> str:
    """Stamp Flywheel composite action refs in text."""
    return UPSTREAM_ACTION_REF_RE.sub(
        lambda match: f"invoice-cloud/Flywheel/{match.group('action_path')}@{version}",
        text,
    )


def update_workflow_refs(
    repo_root: Path,
    version: str,
    *,
    dry_run: bool = False,
    allow_missing: bool = False,
) -> UpdateResult:
    """Update .flywheel/version and local wrapper refs to a version."""
    normalized = normalize_version_ref(version)
    wrapper_files = discover_wrapper_files(repo_root)
    if not wrapper_files and not allow_missing:
        raise FileNotFoundError(
            f"No Flywheel wrapper files found under {display_path(WORKFLOWS_DIR / WRAPPER_GLOB)}"
        )

    changed: list[Path] = []
    version_path = _repo_path(repo_root, VERSION_FILE)
    desired_version_text = f"{normalized}\n"
    if (
        not version_path.exists()
        or version_path.read_text(encoding="utf-8") != desired_version_text
    ):
        changed.append(VERSION_FILE)
        if not dry_run:
            version_path.parent.mkdir(parents=True, exist_ok=True)
            version_path.write_text(desired_version_text, encoding="utf-8", newline="\n")

    for wrapper_file in wrapper_files:
        absolute = _repo_path(repo_root, wrapper_file)
        original = absolute.read_text(encoding="utf-8")
        template = _load_packaged_wrapper_template(wrapper_file)
        updated = stamp_workflow_version(template or original, normalized)
        if updated != original:
            changed.append(wrapper_file)
            if not dry_run:
                absolute.write_text(updated, encoding="utf-8", newline="\n")

    return UpdateResult(version=normalized, changed_files=tuple(changed), dry_run=dry_run)
