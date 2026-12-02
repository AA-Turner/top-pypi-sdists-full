"""Writeback modes for persisting jira_key frontmatter changes to git.

Supports three modes:
- none: skip writeback entirely (files are modified locally but not committed)
- direct: commit and push directly to the current branch (requires push access)
- pull-request: commit to a deterministic writeback branch and open/update a PR

Required GitHub permissions for pull-request mode:
- contents: write (push to writeback branch)
- pull-requests: write (create/update PR)
"""

from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Literal

logger = logging.getLogger(__name__)

WritebackMode = Literal["none", "direct", "pull-request"]


class WritebackError(RuntimeError):
    """Raised when a needed writeback could not be committed/pushed.

    Signals a *loud* failure: writeback was required (uncommitted story changes
    existed) but did not land. The message names the failed git/gh step and its
    stderr so the sync job can surface it and exit non-zero. Benign no-op paths
    (mode == "none", no changes, dry-run, already-up-to-date) do NOT raise.
    """


VALID_MODES: tuple[WritebackMode, ...] = ("none", "direct", "pull-request")
WRITEBACK_BRANCH = "flywheel/jira-key-writeback"
# Direct mode pushes straight to the default branch; [skip ci] avoids the
# redundant self-triggered sync run.
COMMIT_MESSAGE = "chore(sync): write jira_key for synced stories [skip ci]"
# PR mode must NOT carry [skip ci] on the branch commits: it suppresses
# workflow creation entirely, so required checks never report ("Expected"
# forever) and branch protection blocks the merge.
# Job-level skips (path filters) conclude `skipped` and DO satisfy required
# checks; absent checks do not. The [skip ci] moves to the squash-merge
# subject (written by writeback_merge) instead, keeping the default branch quiet.
COMMIT_MESSAGE_PR = "chore(sync): write jira_key for synced stories"
SQUASH_MERGE_SUBJECT = "chore(sync): jira_key writeback [skip ci]"
PR_TITLE = "chore(sync): jira_key writeback [automated]"
# The label the skeleton's writeback-merge workflow selects PRs by.
WRITEBACK_LABEL = "writeback"
PR_BODY = (
    "Automated PR from Flywheel sync — writes back generated `jira_key` "
    "frontmatter values that were assigned during Jira ticket creation or "
    "deduplication.\n\n"
    "This PR is safe to merge without review; it contains only frontmatter "
    "metadata changes (no logic, no tests, no behavior change).\n\n"
    "---\n"
    "_Created by the Flywheel sync workflow in `pull-request` writeback mode._"
)


def validate_writeback_mode(mode: str) -> WritebackMode:
    """Validate and return a writeback mode string.

    Raises ValueError if the mode is not one of the supported values.
    """
    if mode not in VALID_MODES:
        raise ValueError(
            f"Invalid writeback mode '{mode}'. Supported modes: {', '.join(VALID_MODES)}"
        )
    # Cast is safe: the `in` check above guarantees mode is one of the valid literals
    if mode == "none":
        return "none"
    elif mode == "direct":
        return "direct"
    else:
        return "pull-request"


def _run_git(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run a git command and return the result."""
    cmd = ["git"] + args
    logger.debug("Running: %s", " ".join(cmd))
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )


def _run_git_checked(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run a git command and raise WritebackError if it fails.

    Every git step in a needed writeback must be checked; a discarded result is
    exactly the defect this module was hardened against.
    """
    result = _run_git(args, cwd=cwd)
    if result.returncode != 0:
        step = "git " + " ".join(args)
        raise WritebackError(f"{step} failed: {result.stderr.strip() or result.stdout.strip()}")
    return result


def _has_uncommitted_changes(stories_dir: str, cwd: Path | None = None) -> bool:
    """Check if there are uncommitted changes in the stories directory.

    Both the worktree and the index are consulted: the epic-marker rename
    (``epic.md`` -> ``<KEY>.md``) is performed with ``git mv``, so it lands in
    the index and is invisible to an unstaged-only diff.
    """
    unstaged = _run_git(["diff", "--quiet", stories_dir], cwd=cwd)
    if unstaged.returncode != 0:
        return True
    staged = _run_git(["diff", "--cached", "--quiet", stories_dir], cwd=cwd)
    return staged.returncode != 0


def _get_current_branch(cwd: Path | None = None) -> str:
    """Get the name of the current git branch."""
    result = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=cwd)
    return result.stdout.strip()


