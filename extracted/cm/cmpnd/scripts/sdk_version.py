"""Bump files, the SDK version of each commit, release tags, and the release's stamp.

A pull request that changes shipped source adds one bump file under
``python-sdk/changes/``, named ``<anything>.major``, ``.minor`` or ``.patch``, whose
first line is the release note. The version is a function of main's first-parent
history (``version_at``): a commit's version is its first parent's, raised once by the
largest bump among the bump files it adds, and a commit that adds none keeps its
parent's version and releases nothing. Counting starts at the nearest ancestor an
``sdk-v*`` tag names or whose committed ``pyproject.toml`` set the number, as every
commit did before bump files.

The release tags each commit that adds bump files ``sdk-v<its version>`` at once, so a
tag records the version, not publication. Publishing then catches PyPI up with the
tags. The committed ``pyproject.toml`` holds ``0.0.0+source``, and only a release's own
build checkout carries the real number. Design:
docs/plans/2026-12-02-sdk-releases-tracked-by-tags.md.

Shipped source is every file in the two published packages and nothing else
(python-sdk/AGENTS.md, "Two packages, one distribution"). That includes package
data such as the skill bundle's Markdown, because the wheel carries it.

Subcommands, run from anywhere in the repo with the standard library and git:

    python3 python-sdk/scripts/sdk_version.py check [--base origin/main]
    python3 python-sdk/scripts/sdk_version.py at COMMIT
    python3 python-sdk/scripts/sdk_version.py tag [--summary FILE]
    python3 python-sdk/scripts/sdk_version.py releases
    python3 python-sdk/scripts/sdk_version.py build OUT
    python3 python-sdk/scripts/sdk_version.py stamp VERSION COMMIT

CI dependency: .github/workflows/ci-sdk.yml (`sdk-lint` runs `check`) and
.github/workflows/release-sdk.yml (`tag`, `releases` and `build`).
docs/self-host-maintainers.md runs `at`. serve/ci/sdk_floor.py imports this file and
calls ``version_at`` and ``added_by``, so the release and serve's floor share one rule.
"""

from __future__ import annotations

import argparse
import dataclasses
import json
import re
import subprocess
import sys
import tempfile
import tomllib
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
SDK = "python-sdk"
CHANGES = f"{SDK}/changes"
# The one file under changes/ that is not a bump file: it explains the convention.
CHANGES_README = f"{CHANGES}/README.md"
KINDS = ("patch", "minor", "major")

# The top-level packages the cmpnd wheel carries. Each is authored at the same
# path under python-sdk/ that it has inside the wheel.
SHIPPED_PACKAGES = ("cmpnd", "cmpnd_ingest")

# Files whose published part reaches users without a package file changing: the
# [project] table names the wheel's dependencies and metadata, and PyPI shows the README.
PYPROJECT = f"{SDK}/pyproject.toml"
README = f"{SDK}/README.md"

SOURCE_VERSION = "0.0.0+source"
TAG_PREFIX = "sdk-v"
PYPI_JSON = "https://pypi.org/pypi/cmpnd/json"
PYPI_VERSION_JSON = "https://pypi.org/pypi/cmpnd/{version}/json"
COMMIT_URL = "https://github.com/cmpnd-ai/cmpnd-platform/commit/{commit}"
COMMIT_LABEL = "Source Commit"
_PLAIN_RELEASE = re.compile(r"(\d+)\.(\d+)\.(\d+)")
# The [project] version line as the committed pyproject.toml wrote it before releases
# chose the number. Read from first-parent history: such a commit's version is its line.
_VERSION_LINE_ADDED = re.compile(r'^\+version = "(\d+\.\d+\.\d+)"$')
# The identity an annotated release tag carries. GitHub Actions pushes it.
TAGGER = ("github-actions[bot]", "41898282+github-actions[bot]@users.noreply.github.com")

FetchJson = Callable[[str], "dict[str, Any] | None"]
Run = Callable[[list[str]], None]

# Release notes group the bump files by kind, the largest first.
_NOTE_HEADINGS = {"major": "Major changes", "minor": "Minor changes", "patch": "Fixes"}


