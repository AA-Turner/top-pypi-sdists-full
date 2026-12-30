#!/usr/bin/env python3
"""Sync story .md files from docs/stories/ to Jira tickets.

One-way sync: repo -> Jira. Creates or updates Jira tickets based on
story frontmatter and body content. Writes back assigned jira_key to
the story file's frontmatter on first sync.

All tenant-specific Jira IDs (custom fields, statuses, transitions,
link types, issue types) are discovered at runtime via the Jira REST
API by canonical NAME. The names are sourced from jira_shapes/*.yaml
(the same spec the verifier enforces). Adopter-specific values
(project key, repo URL, stories dir, phase regex) come from CLI args
or environment variables.

Usage:
    python -m methodology_framework.sync_stories_to_jira \\
        --project-key METH --all --verbose
    python -m methodology_framework.sync_stories_to_jira \\
        --project-key SCRUM --since-ref HEAD~1 --dry-run
"""

from __future__ import annotations

import argparse
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

from methodology_framework.jira_auth import (
    JiraAuthConfig,
    resolve_jira_auth_config,
)
from methodology_framework.jira_client import JiraClient
from methodology_framework.jira_close_on_merge import agent_identities_from_bindings
from methodology_framework.jira_dedupe import (
    DedupeFinding,
    DedupeIndex,
    log_dedupe_skips,
)
from methodology_framework.jira_discovery import (
    DiscoveryError,
    JiraShape,
    build_dry_run_shape,
    discover_jira_shape,
)
from methodology_framework.jira_fields import (
    build_jira_fields,
    read_story_points_mapping,
    resolve_slug_to_key,
)
from methodology_framework.jira_fields import (
    text_to_adf as _text_to_adf,  # noqa: F401 — re-exported for backward compatibility
)
from methodology_framework.jira_sync import (
    ACTION_SKIPPED,
    ALREADY_IN_TARGET,
    ASSIGNEE_POLICY,
    IN_FLIGHT,
    SKIP_REASON_DEDUPE,
    SKIP_REASON_PARSE_FAILED,
    SKIP_REASON_RESURRECTION,
    BlockedResurrection,
    FeatureBranchProbe,
    ForeignKeyedStory,
    StatusIndex,
    StoryOutcome,
    SyncAction,
    TerminalStateDivergence,
    accounting_summary_line,  # noqa: F401 — re-exported for backward compatibility
    apply_assignee_policy,
    apply_transition,
    build_story_accounting,
    detect_and_report_stalled_stories,
    determine_transition,
    ensure_routing_label,  # noqa: F401 — re-exported for backward compatibility
    exclude_foreign_keyed_stories,
    fb_branch_create_failures,
    fb_default_merge_failures,
    find_blocked_resurrections,
    find_terminal_state_divergences,
    is_bound_project_key,
    load_all_stories,
    log_blocked_resurrections,
    log_closable_non_fb_epics,
    log_terminal_state_divergences,
    print_actions,
    print_story_accounting,
    projection_field_ids,
    reconcile_waiting_set,
    rejected_update_failures,
    report_terminal_state_divergences,
    retire_dual_ticket_orphans,
    run_sync_passes,
    select_open_epic_targets,
    sort_stories_for_processing,
    sweep_epic_done_moves,
    sync_epics,
    sync_story,
    uncreated_null_key_failures,
    validate_closing_invariants,
    write_jira_key_to_frontmatter,
)
from methodology_framework.populate_acus import find_filing_commit
from methodology_framework.story_discovery import (
    discover_epics,
    expand_story_files_with_downstream_dependents,
    get_all_story_files,
    get_changed_story_files,
    get_renamed_files,
    tag_story_with_epic,  # noqa: F401 — re-exported for backward compatibility
)
from methodology_framework.story_model import (
    DEFAULT_PHASE_REGEX,
    DEFAULT_STORIES_DIR,
    FEATURE_BRANCH_LABEL,
    EpicMeta,  # noqa: F401 — re-exported for backward compatibility
    StoryMeta,
)
from methodology_framework.story_parser import (
    build_story_file_url,  # noqa: F401 — re-exported for backward compatibility
    derive_phase,  # noqa: F401 — re-exported for backward compatibility
    parse_epic_file,  # noqa: F401 — re-exported for backward compatibility
    parse_estimate_hours,  # noqa: F401 — re-exported for backward compatibility
    parse_story_file,
    render_body,  # noqa: F401 — re-exported for backward compatibility
)
from methodology_framework.writeback import (
    WritebackError,
    WritebackMode,
    execute_writeback,
    validate_writeback_mode,
)