def _get_default_branch(cwd: Path | None = None) -> str:
    """Get the default branch (main or master) from remote."""
    result = _run_git(["symbolic-ref", "refs/remotes/origin/HEAD", "--short"], cwd=cwd)
    if result.returncode == 0:
        return result.stdout.strip().removeprefix("origin/")
    return "main"


def _existing_writeback_pr(cwd: Path | None = None) -> str | None:
    """Check if an open PR already exists for the writeback branch.

    Returns the PR URL if found, None otherwise.
    """
    result = subprocess.run(
        ["gh", "pr", "list", "--head", WRITEBACK_BRANCH, "--state", "open", "--json", "url"],
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )
    if result.returncode != 0:
        logger.debug("gh pr list failed: %s", result.stderr)
        return None

    import json

    try:
        prs: list[dict[str, str]] = json.loads(result.stdout)
        if prs:
            url: str = prs[0]["url"]
            return url
    except (json.JSONDecodeError, KeyError, IndexError):
        pass
    return None


def execute_writeback(
    mode: WritebackMode,
    stories_dir: str,
    dry_run: bool = False,
    cwd: Path | None = None,
) -> bool:
    """Execute the writeback strategy for modified story files.

    Assumes that jira_key values have already been written to the story files
    on disk by write_jira_key_to_frontmatter(). This function handles the git
    commit + push/PR step.

    Args:
        mode: The writeback mode to use.
        stories_dir: Relative path to the stories directory.
        dry_run: If True, log actions without executing them.
        cwd: Working directory (defaults to current directory).

    Returns:
        True if changes were committed/pushed, False otherwise.
    """
    if mode == "none":
        logger.info("Writeback mode is 'none' — skipping git commit/push.")
        return False

    if not _has_uncommitted_changes(stories_dir, cwd=cwd):
        logger.info("No jira_key writebacks needed — no story files changed.")
        return False

    if dry_run:
        logger.info("[DRY RUN] Would commit jira_key writebacks in '%s' mode.", mode)
        return False

    if mode == "direct":
        return _execute_direct(stories_dir, cwd=cwd)
    elif mode == "pull-request":
        return _execute_pull_request(stories_dir, cwd=cwd)
    else:
        logger.error("Unexpected writeback mode: %s", mode)
        return False


def _configure_git_identity(cwd: Path | None = None) -> None:
    """Set the bot identity used for writeback commits."""
    _run_git_checked(["config", "user.name", "github-actions[bot]"], cwd=cwd)
    _run_git_checked(
        ["config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com"],
        cwd=cwd,
    )


def _execute_direct(stories_dir: str, cwd: Path | None = None) -> bool:
    """Direct mode: commit and push to the current branch.

    Raises WritebackError if any step fails — the caller (a needed writeback)
    must not silently swallow a failed commit/push.
    """
    logger.info("Writeback mode 'direct' — committing and pushing to current branch.")

    _configure_git_identity(cwd=cwd)
    _run_git_checked(["add", stories_dir], cwd=cwd)
    _run_git_checked(["commit", "-m", COMMIT_MESSAGE], cwd=cwd)
    _run_git_checked(["push"], cwd=cwd)

    logger.info("Direct writeback committed and pushed successfully.")
    return True