class ReleaseError(Exception):
    """A state the release must not proceed from, with the reason a person acts on."""


# --- PyPI --------------------------------------------------------------------


def fetch_json(url: str) -> dict[str, Any] | None:
    """PyPI's JSON for a URL, or None when PyPI answers 404.

    Anything else raises, because a check that cannot see PyPI has verified nothing.
    """
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return None
        raise


def release_tuple(version: str) -> tuple[int, int, int]:
    match = _PLAIN_RELEASE.fullmatch(version)
    if match is None:
        raise ReleaseError(f"cmpnd {version} is not a plain X.Y.Z release")
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def is_plain_release(version: str) -> bool:
    return _PLAIN_RELEASE.fullmatch(version) is not None


def published(version: str, fetch: FetchJson) -> bool:
    return fetch(PYPI_VERSION_JSON.format(version=version)) is not None


def pypi_releases(fetch: FetchJson) -> list[str]:
    """Every plain X.Y.Z release PyPI lists for cmpnd, ascending."""
    data = fetch(PYPI_JSON)
    if data is None:
        raise ReleaseError("PyPI has no cmpnd project")
    return sorted((v for v in data["releases"] if is_plain_release(v)), key=release_tuple)


# --- git ---------------------------------------------------------------------


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def git_paths(repo: Path, command: str, *args: str) -> list[str]:
    """Paths from a git command run with -z, so a name with spaces stays one path."""
    return [name for name in git(repo, command, "-z", *args).split("\0") if name]


def is_ancestor(repo: Path, commit: str, descendant: str) -> bool:
    result = subprocess.run(["git", "merge-base", "--is-ancestor", commit, descendant], cwd=repo, check=False)
    if result.returncode not in (0, 1):
        raise ReleaseError(f"git cannot compare {commit} with {descendant}; is the history complete?")
    return result.returncode == 0


def file_at(repo: Path, commit: str, path: str) -> str | None:
    result = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=repo, check=False, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def _published_project(pyproject: str) -> dict[str, Any]:
    """The [project] table without its version, which a release stamps and nothing reviews."""
    project = dict(tomllib.loads(pyproject).get("project", {}))
    project.pop("version", None)
    return project


def metadata_changes(repo: Path, since: str, until: str = "HEAD") -> list[str]:
    """Published metadata that differs between two commits.

    A dependency or README change ships in the next wheel as surely as a package file
    does, though no file under cmpnd/ or cmpnd_ingest/ moves. Tool settings elsewhere in
    pyproject.toml ship nothing, and neither does the version line, which the release
    writes.
    """
    changes: list[str] = []
    before, after = file_at(repo, since, PYPROJECT), file_at(repo, until, PYPROJECT)
    if before is not None and after is not None and _published_project(before) != _published_project(after):
        changes.append(f"{PYPROJECT} [project]")
    if file_at(repo, since, README) != file_at(repo, until, README):
        changes.append(README)
    return changes


def shipped_changes(repo: Path, since: str, until: str = "HEAD") -> list[str]:
    """Shipped source and published metadata that differ between two commits."""
    packages = [f"{SDK}/{package}" for package in SHIPPED_PACKAGES]
    changed = git_paths(repo, "diff", "--name-only", "--no-renames", since, until, "--", *packages)
    return changed + metadata_changes(repo, since, until)


def bump_kind(path: str) -> str | None:
    suffix = path.rsplit(".", 1)[-1] if "." in Path(path).name else ""
    return suffix if suffix in KINDS else None


def added_bumps(repo: Path, since: str, until: str = "HEAD") -> list[str]:
    """Bump files added between two commits.

    ``--no-renames`` reports a renamed file as an add, so a rename to another kind
    counts as the new kind.
    """
    names = git_paths(repo, "diff", "--name-only", "--no-renames", "--diff-filter=A", since, until, "--", CHANGES)
    return sorted(name for name in names if bump_kind(name))


def first_line(repo: Path, path: str) -> str:
    lines = (repo / path).read_text().splitlines()
    return lines[0].strip() if lines else ""