# Re-export for backward compatibility — tests and callers import these
# names from this module.
__all__ = [
    "ACTION_SKIPPED",
    "ALREADY_IN_TARGET",
    "ASSIGNEE_POLICY",
    "SKIP_REASON_DEDUPE",
    "SKIP_REASON_PARSE_FAILED",
    "SKIP_REASON_RESURRECTION",
    "DedupeFinding",
    "DedupeIndex",
    "log_dedupe_skips",
    "BlockedResurrection",
    "ForeignKeyedStory",
    "JiraAuthConfig",
    "JiraClient",
    "StoryOutcome",
    "SyncAction",
    "TerminalStateDivergence",
    "accounting_summary_line",
    "apply_assignee_policy",
    "apply_transition",
    "build_jira_fields",
    "build_story_accounting",
    "detect_and_report_stalled_stories",
    "exclude_foreign_keyed_stories",
    "find_blocked_resurrections",
    "find_terminal_state_divergences",
    "is_bound_project_key",
    "log_blocked_resurrections",
    "log_terminal_state_divergences",
    "print_story_accounting",
    "report_terminal_state_divergences",
    "rejected_update_failures",
    "uncreated_null_key_failures",
    "determine_transition",
    "IN_FLIGHT",
    "discover_epics",
    "ensure_routing_label",
    "expand_story_files_with_downstream_dependents",
    "load_all_stories",
    "parse_epic_file",
    "print_actions",
    "reconcile_waiting_set",
    "resolve_jira_auth_config",
    "resolve_routing_label",
    "resolve_service_account_id",
    "resolve_slug_to_key",
    "run_sync_passes",
    "select_open_epic_targets",
    "sort_stories_for_processing",
    "sweep_epic_done_moves",
    "sync_epics",
    "sync_story",
    "tag_story_with_epic",
    "validate_closing_invariants",
    "write_jira_key_to_frontmatter",
]

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Runtime-resolved paths (set by main() from CLI args / env vars)
# ---------------------------------------------------------------------------

# These module-level names are assigned once at startup by main().
# Functions that need them receive values via parameters; the module
# attrs exist only for backward-compat with tests that patch them.
REPO_ROOT: Path = Path.cwd()
STORIES_DIR: Path = REPO_ROOT / "docs" / "stories"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def resolve_service_account_id(env: dict[str, str]) -> str | None:
    """Resolve the Devin service-account accountId from the environment.

    Read once per run from ``DEVIN_SERVICE_ACCOUNT_ID``. When absent, log a
    single warning and return ``None`` — the assignee policy then degrades
    ``service_account`` rows to ``no_change`` (no assignment issued).
    """
    account_id = env.get("DEVIN_SERVICE_ACCOUNT_ID", "").strip()
    if not account_id:
        logger.warning(
            "DEVIN_SERVICE_ACCOUNT_ID is not set; 'service_account' assignee-policy "
            "rows will degrade to no_change (no Ready-for-AI-agent assignment or "
            "pickup mention comment will be issued)."
        )
        return None
    return account_id


def resolve_routing_label(env: dict[str, str]) -> str | None:
    """Resolve the Devin routing label from the environment.

    The routing label is the **basename of ``GITHUB_REPOSITORY``**
    (``invoice-cloud/runway`` -> ``runway``), stamped as a plain Jira label so
    Devin's per-repo automation rule (Jira project + repo-name label + router
    playbook + Ready-transition trigger) routes each pickup to the right repo's
    router. Repo names are org-unique, so label uniqueness holds by
    construction — no per-repo configuration and no macro sigil. When
    ``GITHUB_REPOSITORY`` is absent, log a single warning and return ``None`` —
    no label is stamped on CREATE or before transitions (mirrors
    :func:`resolve_service_account_id`'s warn-once degrade).

    The legacy ``DEVIN_PLAYBOOK_MACRO`` variable is **ignored**: its value is
    macro-form (`!`-sigil) and must never be reinterpreted as a routing label
    (vendor issue #7 — a macro label is itself a pickup trigger). If it is still
    set, log a one-line deprecation warning naming the variable and telling the
    operator to delete it.
    """
    if env.get("DEVIN_PLAYBOOK_MACRO", "").strip():
        logger.warning(
            "DEVIN_PLAYBOOK_MACRO is set but ignored; routing labels are now "
            "derived from GITHUB_REPOSITORY's basename (macro labels are a "
            "pickup foot-gun — vendor issue #7). Delete the DEVIN_PLAYBOOK_MACRO "
            "repo variable."
        )

    repository = env.get("GITHUB_REPOSITORY", "").strip()
    if not repository:
        logger.warning(
            "GITHUB_REPOSITORY is not set; no routing label will be stamped on "
            "created or transitioned tickets. It is a GitHub Actions default env "
            "var, so this means the sync is running outside Actions without it "
            "set — per-repo label routing is disabled for this run."
        )
        return None

    label = repository.rsplit("/", 1)[-1].strip()
    if not label:
        logger.warning(
            "GITHUB_REPOSITORY=%r has no basename component; no routing label will be stamped.",
            repository,
        )
        return None

    if label.startswith("!"):
        # A basename can never legitimately carry the macro sigil. If it somehow
        # does, something is deeply wrong upstream — fail loud rather than stamp
        # a macro-form label (vendor issue #7).
        logger.error(
            "Derived routing label %r starts with '!' (macro sigil); refusing to "
            "stamp it. No routing label will be stamped this run.",
            label,
        )
        return None

    return label