def _dirty_story_files(stories_dir: str, cwd: Path | None = None) -> list[tuple[str, bool]]:
    """Return (path, is_deleted) for every changed file under stories_dir.

    Uses `git status --porcelain`, which lists tracked modifications, staged
    changes, and untracked files relative to the repo root. A rename entry
    yields *both* sides — the destination as content and the source as a
    deletion — so an epic-marker rename is reproduced as a rename in the
    writeback worktree instead of leaving the old marker behind (two markers in
    one epic directory is a fail-loud condition for epic discovery).
    """
    result = _run_git_checked(["status", "--porcelain", "--", stories_dir], cwd=cwd)
    changed: list[tuple[str, bool]] = []
    for line in result.stdout.splitlines():
        if not line.strip():
            continue
        status, path = line[:2], line[3:]
        old_path: str | None = None
        if " -> " in path:  # rename/copy: destination plus the vacated source
            old_raw, path = path.split(" -> ", 1)
            if "R" in status:
                old_path = old_raw.strip().strip('"')
        path = path.strip().strip('"')
        is_deleted = "D" in status
        changed.append((path, is_deleted))
        if old_path:
            changed.append((old_path, True))
    return changed


def _ensure_writeback_label(cwd: Path | None = None) -> None:
    """Create the ``writeback`` label idempotently; a failure only warns.

    ``gh pr create --label`` fails the whole call when the label is missing, and
    the label is what lets the skeleton's ``writeback-merge`` workflow land the PR.
    """
    result = subprocess.run(
        [
            "gh",
            "label",
            "create",
            WRITEBACK_LABEL,
            "--color",
            "ededed",
            "--description",
            "Loop bookkeeping PR merged by the writeback-merge workflow",
            "--force",
        ],
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )
    if result.returncode != 0:
        logger.warning(
            "Could not ensure the '%s' label exists: %s",
            WRITEBACK_LABEL,
            result.stderr.strip() or result.stdout.strip(),
        )


def _create_writeback_pr(default_branch: str, cwd: Path | None = None) -> None:
    """Open a ``writeback``-labelled PR for the writeback branch, or label the open one.

    Never merges or arms auto-merge: the skeleton's ``writeback-merge`` workflow
    merges the PR as the loop app once its required checks are green. Raises
    WritebackError if PR creation fails.
    """
    existing_pr = _existing_writeback_pr(cwd=cwd)
    if existing_pr:
        logger.info(
            "Existing writeback PR found — updated with new commits: %s",
            existing_pr,
        )
        _ensure_writeback_label(cwd=cwd)
        # Idempotent: `--add-label` on a PR that already carries the label is a no-op.
        labelled = subprocess.run(
            ["gh", "pr", "edit", existing_pr, "--add-label", WRITEBACK_LABEL],
            capture_output=True,
            text=True,
            cwd=cwd,
            check=False,
        )
        if labelled.returncode != 0:
            logger.warning(
                "Could not label writeback PR %s '%s': %s",
                existing_pr,
                WRITEBACK_LABEL,
                labelled.stderr.strip() or labelled.stdout.strip(),
            )
        return

    _ensure_writeback_label(cwd=cwd)
    pr_result = subprocess.run(
        [
            "gh",
            "pr",
            "create",
            "--base",
            default_branch,
            "--head",
            WRITEBACK_BRANCH,
            "--title",
            PR_TITLE,
            "--body",
            PR_BODY,
            "--label",
            WRITEBACK_LABEL,
        ],
        capture_output=True,
        text=True,
        cwd=cwd,
        check=False,
    )
    if pr_result.returncode != 0:
        raise WritebackError(
            f"gh pr create failed: {pr_result.stderr.strip() or pr_result.stdout.strip()}"
        )
    created_pr = pr_result.stdout.strip()
    logger.info("Writeback PR created: %s", created_pr)