def is_shipped(path: str) -> bool:
    return path.startswith(tuple(f"{SDK}/{package}/" for package in SHIPPED_PACKAGES))


# --- release tags --------------------------------------------------------------


def tag_name(version: str) -> str:
    return f"{TAG_PREFIX}{version}"


def release_tags(repo: Path) -> dict[str, str]:
    """Each ``sdk-vX.Y.Z`` tag in this clone, as version -> the commit it names."""
    lines = git(
        repo, "for-each-ref", "--format=%(refname:strip=2) %(objectname) %(*objectname)", f"refs/tags/{TAG_PREFIX}*"
    )
    found: dict[str, str] = {}
    for line in lines.splitlines():
        name, target, peeled = (line.split(" ") + [""])[:3]
        version = name.removeprefix(TAG_PREFIX)
        if is_plain_release(version):
            # An annotated tag peels to its commit; a lightweight tag names it directly.
            found[version] = peeled or target
    return found


def create_tag(repo: Path, version: str, commit: str) -> str:
    name, email = TAGGER
    git(
        repo,
        "-c",
        f"user.name={name}",
        "-c",
        f"user.email={email}",
        "tag",
        "--annotate",
        "--message",
        f"cmpnd {version}",
        tag_name(version),
        commit,
    )
    return tag_name(version)


# --- check: a pull request names its own bump ---------------------------------


def check_pull_request(repo: Path, base: str) -> list[str]:
    """Problems with this change's bump files, empty when it may merge.

    The diff runs from the merge base with ``base``, so it holds this change alone.
    A bump file another change merged earlier never stands in for this one's.
    """
    problems: list[str] = []
    for name in git_paths(repo, "ls-files", "--", CHANGES):
        if name == CHANGES_README:
            continue
        if not bump_kind(name):
            problems.append(f"{name}: a bump file ends in .major, .minor or .patch")
        elif not first_line(repo, name):
            problems.append(f"{name}: a bump file's first line is its release note, and this one is empty")
    fork = git(repo, "merge-base", base, "HEAD").strip()
    changed = git_paths(repo, "diff", "--name-only", "--no-renames", fork, "HEAD")
    shipped = [name for name in changed if is_shipped(name)] + metadata_changes(repo, fork)
    if shipped and not added_bumps(repo, fork):
        shown = ", ".join(shipped[:3]) + (f" and {len(shipped) - 3} more" if len(shipped) > 3 else "")
        problems.append(
            f"this change edits shipped source or metadata ({shown}) and adds no bump file. Add "
            f"{CHANGES}/<name>.patch, .minor or .major, with one line that describes the change for "
            "the release notes. A .major file marks a break users must act on. The release chooses "
            "the version number."
        )
    return problems


# --- stamp: the release's own checkout ----------------------------------------


def stamp(pyproject: str, version: str, commit: str) -> str:
    """pyproject.toml with the release version and its source commit written in."""
    if _PLAIN_RELEASE.fullmatch(version) is None or release_tuple(version) == (0, 0, 0):
        raise ReleaseError(f"{version!r} is not a plain X.Y.Z release above 0.0.0")
    if re.fullmatch(r"[0-9a-f]{40}", commit) is None:
        raise ReleaseError(f"{commit!r} is not a full commit sha")
    source_line = f'version = "{SOURCE_VERSION}"\n'
    if pyproject.count(source_line) != 1 or pyproject.count("[project.urls]\n") != 1:
        raise ReleaseError(f"pyproject.toml must hold one {source_line.strip()!r} line and one [project.urls] table")
    url_line = f'"{COMMIT_LABEL}" = "{COMMIT_URL.format(commit=commit)}"\n'
    return pyproject.replace(source_line, f'version = "{version}"\n').replace(
        "[project.urls]\n", f"[project.urls]\n{url_line}"
    )


# --- the version of a commit ---------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Step:
    """A first-parent commit whose version the history fixes: the genesis, or a commit
    that adds bump files and so raises the version."""

    commit: str
    version: str
    # The bump files this commit adds relative to its first parent; empty for a genesis.
    bumps: tuple[str, ...] = ()


