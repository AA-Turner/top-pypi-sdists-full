"""Materialize the Flywheel skeleton into a target repo directory.

Usage::

    python -m methodology_framework.materialize_flywheel_skeleton \
        --repo-root /path/to/repo \
        --flywheel-version v0.4.16 \
        --flywheel-package-version 0.4.16 \
        --repo owner/repo \
        --project-key PROJ \
        --playbook-id proj-router \
        --req-doc-path docs/requirements.md \
        --story-path-pattern "docs/stories/{phase1,phase2}/" \
        --config-doc-path .flywheel/playbook-bindings.yml \
        --mode direct

Rendering a seed-once (Class B) file instead of the managed skeleton::

    python -m methodology_framework.materialize_flywheel_skeleton \
        --render-seed loop-smoke \
        --seed-out docs/stories/epic0-bootstrap/loop-smoke-runway.md \
        --repo owner/repo \
        --project-key PROJ \
        --playbook-id proj-router

Seed rendering is deliberately dumb: template in, binding values in, one file out.
It never reads or writes the skeleton manifest, so seeded files stay product-owned.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from methodology_framework.build_playbook import (
    BindingConfigError,
    extract_test_story_config,
    find_unreplaced,
    substitute,
)
from methodology_framework.flywheel_skeleton import (
    BINARY_DESTINATIONS,
    CONSUMER_WORKFLOW_DESTINATIONS,
    MANIFEST_PATH,
    SEED_TEMPLATE_MAP,
    STORY_PR_SUITE_PATH,
    STORY_PR_SUITE_TEMPLATE,
    TEMPLATE_MAP,
    WRAPPER_DESTINATIONS,
    build_manifest,
)
from methodology_framework.flywheel_workflow_refs import (
    VERSION_FILE,
    normalize_version_ref,
    parse_version_ref,
    stamp_action_version,
    stamp_workflow_version,
)
from methodology_framework.pr_suite_selector import STORY_PR_TEST_SUITE_CHECK_NAME
from methodology_framework.router_skill import render_router_skill, write_router_skill

MATERIALIZER_VERSION = "0.4.0"

logger = logging.getLogger(__name__)

PLAYBOOK_BINDINGS_KEY = "playbook_bindings"
AGENT_COMMIT_IDENTITIES_KEY = "AGENT_COMMIT_IDENTITIES"
# Loop constants, not adopter data: the closer, the writeback merge and metrics read them.
DEFAULT_AGENT_COMMIT_IDENTITIES: tuple[str, ...] = (
    "devin-ai-integration\\[bot\\]",
    "flywheel-loop\\[bot\\]",
)
PLAYBOOK_BINDINGS_HEADER = (
    "# Flywheel materializes the `playbook_bindings` block; "
    "keys outside `playbook_bindings` are yours and survive every materialize; "
    "comments do not.\n"
)

_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")

ROOT_GITATTRIBUTES = ".gitattributes"
ROUTER_BODY_SOURCE = ("playbooks", "router-base.body.md")
ROOT_GITATTRIBUTES_SOURCE: tuple[str, ...] = ("templates", "repo", ".gitattributes")


def _load_prior_manifest_files(manifest_path: Path) -> tuple[list[str], str | None]:
    """Read the prior skeleton manifest's ``files`` list from *manifest_path*.

    Returns a ``(files, warning)`` pair. ``files`` is the list of paths the prior
    materialization recorded, or ``[]`` when the manifest is missing or invalid.
    ``warning`` is a human-readable message naming the manifest path when it exists
    but is unreadable / not valid JSON / structurally wrong, else ``None``.

    A missing manifest is not an error (first materialization) — no warning is
    emitted and no deletion should be attempted by the caller.
    """
    if not manifest_path.exists():
        return [], None

    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        return [], f"WARNING: could not read prior manifest {manifest_path}: {exc}"

    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        return [], (
            f"WARNING: prior manifest {manifest_path} has no valid 'files' list; "
            "skipping orphan deletion"
        )

    return [str(f) for f in data["files"]], None


def _safe_skeleton_path(root: Path, rel: str) -> Path:
    """Return ``root / rel`` after proving *rel* stays strictly inside *root*.

    Manifest entries are data read back from the target repo, so a corrupt or
    hostile manifest must never widen the materializer's deletion reach: an
    absolute ``rel`` replaces ``root`` in pathlib and ``..`` segments escape it.
    Rejects empty entries, absolute entries, entries containing a ``..``
    segment, and any entry whose resolved form is not strictly inside the
    resolved *root*. Raises ``ValueError`` naming the offending entry.
    """
    if not rel.strip():
        raise ValueError("unsafe skeleton manifest path entry: empty path")

    candidate = Path(rel)
    if candidate.is_absolute() or rel.startswith(("/", "\\")):
        raise ValueError(f"unsafe skeleton manifest path entry (absolute path): {rel!r}")
    if ".." in candidate.parts:
        raise ValueError(f"unsafe skeleton manifest path entry ('..' segment): {rel!r}")

    root_resolved = root.resolve(strict=False)
    resolved = (root_resolved / candidate).resolve(strict=False)
    if resolved == root_resolved or not resolved.is_relative_to(root_resolved):
        raise ValueError(
            f"unsafe skeleton manifest path entry (outside repo root {root_resolved}): "
            f"{rel!r} resolves to {resolved}"
        )

    return root / candidate


def _remove_empty_parents(root: Path, path: Path) -> None:
    """Remove directories above *path* that its deletion left empty, up to *root*."""
    parent = path.parent
    while parent != root and root in parent.parents and not any(parent.iterdir()):
        parent.rmdir()
        parent = parent.parent


def _validate_package_version(version: str) -> str:
    """Validate a Python package version string (semver without v prefix)."""
    stripped = version.strip()
    if not _SEMVER_RE.fullmatch(stripped):
        raise ValueError(
            f"Invalid Flywheel package version '{version}'. Expected a semver string like 0.4.16."
        )
    return stripped


def _check_version_regression(
    root: Path,
    normalized_version: str,
    *,
    allow_rollback: bool = False,
) -> None:
    """Refuse downgrades or an unparseable existing version pin."""
    if allow_rollback:
        return

    version_path = (root / VERSION_FILE).resolve(strict=False)
    if not version_path.exists():
        return

    raw_contents = version_path.read_text(encoding="utf-8")
    existing_ref = raw_contents.strip()
    try:
        existing_version = parse_version_ref(existing_ref)
    except ValueError as exc:
        raise ValueError(
            f"Refusing to materialize: version file {version_path} contains "
            f"unparseable contents {raw_contents!r} (stripped: {existing_ref!r}); "
            "use --allow-rollback to proceed deliberately."
        ) from exc

    target_version = parse_version_ref(normalized_version)
    if target_version < existing_version:
        raise ValueError(
            f"Refusing to materialize target version {normalized_version}: existing "
            f"version {existing_ref} in {version_path} is newer; use --allow-rollback "
            "to permit a deliberate rollback."
        )


def _read_template(resource_parts: tuple[str, ...]) -> str:
    """Read a packaged template file via importlib.resources."""
    ref = resources.files("methodology_framework").joinpath(*resource_parts)
    return ref.read_text(encoding="utf-8")


def _read_template_bytes(resource_parts: tuple[str, ...]) -> bytes:
    """Read a packaged binary template file via importlib.resources."""
    ref = resources.files("methodology_framework").joinpath(*resource_parts)
    return ref.read_bytes()


def _check_unmanaged_root_gitattributes(root: Path, prior_files: list[str]) -> None:
    """Refuse to overwrite a root ``.gitattributes`` the skeleton does not own.

    Raises ``ValueError`` when the destination exists, is absent from *prior_files*
    (so no prior materialization put it there) and differs from the packaged
    template. A byte-identical file, or one the prior manifest already tracks, is
    the skeleton's to rewrite.
    """
    dest = root / ROOT_GITATTRIBUTES
    if not dest.exists() or ROOT_GITATTRIBUTES in prior_files:
        return

    if dest.read_text(encoding="utf-8") == _read_template(ROOT_GITATTRIBUTES_SOURCE):
        return

    raise ValueError(
        f"Refusing to overwrite existing unmanaged {ROOT_GITATTRIBUTES} at {dest}: the "
        f"root {ROOT_GITATTRIBUTES} is skeleton-owned and carries line-ending "
        "normalization only. Move repo-specific attributes into a subdirectory "
        f"{ROOT_GITATTRIBUTES} beside the files they govern, then materialize again."
    )


def _seed_bindings(
    *,
    repo: str,
    project_key: str,
    playbook_id: str,
    req_doc_path: str | None,
    story_path_pattern: str | None,
    config_doc_path: str | None,
) -> dict[str, str]:
    """Build the substitution bindings for seed templates.

    ``REPO_NAME`` is derived from *repo*'s basename: it is the repo-name routing
    label and the human-readable name the seeds title themselves with.
    """
    bindings = {
        "REPO": repo,
        "REPO_NAME": repo.rstrip("/").split("/")[-1],
        "PROJECT_KEY": project_key,
        "PLAYBOOK_ID": playbook_id,
    }
    optional = {
        "REQ_DOC_PATH": req_doc_path,
        "STORY_PATH_PATTERN": story_path_pattern,
        "CONFIG_DOC_PATH": config_doc_path,
    }
    bindings.update({key: value for key, value in optional.items() if value})
    return bindings


def render_seed(
    *,
    template: str,
    out_path: Path,
    repo: str,
    project_key: str,
    playbook_id: str,
    req_doc_path: str | None = None,
    story_path_pattern: str | None = None,
    config_doc_path: str | None = None,
) -> str:
    """Render the seed-once (Class B) *template* to *out_path* and return its content.

    Class B files are seeded once at repo creation and owned by the product team
    afterwards, so this path touches neither ``SKELETON_INVENTORY`` nor the
    manifest. Raises ``ValueError`` for an unknown template name, an existing
    destination (seeding twice would overwrite product-owned content), or any
    binding token left unsubstituted.
    """
    try:
        resource_parts = SEED_TEMPLATE_MAP[template]
    except KeyError:
        known = ", ".join(sorted(SEED_TEMPLATE_MAP))
        raise ValueError(
            f"Unknown seed template '{template}'. Known templates: {known}."
        ) from None

    if out_path.exists():
        raise ValueError(
            f"Refusing to overwrite existing seed destination {out_path}: seed-once files "
            "are product-owned after creation."
        )

    content = substitute(
        _read_template(resource_parts),
        _seed_bindings(
            repo=repo,
            project_key=project_key,
            playbook_id=playbook_id,
            req_doc_path=req_doc_path,
            story_path_pattern=story_path_pattern,
            config_doc_path=config_doc_path,
        ),
    )
    unreplaced = find_unreplaced(content)
    if unreplaced:
        raise ValueError(
            f"Unreplaced binding token(s) in seed template '{template}': "
            f"{', '.join(sorted(set(unreplaced)))}"
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8", newline="\n")
    return content


CLAUDE_MD = "CLAUDE.md"
SESSION_CONTRACT_IMPORT = "@.flywheel/session-contract.md"


def ensure_claude_md_import(root: Path, *, repo: str | None = None) -> bool:
    """Ensure ``root/CLAUDE.md`` carries the session-contract import line.

    ``CLAUDE.md`` is adopter-owned and never manifest-tracked: the only edit is
    one insertion of ``@.flywheel/session-contract.md`` directly under the H1
    (or first, when there is no H1), preserving the file's line endings. A file
    that already carries the line is left byte-identical. A missing file is
    created with only an H1 naming *repo*'s basename (``root``'s name when
    *repo* is omitted) and the import line. Returns ``True`` when it wrote.
    """
    path = root / CLAUDE_MD
    if not path.exists():
        name = (repo or root.name).rstrip("/").split("/")[-1]
        path.write_text(
            f"# Agent context for {name}\n\n{SESSION_CONTRACT_IMPORT}\n",
            encoding="utf-8",
            newline="\n",
        )
        return True

    with path.open(encoding="utf-8", newline="") as handle:
        text = handle.read()
    lines = text.splitlines(keepends=True)
    if any(line.strip() == SESSION_CONTRACT_IMPORT for line in lines):
        return False

    newline = "\n"
    if lines:
        first = lines[0]
        if first.endswith("\r\n"):
            newline = "\r\n"
        elif first.endswith("\r"):
            newline = "\r"

    h1_index = next((index for index, line in enumerate(lines) if line.startswith("# ")), None)
    if h1_index is None:
        new_lines = [SESSION_CONTRACT_IMPORT + newline, newline, *lines]
    else:
        head = lines[: h1_index + 1]
        if not head[-1].endswith(("\n", "\r")):
            head[-1] += newline
        rest = lines[h1_index + 1 :]
        insert = [newline, SESSION_CONTRACT_IMPORT + newline]
        if not (rest and rest[0].strip() == ""):
            insert.append(newline)
        new_lines = [*head, *insert, *rest]

    path.write_bytes("".join(new_lines).encode("utf-8"))
    return True


def _parse_existing_bindings(existing: str | None, path: Path | str | None) -> dict[str, Any]:
    """The top-level mapping of an existing bindings file, or ``{}`` to render fresh."""
    if existing is None or not existing.strip():
        return {}
    where = path if path is not None else ".flywheel/playbook-bindings.yml"
    try:
        parsed = yaml.safe_load(existing)
    except yaml.YAMLError as exc:
        logger.warning(
            "Replacing unparseable bindings file %s with a fresh render: %s", where, exc
        )
        return {}
    if not isinstance(parsed, dict):
        logger.warning(
            "Replacing bindings file %s with a fresh render: top level is %s, not a mapping",
            where,
            type(parsed).__name__,
        )
        return {}
    return parsed


def _render_playbook_bindings(
    bindings: dict[str, str],
    existing: str | None = None,
    *,
    path: Path | str | None = None,
) -> str:
    """Render .flywheel/playbook-bindings.yml from *bindings*, merged over *existing*.

    Only the ``playbook_bindings`` block is the materializer's: every other top-level
    key in *existing* is carried through with its value and relative order. An absent
    ``AGENT_COMMIT_IDENTITIES`` gets the fleet default; a present one is never touched.
    """
    current = _parse_existing_bindings(existing, path)
    merged: dict[str, Any]
    if PLAYBOOK_BINDINGS_KEY in current:
        merged = {
            key: (dict(bindings) if key == PLAYBOOK_BINDINGS_KEY else value)
            for key, value in current.items()
        }
    else:
        merged = {PLAYBOOK_BINDINGS_KEY: dict(bindings), **current}
    if AGENT_COMMIT_IDENTITIES_KEY not in merged:
        merged[AGENT_COMMIT_IDENTITIES_KEY] = list(DEFAULT_AGENT_COMMIT_IDENTITIES)
    return PLAYBOOK_BINDINGS_HEADER + yaml.dump(
        merged,
        default_flow_style=False,
        sort_keys=False,
    )


def _suite_lane_pin(bindings: dict[str, Any]) -> str | None:
    if "RUNWAY_SUITE_LANE" not in bindings:
        return None
    # Validate the pin independently: a missing pin must still produce a workflow
    # so the PR check can report a run-mode configuration error.
    config = extract_test_story_config(
        yaml.safe_dump({"RUNWAY_SUITE_LANE": bindings["RUNWAY_SUITE_LANE"]})
    )
    lane = config.runway_suite_lane
    if lane is not None and "${{" in lane:
        raise BindingConfigError("RUNWAY_SUITE_LANE must be a literal workflow reference")
    return lane


def _render_story_pr_suite(package_version: str, lane: str | None) -> str:
    template = _read_template(STORY_PR_SUITE_TEMPLATE)
    before, _, tail = template.partition("  # BEGIN RUNWAY JOB\n")
    runway_job, _, after = tail.partition("  # END RUNWAY JOB\n")
    content = before + (runway_job if lane else "") + after
    return substitute(
        re.sub(r'"\{\{([A-Z_]+)\}\}"', r"{{\1}}", content),
        {
            "SUITE_CHECK_NAME": json.dumps(STORY_PR_TEST_SUITE_CHECK_NAME),
            "FLYWHEEL_PACKAGE_VERSION": json.dumps(_validate_package_version(package_version)),
            "RUNWAY_SUITE_LANE": json.dumps(lane or ""),
            "SUITE_NEEDS": "[select, runway]" if lane else "[select]",
            "SUITE_LANE_RESULT": "${{ needs.runway.result }}" if lane else '""',
        },
    )


def materialize(
    *,
    repo_root: Path,
    flywheel_version: str,
    flywheel_package_version: str,
    repo: str,
    project_key: str,
    playbook_id: str,
    req_doc_path: str,
    story_path_pattern: str,
    config_doc_path: str,
    mode: str,
    allow_rollback: bool = False,
) -> list[str]:
    """Materialize the Flywheel skeleton into *repo_root*.

    Returns the list of destination paths written (relative to *repo_root*).
    """
    normalized_version = normalize_version_ref(flywheel_version)
    validated_pkg_version = _validate_package_version(flywheel_package_version)
    root = repo_root.expanduser().resolve(strict=False)
    _check_version_regression(root, normalized_version, allow_rollback=allow_rollback)

    # Read the prior manifest (if any) before writing — the write loop below
    # overwrites it. Its ``files`` list is the sole authority for orphan deletion.
    manifest_path = root / MANIFEST_PATH
    prior_files, manifest_warning = _load_prior_manifest_files(manifest_path)
    if manifest_warning is not None:
        print(manifest_warning)

    # Preflight before any write, so a refusal leaves the tree untouched.
    _check_unmanaged_root_gitattributes(root, prior_files)

    bindings = {
        "PROJECT_KEY": project_key,
        "REPO": repo,
        "PLAYBOOK_ID": playbook_id,
        "REQ_DOC_PATH": req_doc_path,
        "STORY_PATH_PATTERN": story_path_pattern,
        "CONFIG_DOC_PATH": config_doc_path,
    }
    bindings_path = root / ".flywheel" / "playbook-bindings.yml"
    existing_bindings = (
        bindings_path.read_text(encoding="utf-8") if bindings_path.is_file() else None
    )
    bindings_content = _render_playbook_bindings(bindings, existing_bindings, path=bindings_path)
    suite_workflow = _render_story_pr_suite(
        validated_pkg_version, _suite_lane_pin(yaml.safe_load(bindings_content))
    )

    written: list[str] = []

    for source_parts, dest_rel in TEMPLATE_MAP:
        dest_path = root / dest_rel
        dest_path.parent.mkdir(parents=True, exist_ok=True)

        if source_parts is None:
            # Generated files handled below
            continue

        if dest_rel in BINARY_DESTINATIONS:
            dest_path.write_bytes(_read_template_bytes(source_parts))
            written.append(dest_rel)
            continue

        content = (
            suite_workflow if dest_rel == STORY_PR_SUITE_PATH else _read_template(source_parts)
        )

        if dest_rel in WRAPPER_DESTINATIONS:
            content = stamp_workflow_version(content, normalized_version)

        if dest_rel in CONSUMER_WORKFLOW_DESTINATIONS and dest_rel != STORY_PR_SUITE_PATH:
            content = substitute(content, bindings)
            content = stamp_action_version(content, normalized_version)
            unreplaced = find_unreplaced(content)
            if unreplaced:
                raise ValueError(
                    f"Unreplaced binding token(s) in {dest_rel}: "
                    f"{', '.join(sorted(set(unreplaced)))}"
                )

        dest_path.write_text(content, encoding="utf-8", newline="\n")
        written.append(dest_rel)

    # .flywheel/version
    version_path = root / ".flywheel" / "version"
    version_path.parent.mkdir(parents=True, exist_ok=True)
    version_path.write_text(f"{normalized_version}\n", encoding="utf-8", newline="\n")
    written.append(".flywheel/version")

    # .flywheel/playbook-bindings.yml
    bindings_path.write_text(bindings_content, encoding="utf-8", newline="\n")
    written.append(".flywheel/playbook-bindings.yml")

    # .agents/skills/flywheel-router-<repo>/ — the router as a repo skill.
    router_body = _read_template(ROUTER_BODY_SOURCE)
    written.extend(write_router_skill(render_router_skill(router_body, bindings), root))

    # CLAUDE.md is adopter-owned: one bounded insertion, never manifest-tracked.
    if ensure_claude_md_import(root, repo=repo):
        print(f"Inserted {SESSION_CONTRACT_IMPORT} into {CLAUDE_MD}")

    # .flywheel/skeleton-manifest.json
    manifest = build_manifest(
        flywheel_version=normalized_version,
        flywheel_package_version=validated_pkg_version,
        materializer_version=MATERIALIZER_VERSION,
        files=tuple(sorted(written)),
    )
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_text = json.dumps(manifest.to_dict(), indent=2) + "\n"
    manifest_path.write_text(manifest_text, encoding="utf-8", newline="\n")

    # Delete orphans: paths the prior manifest recorded that this materialization
    # did not write. Deletion authority comes ONLY from the prior manifest's files
    # list — never from SKELETON_INVENTORY history or path patterns — so adopter
    # files Flywheel never authored are never touched. The manifest itself is
    # never a deletion candidate.
    written_set = set(written)
    for rel in prior_files:
        if rel in written_set or rel == MANIFEST_PATH:
            continue
        orphan_path = _safe_skeleton_path(root, rel)
        if orphan_path.is_file() or orphan_path.is_symlink():
            orphan_path.unlink()
            print(f"Removed orphaned skeleton file: {rel}")
            _remove_empty_parents(root, orphan_path)

    return sorted(written)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Materialize the Flywheel skeleton into a target repo directory.",
    )
    parser.add_argument(
        "--repo-root",
        help="Target repository root directory. Required unless --render-seed is given.",
    )
    parser.add_argument(
        "--flywheel-version",
        help="Flywheel reusable workflow release ref, e.g. v0.4.16.",
    )
    parser.add_argument(
        "--flywheel-package-version",
        help="Flywheel Python package version, e.g. 0.4.16.",
    )
    parser.add_argument(
        "--repo",
        required=True,
        help="GitHub repository identifier, e.g. owner/repo.",
    )
    parser.add_argument(
        "--project-key",
        required=True,
        help="Jira project key, e.g. PROJ.",
    )
    parser.add_argument(
        "--playbook-id",
        required=True,
        help="Playbook slug for the rendered playbook, e.g. proj-router.",
    )
    parser.add_argument(
        "--req-doc-path",
        help="Path to the project's requirements document, e.g. docs/requirements.md.",
    )
    parser.add_argument(
        "--story-path-pattern",
        help='Glob-style story directory pattern, e.g. "docs/stories/{phase1,phase2}/".',
    )
    parser.add_argument(
        "--config-doc-path",
        help="Path to the playbook bindings file, e.g. .flywheel/playbook-bindings.yml.",
    )
    parser.add_argument(
        "--allow-rollback",
        action="store_true",
        help=(
            "Permit materializing a version older than the repo's current "
            ".flywheel/version, and lift the unparseable-pin refusal."
        ),
    )
    parser.add_argument(
        "--mode",
        choices=["direct", "scoping-only"],
        help="Jira integration session mode: direct or scoping-only.",
    )
    parser.add_argument(
        "--render-seed",
        choices=sorted(SEED_TEMPLATE_MAP),
        help=(
            "Render a single seed-once (Class B) template instead of materializing the "
            "managed skeleton. Requires --seed-out. Never touches the manifest."
        ),
    )
    parser.add_argument(
        "--seed-out",
        help="Destination path for --render-seed output.",
    )
    return parser


MATERIALIZE_REQUIRED_ARGS: tuple[tuple[str, str], ...] = (
    ("repo_root", "--repo-root"),
    ("flywheel_version", "--flywheel-version"),
    ("flywheel_package_version", "--flywheel-package-version"),
    ("req_doc_path", "--req-doc-path"),
    ("story_path_pattern", "--story-path-pattern"),
    ("config_doc_path", "--config-doc-path"),
    ("mode", "--mode"),
)


def _seed_mode(parser: argparse.ArgumentParser, args: argparse.Namespace) -> int:
    """Handle a ``--render-seed`` invocation. Returns a process exit code."""
    if not args.seed_out:
        parser.error("--render-seed requires --seed-out.")
    if args.allow_rollback:
        parser.error("--allow-rollback cannot be combined with --render-seed.")
    if args.repo_root:
        parser.error(
            "--render-seed renders a single file; it cannot be combined with --repo-root."
        )

    out_path = Path(args.seed_out).expanduser()
    try:
        render_seed(
            template=args.render_seed,
            out_path=out_path,
            repo=args.repo,
            project_key=args.project_key,
            playbook_id=args.playbook_id,
            req_doc_path=args.req_doc_path,
            story_path_pattern=args.story_path_pattern,
            config_doc_path=args.config_doc_path,
        )
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Rendered seed template '{args.render_seed}' to {out_path} (not manifest-tracked).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.render_seed:
        return _seed_mode(parser, args)

    if args.seed_out:
        parser.error("--seed-out is only valid with --render-seed.")
    missing = [flag for attr, flag in MATERIALIZE_REQUIRED_ARGS if not getattr(args, attr)]
    if missing:
        parser.error(f"the following arguments are required: {', '.join(missing)}")

    try:
        written = materialize(
            repo_root=Path(args.repo_root),
            flywheel_version=args.flywheel_version,
            flywheel_package_version=args.flywheel_package_version,
            repo=args.repo,
            project_key=args.project_key,
            playbook_id=args.playbook_id,
            req_doc_path=args.req_doc_path,
            story_path_pattern=args.story_path_pattern,
            config_doc_path=args.config_doc_path,
            mode=args.mode,
            allow_rollback=args.allow_rollback,
        )
    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Materialized {len(written)} file(s) to {args.repo_root}:")
    for path in written:
        print(f"  {path}")
    print(f"Manifest: {MANIFEST_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