def _execute_pull_request(stories_dir: str, cwd: Path | None = None) -> bool:
    """Pull-request mode: commit to writeback branch and open/update a PR.

    Uses an isolated `git worktree` checked out fresh from ``origin/<default>``
    each run — the main working tree is never stashed, checked out, or rebased,
    so there is no stash/rebase choreography to leave residue or a detached HEAD.
    The writeback content is fully regenerable, so branching fresh from the
    default branch and force-with-lease pushing is sufficient. Raises
    WritebackError on any failed step; returns False only for the benign
    "already up to date" no-op.
    """
    logger.info(
        "Writeback mode 'pull-request' — committing to branch '%s' and opening/updating PR.",
        WRITEBACK_BRANCH,
    )

    _configure_git_identity(cwd=cwd)

    default_branch = _get_default_branch(cwd=cwd)
    repo_root = cwd if cwd is not None else Path.cwd()

    # Bring the default branch (and any existing writeback branch) up to date so
    # the worktree base and the force-with-lease check are accurate.
    _run_git_checked(["fetch", "origin", default_branch], cwd=cwd)
    remote_check = _run_git_checked(["ls-remote", "--heads", "origin", WRITEBACK_BRANCH], cwd=cwd)
    if remote_check.stdout.strip():
        _run_git_checked(["fetch", "origin", WRITEBACK_BRANCH], cwd=cwd)

    # Snapshot the working-tree content of the changed story files before we
    # touch anything — this is the intended final writeback content.
    changed = _dirty_story_files(stories_dir, cwd=cwd)
    snapshot: dict[str, bytes | None] = {}
    for rel_path, is_deleted in changed:
        if is_deleted:
            snapshot[rel_path] = None
        else:
            snapshot[rel_path] = (repo_root / rel_path).read_bytes()

    worktree_dir = Path(tempfile.mkdtemp(prefix="flywheel-writeback-")) / "wt"
    try:
        # Fresh writeback branch based on the current default branch (no rebase).
        _run_git_checked(
            [
                "worktree",
                "add",
                "--force",
                "-B",
                WRITEBACK_BRANCH,
                str(worktree_dir),
                f"origin/{default_branch}",
            ],
            cwd=cwd,
        )

        # Reproduce the working-tree story changes inside the isolated worktree.
        for rel_path, content in snapshot.items():
            target = worktree_dir / rel_path
            if content is None:
                if target.exists():
                    target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)

        _run_git_checked(["add", "--all", "--", stories_dir], cwd=worktree_dir)

        staged = _run_git(["diff", "--cached", "--quiet", "--", stories_dir], cwd=worktree_dir)
        if staged.returncode == 0:
            logger.info("Writeback branch already up to date — no commit needed.")
            return False

        _run_git_checked(["commit", "-m", COMMIT_MESSAGE_PR], cwd=worktree_dir)
        _run_git_checked(
            ["push", "--force-with-lease", "origin", WRITEBACK_BRANCH],
            cwd=worktree_dir,
        )

        _create_writeback_pr(default_branch, cwd=cwd)
    finally:
        # Always detach the worktree so the main checkout is left pristine.
        removed = _run_git(["worktree", "remove", "--force", str(worktree_dir)], cwd=cwd)
        if removed.returncode != 0:
            logger.warning("Could not remove writeback worktree: %s", removed.stderr)
        shutil.rmtree(worktree_dir.parent, ignore_errors=True)

    # The writeback content is now committed on the writeback branch, so the
    # working-tree copy can be restored to leave the main checkout clean. This
    # is safe (not a discard) — the changes are preserved in the pushed commit.
    unstage = _run_git(["reset", "-q", "HEAD", "--", stories_dir], cwd=cwd)
    if unstage.returncode != 0:
        logger.warning("Could not unstage story changes after writeback: %s", unstage.stderr)
    restore = _run_git(["checkout", "--", stories_dir], cwd=cwd)
    if restore.returncode != 0:
        logger.warning("Could not restore working tree after writeback: %s", restore.stderr)

    logger.info("Pull-request writeback completed successfully.")
    return True