def next_version(current: str, kinds: list[str]) -> str | None:
    """``current`` raised once by the largest of ``kinds``, or None for no kinds."""
    if not kinds:
        return None
    major, minor, patch = release_tuple(current)
    if "major" in kinds:
        return f"{major + 1}.0.0"
    if "minor" in kinds:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def _committed_versions(repo: Path, revisions: str) -> list[tuple[str, str]]:
    """Each first-parent commit in ``revisions`` that set pyproject.toml's version line
    to a plain number, oldest first, with that number."""
    log = git(repo, "log", "--first-parent", "--reverse", "-p", "--format=COMMIT %H", revisions, "--", PYPROJECT)
    found: list[tuple[str, str]] = []
    commit = ""
    for line in log.splitlines():
        if line.startswith("COMMIT "):
            commit = line.removeprefix("COMMIT ")
        elif match := _VERSION_LINE_ADDED.match(line):
            found.append((commit, match.group(1)))
    return found


def genesis(repo: Path, head: str = "HEAD", *, use_tags: bool = True) -> Step:
    """The nearest first-parent ancestor of ``head`` (``head`` included) whose version
    needs no counting: one whose committed pyproject.toml set a plain version, as every
    commit did before bump files, or, with ``use_tags``, one an ``sdk-v*`` tag names.

    A tag is only a cache of the rule, which ``tag_history`` holds it to.
    """
    chain = git(repo, "rev-list", "--first-parent", head).split()
    position = {commit: index for index, commit in enumerate(chain)}
    tagged: dict[str, str] = {}
    for version, commit in release_tags(repo).items() if use_tags else ():
        if commit in position and (commit not in tagged or release_tuple(version) > release_tuple(tagged[commit])):
            tagged[commit] = version
    nearest = min(tagged, key=position.__getitem__, default=None)
    # A version line set after the nearest tag is nearer still.
    revisions = f"{nearest}..{head}" if nearest else head
    if committed := _committed_versions(repo, revisions):
        return Step(*committed[-1])
    if nearest is None:
        raise ReleaseError(f"no committed version and no {TAG_PREFIX}* tag lies below {head}; fetch the history")
    return Step(nearest, tagged[nearest])


def _bump_commits(repo: Path, revisions: str) -> list[tuple[str, list[str]]]:
    """Each first-parent commit in ``revisions`` that adds bump files relative to its
    first parent, oldest first, with those files.

    ``--no-renames`` reports a renamed file as an add, so a rename to another kind counts
    as the new kind.
    """
    out = git(
        repo,
        "log",
        "-z",
        "--first-parent",
        "--diff-merges=first-parent",
        "--reverse",
        "--no-renames",
        "--diff-filter=A",
        "--name-only",
        "--format=COMMIT %H",
        revisions,
        "--",
        CHANGES,
    )
    # -z ends each commit header and each path with NUL; a path follows its header
    # after a newline.
    found: list[tuple[str, list[str]]] = []
    for token in out.split("\0"):
        token = token.lstrip("\n")
        if token.startswith("COMMIT "):
            found.append((token.removeprefix("COMMIT "), []))
        elif token and bump_kind(token) and found:
            found[-1][1].append(token)
    return [(commit, sorted(names)) for commit, names in found if names]


def history(repo: Path, head: str = "HEAD", *, use_tags: bool = True) -> list[Step]:
    """The genesis below ``head``, then each first-parent commit up to ``head`` that adds
    bump files, with the version it raises to.

    A commit's version is its first parent's, raised once by the largest bump among the
    bump files it adds. A commit that adds none keeps its parent's version. The rule
    steps one commit at a time, so every genesis below a commit gives that commit the
    same version, and a missing or late tag changes no answer. Nothing here reads PyPI.
    """
    start = genesis(repo, head, use_tags=use_tags)
    steps = [start]
    for commit, bumps in _bump_commits(repo, f"{start.commit}..{head}"):
        version = next_version(steps[-1].version, [kind for name in bumps if (kind := bump_kind(name))])
        assert version is not None
        steps.append(Step(commit, version, tuple(bumps)))
    return steps