def _first_line(exc: Exception) -> str:
    """The exception's first message line, or its type name when the message is empty."""
    lines = str(exc).splitlines()
    return lines[0] if lines else type(exc).__name__


def _resolve_repo_url(cli_repo_url: str | None) -> str:
    """Resolve the GitHub repo URL from env vars or CLI fallback.

    Priority: GITHUB_SERVER_URL + GITHUB_REPOSITORY env vars (GHA-native),
    then --repo-url CLI arg.
    """
    server = os.environ.get("GITHUB_SERVER_URL", "")
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if server and repo:
        return f"{server}/{repo}"
    if cli_repo_url:
        return cli_repo_url
    logger.error(
        "Cannot determine repo URL. Set GITHUB_SERVER_URL + GITHUB_REPOSITORY "
        "env vars (automatic in GitHub Actions) or pass --repo-url."
    )
    sys.exit(1)


# Adopter bindings, read-only here: STORY_POINTS_BY_ESTIMATE overrides the
# package's estimate→Story Points default.
BINDINGS_PATH = Path(".flywheel/playbook-bindings.yml")

SKIP_REASON_AGENT_ADDED = "added by an agent identity (create refused, run fails)"


def _read_bindings(path: Path) -> dict[str, object]:
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (OSError, yaml.YAMLError) as exc:
        logger.warning("Could not read %s (%s); no agent identities are checked.", path, exc)
        return {}
    return loaded if isinstance(loaded, dict) else {}