def version_at(repo: Path, commit: str = "HEAD") -> str:
    """The SDK version of ``commit``: what the release publishes from it when it adds a
    bump file, and otherwise the version of the release it ships unchanged."""
    return history(repo, commit)[-1].version


def adds_bumps(repo: Path, commit: str) -> list[str]:
    """The bump files ``commit`` adds relative to its first parent."""
    parent = _first_parent(repo, commit)
    return added_bumps(repo, parent, commit) if parent else []


def added_by(repo: Path, path: str, head: str = "HEAD") -> str | None:
    """The newest first-parent commit up to ``head`` that adds ``path``, or None."""
    out = git(
        repo,
        "log",
        "-n1",
        "--first-parent",
        "--diff-merges=first-parent",
        "--no-renames",
        "--diff-filter=A",
        "--name-only",
        "--format=%H",
        head,
        "--",
        path,
    )
    # The header line, then the path, which --name-only keeps from growing into a patch.
    return out.split("\n", 1)[0].strip() or None


def _first_parent(repo: Path, commit: str) -> str | None:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{commit}^1"],
        cwd=repo,
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else None


# --- tag: the version job ------------------------------------------------------


def tag_history(repo: Path, head: str = "HEAD") -> list[str]:
    """Tag, in this clone, every commit up to ``head`` that adds bump files and lacks
    its ``sdk-v*`` tag. Returns the tags created, for ``push_tags``.

    It counts from the last committed version, ignoring tags, and holds every tag on
    the way to the rule: a tag is only a cache of it. A tag that disagrees fails, naming
    the tag, because readers that start from it would count from a wrong version.
    """
    steps = history(repo, head, use_tags=False)
    # Every first-parent commit from the genesis to head, with its version.
    chain = git(repo, "rev-list", "--first-parent", "--reverse", f"{steps[0].commit}..{head}").split()
    raises = {step.commit: step.version for step in steps}
    version_of = {steps[0].commit: steps[0].version}
    current = steps[0].version
    for commit in chain:
        current = raises.get(commit, current)
        version_of[commit] = current
    tags = release_tags(repo)
    wrong = [
        f"{tag_name(version)} on {commit}, whose version is {version_of[commit]}"
        for version, commit in tags.items()
        if commit in version_of and version != version_of[commit]
    ]
    wrong += [
        f"{tag_name(step.version)} on {tags[step.version]}, though {step.commit} raises to it"
        for step in steps[1:]
        if tags.get(step.version, step.commit) != step.commit
    ]
    if wrong:
        raise ReleaseError(
            f"tags disagree with the version rule: {'; '.join(wrong)}. A tag moved or was pushed by hand; "
            "the tag ruleset should prevent both."
        )
    created: list[str] = []
    for step in steps[1:]:
        if step.version not in tags:
            created.append(create_tag(repo, step.version, step.commit))
    return created


def remote_tags(repo: Path) -> dict[str, str]:
    """Each ``sdk-v*`` tag on origin, as tag name -> the commit it names."""
    found: dict[str, str] = {}
    for line in git(repo, "ls-remote", "--tags", "origin", f"refs/tags/{TAG_PREFIX}*").splitlines():
        sha, ref = line.split("\t")
        name = ref.removeprefix("refs/tags/")
        if name.endswith("^{}"):
            found[name.removesuffix("^{}")] = sha
        else:
            found.setdefault(name, sha)
    return found


def push_tags(repo: Path, names: list[str]) -> None:
    """Push ``names`` to origin, idempotently.

    Two version jobs may tag the same commit at once, each with its own annotated tag
    object, so the second push is refused. A refusal is fine when origin's tag names the
    same commit, and fails naming the tag otherwise.
    """
    if not names:
        return
    pushed = subprocess.run(
        ["git", "push", "origin", *(f"refs/tags/{name}" for name in names)],
        cwd=repo,
        check=False,
        capture_output=True,
        text=True,
    )
    local = {tag_name(version): commit for version, commit in release_tags(repo).items()}
    remote = remote_tags(repo)
    wrong = [name for name in names if remote.get(name) != local[name]]
    if wrong:
        raise ReleaseError(
            f"origin's {', '.join(wrong)} name other commits than this clone's, or the push failed: "
            f"{pushed.stderr.strip()}"
        )


def check_head(repo: Path, head: str = "HEAD") -> None:
    """Fail when ``head`` changes shipped source or published metadata relative to its
    first parent and adds no bump file. The pull request check stops that, so it means a
    change reached main around the check; its source ships with the next bump."""
    parent = _first_parent(repo, head)
    if parent is None or adds_bumps(repo, head):
        return
    if changed := shipped_changes(repo, parent, head):
        raise ReleaseError(
            f"{head} changes shipped source or metadata ({', '.join(changed[:5])}) and adds no bump file "
            f"under {CHANGES}/. It ships with the next release that a bump file raises; add one in a pull "
            "request to release it now."
        )


# --- the GitHub Release of each tag ---------------------------------------------


def release_notes(bumps: list[str], notes: list[str]) -> str:
    """The GitHub Release body: each bump file's note, grouped by kind, largest first."""
    lines: list[str] = []
    for kind in reversed(KINDS):
        picked = [note for name, note in zip(bumps, notes, strict=True) if bump_kind(name) == kind]
        if picked:
            lines += [f"### {_NOTE_HEADINGS[kind]}", "", *(f"- {note}" for note in picked), ""]
    return "\n".join(lines)


def notes_at(repo: Path, commit: str) -> str:
    """The release notes of the version ``commit`` raises to: the first line of each
    bump file it adds, read at ``commit``. Empty for a commit that adds none."""
    bumps = adds_bumps(repo, commit)
    notes = [((file_at(repo, commit, name) or "").splitlines() or [""])[0].strip() for name in bumps]
    return release_notes(bumps, notes)


def missing_releases(repo: Path, existing: set[str], head: str = "HEAD", recent: int = 20) -> list[tuple[str, str]]:
    """Each of the ``recent`` highest tags reachable from ``head`` that has notes and no
    GitHub Release in ``existing``, oldest first, with its notes.

    A tag from before bump files has no notes and gets no Release.
    """
    tags = release_tags(repo)
    newest = sorted(tags, key=release_tuple, reverse=True)
    reachable = [version for version in newest if is_ancestor(repo, tags[version], head)][:recent]
    missing: list[tuple[str, str]] = []
    for version in reversed(reachable):
        if tag_name(version) in existing:
            continue
        if notes := notes_at(repo, tags[version]):
            missing.append((version, notes))
    return missing


def run_command(argv: list[str]) -> None:
    subprocess.run(argv, cwd=REPO, check=True)