def _commit_author(sha: str, repo_root: Path) -> tuple[str, str] | None:
    proc = subprocess.run(
        ["git", "show", "-s", "--format=%an%x00%ae", sha],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None
    name, _, email = proc.stdout.rstrip("\n").partition("\0")
    return name, email


def agent_added_story_refusals(
    story_paths: list[Path],
    stories_root: Path,
    *,
    repo_root: Path,
    identities: list[str],
) -> list[tuple[Path, str, str]]:
    """``(story path, adding commit sha, matched identity)`` for each agent-added story.

    A story's author is the author of the commit that first added it, followed
    across tiers (REQ-METH-4.5.1); a move is not an add.
    """
    if not identities:
        return []
    refusals: list[tuple[Path, str, str]] = []
    for path in story_paths:
        sha = find_filing_commit(path, stories_root, repo_root=repo_root)
        if sha is None:
            continue
        author = _commit_author(sha, repo_root)
        if author is None:
            continue
        for identity in identities:
            if any(re.fullmatch(identity, value) for value in author):
                refusals.append((path, sha, identity))
                break
    return refusals


def _repo_relative(path: Path, repo_root: Path) -> Path:
    try:
        return path.resolve().relative_to(repo_root.resolve())
    except ValueError:
        return path


def main(argv: list[str] | None = None) -> int:
    """Main entry point."""
    global REPO_ROOT, STORIES_DIR  # noqa: PLW0603

    parser = argparse.ArgumentParser(description="Sync story .md files to Jira tickets.")
    parser.add_argument(
        "--project-key",
        type=str,
        required=True,
        help="Jira project key (e.g. METH, SCRUM). REQUIRED — no default.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned actions without making Jira API calls.",
    )
    parser.add_argument(
        "--since-ref",
        type=str,
        help="Git ref to diff against (e.g. HEAD~1, main~3).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Sync all story files, not just changed ones.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose logging.",
    )
    parser.add_argument(
        "--null-stale-keys",
        action="store_true",
        help=(
            "On a 404 for a bound-project jira_key, clear the key from the story's "
            "frontmatter so a later run re-creates the ticket. Default: warn only, "
            "leaving the key in place \u2014 a 404 can also mean the run's auth cannot "
            "read a ticket that very much exists."
        ),
    )
    parser.add_argument(
        "--stories-dir",
        type=str,
        default=DEFAULT_STORIES_DIR,
        help=f"Relative path to stories directory (default: {DEFAULT_STORIES_DIR}).",
    )
    parser.add_argument(
        "--phase-regex",
        type=str,
        default=DEFAULT_PHASE_REGEX,
        help=(
            "Regex for phase directory matching (default: ^phase\\d+$). "
            "Empty string disables phase labeling."
        ),
    )
    parser.add_argument(
        "--repo-url",
        type=str,
        default=None,
        help=(
            "GitHub repo URL fallback (e.g. https://github.com/org/repo). "
            "Normally derived from GITHUB_SERVER_URL + GITHUB_REPOSITORY."
        ),
    )
    parser.add_argument(
        "--dedupe-strict",
        action="store_true",
        help=(
            "Fail closed on the pre-create duplicate search: a story whose title matches "
            "an existing non-terminal issue is not created, the run completes its other "
            "work, and the process exits non-zero naming every withheld story. Default "
            "(off) is warn-only \u2014 candidates are annotated and the create still happens."
        ),
    )
    parser.add_argument(
        "--writeback-mode",
        type=str,
        default=None,
        help=(
            "How jira_key frontmatter changes are persisted to git. "
            "Modes: 'none' (skip), 'direct' (commit+push to current branch), "
            "'pull-request' (commit to writeback branch + open/update PR). "
            "Default: value of WRITEBACK_MODE env var, or 'direct' if unset."
        ),
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    if not args.all and not args.since_ref:
        parser.error("Either --all or --since-ref is required.")

    project_key: str = args.project_key
    stories_dir_rel: str = args.stories_dir
    phase_regex: str = args.phase_regex

    # Resolve writeback mode: CLI arg > env var > default "direct"
    writeback_mode_raw: str = args.writeback_mode or os.environ.get("WRITEBACK_MODE", "direct")
    try:
        writeback_mode: WritebackMode = validate_writeback_mode(writeback_mode_raw)
    except ValueError as exc:
        logger.error("%s", exc)
        return 1

    repo_root = Path.cwd()
    stories_dir = repo_root / stories_dir_rel
    REPO_ROOT = repo_root
    STORIES_DIR = stories_dir

    repo_url = _resolve_repo_url(args.repo_url)

    try:
        jira_auth_config = resolve_jira_auth_config(os.environ, dry_run=args.dry_run)
    except ValueError as exc:
        logger.error("%s", exc)
        return 1

    client = JiraClient(
        base_url=jira_auth_config.base_url,
        project_key=project_key,
        oauth_access_token=jira_auth_config.oauth_access_token,
        dry_run=args.dry_run,
    )

    # Discover Jira shape (custom fields, statuses, transitions, etc.)
    shape: JiraShape | None = None
    if not args.dry_run:
        try:
            shape = discover_jira_shape(client.session, client.base_url, project_key)
            client.shape = shape
        except DiscoveryError as exc:
            logger.error("Jira shape discovery failed: %s", exc)
            return 1
    else:
        shape = build_dry_run_shape(project_key)
        client.shape = shape

    service_account_id = resolve_service_account_id(dict(os.environ))
    routing_label = resolve_routing_label(dict(os.environ))
    story_points_by_estimate = read_story_points_mapping(repo_root / BINDINGS_PATH)

    outline_paths: set[Path] = set()
    all_stories = load_all_stories(stories_dir, outline_paths=outline_paths)
    logger.info("Loaded %d story files.", len(all_stories))

    # Foreign-key filtering (METH-91). A converted adopter's retired stories keep
    # the jira_key of the project they were filed in (control-tower still carries
    # SCRUM-* on ~78 of them). Those tickets are unreadable by this run's
    # project-scoped auth and are not this project's to touch, so they come out
    # of the corpus here — before the status prefetch, the closing-invariant
    # read, the target passes, the Waiting sweep and the orphan sweep — which is
    # what keeps them out of every remote call. `discovered_stories` keeps them
    # for the accounting log: excluded is not the same as unmentioned.
    actions: list[SyncAction] = []
    discovered_stories: dict[str, StoryMeta] = dict(all_stories)
    bound_stories, foreign_stories = exclude_foreign_keyed_stories(
        list(all_stories.values()), project_key, actions
    )
    if foreign_stories:
        logger.warning(
            "Excluded %d story file(s) whose jira_key names another project from "
            "every remote call this run (bound project %s).",
            len(foreign_stories),
            project_key,
        )
        all_stories = {story.slug: story for story in bound_stories}

    # Bulk status prefetch: one paginated JQL search for the whole project, read once
    # here and consumed by every status decision below (closing invariants, transition
    # selection, dependency gating, the Waiting sweep, epic terminality, orphan
    # detection). This is what makes an --all pass cost O(pages) reads instead of one
    # GET per story plus one per dependency, and is why the corpus no longer needs a
    # size guard to stay under Jira's rate limits.
    # The same search also reads the fields the UPDATE pass projects, so an
    # unchanged ticket skips its PUT (METH-170); its failure only costs the skip.
    status_index = StatusIndex.prefetch(
        client, projection_fields=projection_field_ids(shape) if shape is not None else None
    )
    divergences = find_terminal_state_divergences(
        all_stories,
        status_index,
        shape,
        stories_dir,
        repo_root,
    )

    epic_index = discover_epics(stories_dir)

    # Closing-invariant validation. A closed epic must contain only Done or
    # explicitly-waived stories; violations fail the run with a listing. A live
    # status read is required, so this is skipped in dry-run. Runs before any
    # target-set mutation so a misconfigured close is caught before actions fire.
    if epic_index and not args.dry_run:
        errors, warnings = validate_closing_invariants(all_stories, client, shape, status_index)
        for warning in warnings:
            logger.warning("Epic closing-invariant warning: %s", warning)
        if errors:
            logger.error("Epic closing-invariant check failed (%d violation(s)):", len(errors))
            for err in errors:
                logger.error("  - %s", err)
            return 1

    # Epic pass — runs before story processing so stories can be parented to
    # their epic's Jira Epic in the same run. Creates/maintains one Epic per
    # open epic directory, writes created keys back into epic.md, and (for
    # closed epics with a Jira key) transitions the Epic to Done. Returns the
    # {epic_slug: epic_jira_key} map consumed by run_sync_passes. Runs in
    # dry-run too (actions recorded, no network) per the --dry-run AC.
    # One cache per run for fb/<slug> existence and merged-into-default answers,
    # shared by the epic pass (branch creation), transitions, and the Waiting sweep.
    branch_probe = FeatureBranchProbe(repo_root)
    epic_key_by_slug = sync_epics(
        epic_index,
        client,
        actions,
        shape,
        repo_url,
        repo_root,
        branch_probe=branch_probe,
        status_index=status_index,
    )

    if args.all:
        target_files = get_all_story_files(stories_dir)
    else:
        changed_story_files = get_changed_story_files(args.since_ref, repo_root, stories_dir_rel)
        target_files = expand_story_files_with_downstream_dependents(
            changed_story_files,
            all_stories,
        )
        if len(target_files) != len(changed_story_files):
            logger.info(
                "Expanded since-ref target set from %d changed story file(s) "
                "to %d including downstream dependents.",
                len(changed_story_files),
                len(target_files),
            )

    if not target_files:
        # No target-set work, but the Waiting-set reconcile sweep must still run
        # on *every* sync run so dependents stranded in Waiting promote when
        # their blockers finish — even on runs where no story file changed. The
        # accounting print below still names every story on disk, so "no target
        # set" can never read as "nothing on disk" again (METH-91).
        logger.info("No story files to sync; running Waiting-set reconcile only.")
        reconcile_waiting_set(
            all_stories,
            client,
            actions,
            shape,
            repo_url,
            repo_root,
            service_account_id,
            routing_label,
            status_index,
            branch_probe=branch_probe,
        )
        # Dual tickets are created out of band (a Devin session filing its own), so the
        # orphan sweep is not gated on a story file having changed either.
        retire_dual_ticket_orphans(
            all_stories,
            client,
            actions,
            shape,
            repo_url,
            repo_root,
            status_index,
        )
        # An epic closes without any story file changing, so the done-tier epic
        # sweep must run on this path too.
        epic_move_refusals = sweep_epic_done_moves(
            epic_index,
            all_stories,
            client,
            shape,
            stories_dir,
            repo_root,
            dry_run=args.dry_run,
            status_index=status_index,
            actions=actions,
            branch_probe=branch_probe,
        )
        report_terminal_state_divergences(divergences, client)
        # The stall sweep's whole reason for existing is this path: a stalled repo
        # produces no pushes, so the daily scheduled run is the only pass that sees
        # it, and that run has no target set.
        detect_and_report_stalled_stories(
            all_stories,
            status_index,
            shape,
            stories_dir,
            repo_root,
            client,
        )
        print_actions(actions)
        print_story_accounting(
            build_story_accounting(
                discovered_stories,
                set(),
                actions,
                foreign_stories,
                all_mode=bool(args.all),
            )
        )
        # Epic writeback (epic.md jira_key) may still be pending even with no
        # story target set, so run the writeback strategy before returning.
        try:
            execute_writeback(
                mode=writeback_mode,
                stories_dir=stories_dir_rel,
                dry_run=args.dry_run,
                cwd=repo_root,
            )
        except WritebackError as exc:
            logger.error("Epic jira_key writeback failed: %s", exc)
            return 1
        finally:
            _log_outline_failures(outline_paths, repo_root)
        failed = bool(outline_paths)
        if divergences:
            log_terminal_state_divergences(divergences)
            failed = True
        if epic_move_refusals:
            logger.error(
                "Epic done-tier move refused for %d epic(s) — see the errors above.",
                len(epic_move_refusals),
            )
            failed = True
        if _log_fb_branch_create_failures(actions):
            failed = True
        return 1 if failed else 0

    logger.info("Syncing %d story file(s).", len(target_files))

    # An unparseable file costs itself, not the run: it is skipped here with a
    # one-line reason (the corpus pass already logged its traceback) and fails the
    # run by name after every other story's work and the writeback have landed.
    target_stories: list[StoryMeta] = []
    parse_failures: list[tuple[Path, str]] = []
    for path in target_files:
        if not path.exists():
            continue
        try:
            story = parse_story_file(path)
        except Exception as exc:
            reason = _first_line(exc)
            parse_failures.append((path, reason))
            logger.error("Failed to parse %s — skipped for this run: %s", path, reason)
            continue
        if story.has_authoring_stage:
            outline_paths.add(path)
            continue
        target_stories.append(story)

    if args.since_ref:
        renames = get_renamed_files(args.since_ref, repo_root, stories_dir_rel)
        for old_path, new_path in renames.items():
            new_name = Path(new_path).name
            if new_name.startswith("_"):
                full_new = repo_root / new_path
                if full_new.exists():
                    try:
                        story = parse_story_file(full_new)
                    except Exception as exc:
                        reason = _first_line(exc)
                        parse_failures.append((full_new, reason))
                        logger.error(
                            "Failed to parse %s — skipped for this run: %s",
                            full_new,
                            reason,
                        )
                        continue
                    if story.has_authoring_stage:
                        outline_paths.add(full_new)
                        continue
                    if not any(s.slug == story.slug for s in target_stories):
                        target_stories.append(story)

    # Exclude closed-epic stories from the target set (read-only). all_stories
    # keeps them so the reconcile reverse-map and slug resolution still see them.
    target_stories = select_open_epic_targets(target_stories, epic_index)

    # The target set is re-parsed from disk, so re-apply the foreign-key filter
    # to it rather than trusting the corpus filter above to have covered it. The
    # exclusions were already logged and recorded once, so this is silent.
    target_stories = [
        story for story in target_stories if is_bound_project_key(story.jira_key, project_key)
    ]

    target_stories = sort_stories_for_processing(target_stories)

    # Create-time resurrection guard (METH-108). An unkeyed active story whose
    # same-slug done/-tier twin already carries a key is a stale copy of executed
    # work, so creating for it mints a duplicate ticket. The blocked stories come
    # out of the target set with a stated skip reason and the run fails at the
    # end — after its updates, transitions and writeback complete, per the
    # divergence-guard exit sequencing.
    blocked_resurrections = find_blocked_resurrections(target_stories, stories_dir, repo_root)
    if blocked_resurrections:
        blocked_slugs = {item.slug for item in blocked_resurrections}
        for item in blocked_resurrections:
            actions.append(
                SyncAction(
                    action=ACTION_SKIPPED,
                    slug=item.slug,
                    details={
                        "reason": SKIP_REASON_RESURRECTION,
                        "done_twin": item.done_twin_path,
                        "existing_key": item.existing_key,
                    },
                )
            )
        target_stories = [story for story in target_stories if story.slug not in blocked_slugs]

    # A story's author is a person (REQ-METH-4.5.1): a new story file an agent
    # identity added gets no ticket, and the run fails after its other work.
    identities = agent_identities_from_bindings(_read_bindings(repo_root / BINDINGS_PATH))
    agent_refusals = agent_added_story_refusals(
        [
            _repo_relative(story.path, repo_root)
            for story in target_stories
            if story.jira_key is None and not story.is_canceled
        ],
        Path(stories_dir_rel),
        repo_root=repo_root,
        identities=identities,
    )
    if agent_refusals:
        refused_paths = {path for path, _, _ in agent_refusals}
        refused_slugs: set[str] = set()
        for story in target_stories:
            if _repo_relative(story.path, repo_root) in refused_paths:
                refused_slugs.add(story.slug)
                actions.append(
                    SyncAction(
                        action=ACTION_SKIPPED,
                        slug=story.slug,
                        details={"reason": SKIP_REASON_AGENT_ADDED},
                    )
                )
        target_stories = [story for story in target_stories if story.slug not in refused_slugs]

    dedupe_findings: list[DedupeFinding] = []

    # Two-pass sync: pass 1 resolves every target story's jira_key into
    # all_stories (create/update/dedupe, writeback, links); pass 2 applies
    # transitions over the fully-populated set. This makes the transition
    # outcome independent of the order stories are processed in, so a
    # dependent processed before its blocker still resolves the blocker's
    # live status. sort_stories_for_processing() still governs pass-1 create
    # order so sub-task creation sees its parent's key.
    writeback_paths = run_sync_passes(
        target_stories,
        all_stories,
        client,
        actions,
        shape,
        repo_url,
        repo_root,
        stories_dir,
        phase_regex,
        service_account_id,
        epic_key_by_slug=epic_key_by_slug,
        playbook_macro=routing_label,
        story_points_by_estimate=story_points_by_estimate,
        status_index=status_index,
        project_key=project_key,
        null_stale_keys=args.null_stale_keys,
        dedupe_index=DedupeIndex(client),
        dedupe_strict=args.dedupe_strict,
        dedupe_findings=dedupe_findings,
        branch_probe=branch_probe,
        feature_branch_labeled_keys=(
            None if args.dry_run else client.search_keys_with_label(FEATURE_BRANCH_LABEL)
        ),
    )
    log_closable_non_fb_epics(epic_index, all_stories, shape, status_index)

    # Cross-run safety net: after all target-set create/update/transition work,
    # reconcile the project's entire Waiting set against live blocker statuses so
    # dependents stranded in Waiting (e.g. by a sync/automation race, or never
    # re-visited because no later run's target set included them) self-heal.
    # Runs in both --since-ref and --all modes. Must run strictly after
    # run_sync_passes so resolve_slug_to_key() sees the freshest jira_keys.
    reconcile_waiting_set(
        all_stories,
        client,
        actions,
        shape,
        repo_url,
        repo_root,
        service_account_id,
        routing_label,
        status_index,
        branch_probe=branch_probe,
    )

    # Dual-ticket orphan sweep: retire tickets whose sync-written Story File link points
    # at a story whose jira_key names a different canonical ticket. Runs after the target
    # pass so freshly written keys are already in all_stories.
    retire_dual_ticket_orphans(
        all_stories,
        client,
        actions,
        shape,
        repo_url,
        repo_root,
        status_index,
    )

    # Done-tier epic sweep. Runs after all Jira work (so epic + member statuses
    # are final) and before writeback, so the directory rename rides the
    # writeback commit and the next pass heals the Epic's Story File URL.
    epic_move_refusals = sweep_epic_done_moves(
        epic_index,
        all_stories,
        client,
        shape,
        stories_dir,
        repo_root,
        dry_run=args.dry_run,
        status_index=status_index,
        actions=actions,
        branch_probe=branch_probe,
    )
    report_terminal_state_divergences(divergences, client)
    detect_and_report_stalled_stories(
        all_stories,
        status_index,
        shape,
        stories_dir,
        repo_root,
        client,
    )

    print_actions(actions)

    # Per-story accounting (METH-91): one line per discovered story with what the
    # run did about it, then the category totals. Printed for every mode, before
    # the exit-code decisions below, so the log accounts for the whole corpus
    # even on the failure paths.
    outcomes: list[StoryOutcome] = build_story_accounting(
        # all_stories carries the freshly-synced instances (sync_story writes each
        # resolved key back into it), so its entries win over the pre-run copy.
        {**discovered_stories, **all_stories},
        {story.slug for story in target_stories},
        actions,
        foreign_stories,
        all_mode=bool(args.all),
    )
    print_story_accounting(outcomes)

    # mode=all owes the board a ticket for every story it can see. A null-keyed
    # story that the run neither created nor explicitly skipped is the
    # control-tower defect (a valid story riding a green run unticketed), so it
    # fails the run by name instead of exiting 0.
    missing_creates = uncreated_null_key_failures(outcomes) if args.all else []
    missing_creates = [
        outcome for outcome in missing_creates if outcome.reason != SKIP_REASON_AGENT_ADDED
    ]

    if writeback_paths and not args.dry_run:
        logger.info(
            "jira_key writeback needed for %d file(s): %s",
            len(writeback_paths),
            [str(p) for p, _ in writeback_paths],
        )

    # Execute writeback strategy (commit/push/PR based on mode). A needed
    # writeback that fails raises WritebackError — surface it loudly and fail
    # the job rather than exiting 0 with the writeback silently lost.
    try:
        execute_writeback(
            mode=writeback_mode,
            stories_dir=stories_dir_rel,
            dry_run=args.dry_run,
            cwd=repo_root,
        )
    except WritebackError as exc:
        logger.error(
            "jira_key writeback failed for %d story file(s): %s",
            len(writeback_paths),
            exc,
        )
        return 1
    finally:
        _log_outline_failures(outline_paths, repo_root)

    failed = bool(outline_paths)
    if divergences:
        log_terminal_state_divergences(divergences)
        failed = True

    if blocked_resurrections:
        log_blocked_resurrections(blocked_resurrections)
        failed = True

    # Strict-mode dedupe skips fail the run only after every other story's work
    # and the writeback have landed, so a re-run after adjudication is a clean
    # CREATE for the withheld story rather than a half-synced state.
    if dedupe_findings:
        log_dedupe_skips(dedupe_findings)
        failed = True

    if missing_creates:
        logger.error(
            "mode=all left %d discoverable story file(s) with jira_key: null and no "
            "ticket created — failing the run:",
            len(missing_creates),
        )
        for outcome in missing_creates:
            logger.error(
                "  - %s (%s): %s",
                outcome.slug,
                outcome.path,
                outcome.reason or "no create was performed and no skip reason was recorded",
            )
        failed = True

    # A story whose UPDATE Jira rejected still carries its key and its file, so
    # nothing else in the accounting fails the run for it; without this the
    # rejected projection would ride a green run unseen.
    rejected_updates = rejected_update_failures(actions)
    if rejected_updates:
        logger.error(
            "Jira rejected the issue update for %d story(ies) — failing the run:",
            len(rejected_updates),
        )
        for action in rejected_updates:
            logger.error(
                "  - %s (%s): %s",
                action.slug,
                action.jira_key,
                action.details.get("reason"),
            )
        failed = True

    if parse_failures:
        logger.error(
            "%d story file(s) could not be parsed and were skipped — failing the run:",
            len(parse_failures),
        )
        for path, reason in parse_failures:
            logger.error("  - %s: %s — %s", path, reason, SKIP_REASON_PARSE_FAILED)
        failed = True

    # A refused epic retire means the repo says an epic is closed while one of
    # its stories is not terminal — a state the epic-close rule forbids. Fail
    # after writeback so the Jira work and any successful moves are not lost.
    if epic_move_refusals:
        logger.error(
            "Epic done-tier move refused for %d epic(s) — see the errors above.",
            len(epic_move_refusals),
        )
        failed = True

    # A refused fb/<slug> push leaves an FB epic's stories held on
    # fb_branch_missing; everything else in the run still landed above.
    if _log_fb_branch_create_failures(actions):
        failed = True

    for path, sha, identity in agent_refusals:
        print(
            f"Refused {path.as_posix()}: added in {sha[:7]} by {identity} — a story's author "
            "is a person (REQ-METH-4.5.1); re-file it from a pull request opened as a person.",
            file=sys.stderr,
        )
        failed = True

    return 1 if failed else 0


def _log_outline_failures(outline_paths: set[Path], repo_root: Path) -> None:
    if not outline_paths:
        return
    logger.error(
        "%d outline story file(s) carry authoring_stage and were skipped — failing the run:",
        len(outline_paths),
    )
    for path in sorted(outline_paths):
        logger.error("  - %s", _repo_relative(path, repo_root).as_posix())


def _log_fb_branch_create_failures(actions: list[SyncAction]) -> bool:
    failures = fb_branch_create_failures(actions)
    if failures:
        logger.error(
            "Feature-branch creation refused for %d epic(s) — failing the run:", len(failures)
        )
        for action in failures:
            logger.error(
                "  - %s (%s): %s", action.details.get("branch"), action.jira_key, action.slug
            )
    merge_failures = fb_default_merge_failures(actions)
    if merge_failures:
        logger.error(
            "Default-branch merge into a feature branch refused for %d epic(s) — failing the run:",
            len(merge_failures),
        )
        for action in merge_failures:
            logger.error(
                "  - %s (%s): %s", action.details.get("branch"), action.jira_key, action.slug
            )
    return bool(failures or merge_failures)


if __name__ == "__main__":
    sys.exit(main())