def github_releases() -> set[str]:
    """The tag of each GitHub Release, newest first, as far back as ``missing_releases`` looks."""
    out = subprocess.run(
        ["gh", "release", "list", "--limit", "100", "--json", "tagName", "--jq", ".[].tagName"],
        cwd=REPO,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return set(out.split())


def publish_releases(repo: Path, existing: set[str], run: Run = run_command, head: str = "HEAD") -> list[str]:
    """Create the GitHub Release of each recent tag that lacks one. Returns their tags."""
    created: list[str] = []
    for version, notes in missing_releases(repo, existing, head):
        tag = tag_name(version)
        with tempfile.NamedTemporaryFile("w", suffix=".md") as handle:
            handle.write(notes)
            handle.flush()
            try:
                run(
                    [
                        "gh",
                        "release",
                        "create",
                        tag,
                        "--verify-tag",
                        "--title",
                        f"cmpnd {version}",
                        "--notes-file",
                        handle.name,
                    ]
                )
            except subprocess.CalledProcessError:
                # Another run may have published the release since we listed it.
                run(["gh", "release", "view", tag, "--json", "tagName"])
                continue
        created.append(tag)
    return created


# --- publish: catch PyPI up with the tags ---------------------------------------


def unpublished(repo: Path, releases: list[str], head: str = "HEAD") -> list[str]:
    """Each version a tag reachable from ``head`` names above PyPI's newest release,
    oldest first.

    Only versions above the newest count, so the catch-up never republishes an older
    one, such as a release deleted from PyPI.
    """
    newest = max((release_tuple(version) for version in releases), default=(0, 0, 0))
    tags = release_tags(repo)
    above = sorted((version for version in tags if release_tuple(version) > newest), key=release_tuple)
    return [version for version in above if is_ancestor(repo, tags[version], head)]


Build = Callable[[Path, Path], None]


def uv_build(sdk: Path, out: Path) -> None:
    subprocess.run(["uv", "build", "--out-dir", str(out)], cwd=sdk, check=True)


def build_unpublished(
    repo: Path, out: Path, releases: list[str], build: Build = uv_build, head: str = "HEAD"
) -> list[str]:
    """Build each unpublished version from its tagged commit into ``out/<version>/``,
    oldest first, and return the versions.

    Each build checks its commit out in a worktree and stamps that checkout's
    pyproject.toml, so the committed tree stays unstamped.
    """
    out = out.resolve()
    versions = unpublished(repo, releases, head)
    tags = release_tags(repo)
    for version in versions:
        with tempfile.TemporaryDirectory() as scratch:
            tree = Path(scratch) / "tree"
            git(repo, "worktree", "add", "--quiet", "--detach", str(tree), tags[version])
            try:
                pyproject = tree / SDK / "pyproject.toml"
                pyproject.write_text(stamp(pyproject.read_text(), version, tags[version]))
                build(tree / SDK, out / version)
            finally:
                git(repo, "worktree", "remove", "--force", str(tree))
    return versions


# --- command line --------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n", 1)[0])
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="a change to shipped source adds a bump file")
    check.add_argument("--base", default="origin/main", help="the commit this change merges into")
    tag = commands.add_parser("tag", help="tag and push every untagged commit up to HEAD that adds bump files")
    tag.add_argument("--summary", type=Path, help="append what was tagged as Markdown to this file")
    commands.add_parser("releases", help="create the GitHub Release of each recent tag that lacks one")
    build = commands.add_parser("build", help="build each tagged version above PyPI's newest release")
    build.add_argument("out", type=Path, help="write each version's sdist and wheel to OUT/<version>/")
    stamp_command = commands.add_parser("stamp", help="write the version and source commit into pyproject.toml")
    stamp_command.add_argument("version")
    stamp_command.add_argument("commit")
    at = commands.add_parser("at", help="the SDK version of COMMIT")
    at.add_argument("commit")
    args = parser.parse_args(argv)

    def log(line: str) -> None:
        print(line, file=sys.stderr)

    try:
        if args.command == "check":
            problems = check_pull_request(REPO, args.base)
            for problem in problems:
                print(problem, file=sys.stderr)
            if not problems:
                print("bump files are in order")
            return 1 if problems else 0
        if args.command == "tag":
            created = tag_history(REPO)
            push_tags(REPO, created)
            version = version_at(REPO)
            log(f"HEAD's version is {version}; pushed {', '.join(created) or 'no tag'}")
            if args.summary:
                with args.summary.open("a") as handle:
                    handle.write(f"## cmpnd {version}\n\nPushed: {', '.join(created) or 'nothing'}\n")
            # Checked last, so the tags of earlier commits reach origin either way.
            check_head(REPO)
            return 0
        if args.command == "releases":
            created = publish_releases(REPO, github_releases())
            print(f"created {', '.join(created) or 'no GitHub Release'}")
            return 0
        if args.command == "build":
            versions = build_unpublished(REPO, args.out, pypi_releases(fetch_json), build=uv_build)
            log(f"built {', '.join(versions) or 'nothing'}")
            print(f"versions={json.dumps(versions)}")
            return 0
        if args.command == "stamp":
            pyproject = REPO / SDK / "pyproject.toml"
            pyproject.write_text(stamp(pyproject.read_text(), args.version, args.commit))
            print(f"stamped {pyproject} with cmpnd {args.version} from {args.commit}")
            return 0
        print(version_at(REPO, args.commit))
        return 0
    except ReleaseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
