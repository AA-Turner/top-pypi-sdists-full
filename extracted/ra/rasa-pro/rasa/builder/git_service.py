"""Git service for handling version control operations in Rasa builder."""

import asyncio
import os
import subprocess
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional

import structlog

from rasa.builder._process_group import run_process_group
from rasa.builder.commit_authors import (
    STUDIO_APP_EMAIL,
    STUDIO_APP_NAME,
    StudioUser,
    commit_identity_env,
    commit_info_for,
    commit_message,
)
from rasa.builder.config import (
    BUILDER_GITIGNORE_ENTRIES,
    BUILDER_KEPT_FOLDERS,
    EVAL_RESULTS_FOLDER,
)
from rasa.builder.models import (
    CommitDiffWithContentsResponse,
    CommitFileContents,
    GitCommitInfo,
)
from rasa.builder.secret_scan import SecretFinding, scan_files
from rasa.builder.thread_runner import complete_to_thread
from rasa.shared.project_structure import resolve_default_models_path

structlogger = structlog.get_logger()

GITIGNORE_FILE = ".gitignore"
BUILDER_GITIGNORE_HEADER = "# Added by Rasa Bot Builder"

MODEL_TAG_PREFIX = "model/"
SYNC_REF_PREFIX = "refs/remote-sync/"
# The subject goes last because it may itself contain `|`.
_COMMIT_FORMAT = (
    "--format=%H|%an|%ae|%at"
    "|%(trailers:key=Co-authored-by,valueonly,separator=%x2C)|%s"
)


def sync_ref(local_branch: str) -> str:
    """Return the ref that records the last commit synced with the remote."""
    return f"{SYNC_REF_PREFIX}{local_branch}"


def _parse_paths_by_sha(log_output: str) -> Dict[str, List[str]]:
    """Parse `log -z --format=%x00%H --name-only` into the paths of each commit."""
    tokens = log_output.split("\0")
    paths_by_sha: Dict[str, List[str]] = {}
    current: List[str] = []
    after_sha = False
    for index, token in enumerate(tokens):
        if not token:
            continue
        if tokens[index - 1] == "":
            current = paths_by_sha.setdefault(token, [])
            after_sha = True
        else:
            current.append(token[1:] if after_sha and token[0] == "\n" else token)
            after_sha = False
    return paths_by_sha


# The builder's own commits, such as the project template, a restore or a merge,
# are written as Rasa.
DEFAULT_COMMIT_INFO = GitCommitInfo(
    author=STUDIO_APP_NAME, email=STUDIO_APP_EMAIL, message="Agent data updated"
)


def _git_clean_args() -> List[str]:
    """Build the `git clean` arguments that keep `BUILDER_KEPT_FOLDERS`.

    `-x` also removes ignored files, which is where the kept folders live, so each
    one needs its own `-e` to survive.
    """
    exclusions = [arg for folder in BUILDER_KEPT_FOLDERS for arg in ("-e", folder)]
    return ["clean", "-fdx", *exclusions]


def _run_git_process(
    cmd: List[str],
    cwd: Path,
    env: Optional[Dict[str, str]],
    stdin: Optional[bytes],
    timeout: Optional[float],
) -> "subprocess.CompletedProcess[bytes]":
    """Run a git command and capture its output as bytes.

    A command with a timeout talks to a remote. It runs in its own process
    group, so that a timeout also kills the helpers git started for it.
    """
    if timeout is not None:
        return run_process_group(cmd, cwd, env, timeout, stdin)
    return subprocess.run(
        cmd, cwd=cwd, env=env, input=stdin, check=False, capture_output=True
    )


class GitOperationInProgressError(Exception):
    """Raised when a git operation is requested while another is in progress."""

    pass


class CommitNotFoundError(Exception):
    """Raised when a commit is not found in the repository."""

    pass


class SecretInCommitError(Exception):
    """Raised when a commit is refused because a staged file holds a secret.

    The changes are unstaged and stay in the working tree as they were.
    """

    def __init__(self, findings: List[SecretFinding]) -> None:
        """Create the error, its message joining the messages of `findings`."""
        self.findings = findings
        super().__init__(" ".join(finding.message() for finding in findings))


class GitService:
    """Service for handling Git operations within the Rasa builder architecture."""

    def __init__(self, project_folder: str) -> None:
        """Initialize GitService with project folder.

        Args:
            project_folder: Path to the project folder
        """
        self.project_folder = Path(project_folder)
        self.git_dir = self.project_folder / ".git"
        # Cache for commit info since commits are immutable
        self._commit_info_cache: Dict[str, Dict[str, Any]] = {}
        # Lock to prevent parallel conflicting operations
        self._operation_lock = asyncio.Lock()

    @asynccontextmanager
    async def git_operation(self) -> AsyncIterator[None]:
        """Context manager for git operations that modify the filesystem.

        Ensures only one operation runs at a time. Use this to protect operations
        that involve both file system changes and git commits as an atomic unit.

        Raises:
            GitOperationInProgressError: If another operation is in progress

        Yields:
            None

        Example:
            async with git_service.git_operation():
                # Write files
                # Commit changes
        """
        # Use wait_for with short timeout to atomically check and acquire the lock
        # This prevents the race condition where two coroutines both pass the
        # locked() check before either acquires the lock
        try:
            await asyncio.wait_for(self._operation_lock.acquire(), timeout=0.001)
        except asyncio.TimeoutError:
            raise GitOperationInProgressError(
                "A git operation is already in progress. "
                "Please wait for it to complete before starting another operation."
            )

        try:
            yield
        finally:
            self._operation_lock.release()

    def git_exists(self) -> bool:
        """Check if Git is initialized."""
        return self.git_dir.exists()

    def init_repo(self) -> None:
        """Initialize Git repository in project folder."""
        if self.git_dir.exists():
            return

        structlogger.info(
            "git_service.init_repository", project_folder=str(self.project_folder)
        )

        self._initialize_git_repository()
        self._setup_git_configuration()
        self._create_gitignore()

        structlogger.info(
            "git_service.repo_initialized", project_folder=str(self.project_folder)
        )

    def _initialize_git_repository(self) -> None:
        """Initialize the Git repository and create main branch."""
        self.run_git_command_sync(["init"])
        self.run_git_command_sync(["checkout", "-b", "main"])

    def _setup_git_configuration(self) -> None:
        """Set up basic Git configuration if not already set."""
        self._set_git_config_if_missing("user.name", DEFAULT_COMMIT_INFO.author)
        self._set_git_config_if_missing("user.email", DEFAULT_COMMIT_INFO.email)

    def _set_git_config_if_missing(self, config_key: str, default_value: str) -> None:
        """Set Git configuration if not already set."""
        try:
            self.run_git_command_sync(["config", config_key])
        except subprocess.CalledProcessError:
            self.run_git_command_sync(["config", config_key, default_value])

    def _create_gitignore(self) -> None:
        """Create .gitignore file for the project."""
        gitignore = self.project_folder / ".gitignore"
        if not gitignore.exists():
            entries = [*BUILDER_GITIGNORE_ENTRIES, "*.pyc", "__pycache__/"]
            gitignore.write_text("\n".join(entries) + "\n")

    def restore_tracked_gitignore(self) -> None:
        """Bring back the committed `.gitignore`, discarding local edits to it.

        For a project whose `.gitignore` was deleted from the working tree but is
        tracked, such as after a backup restore. Keeps the repository's own lines
        instead of leaving only the builder entries. Does nothing when `.gitignore`
        is not tracked or the repository has no commit yet.
        """
        try:
            tracked = self.run_git_command_sync(
                ["ls-files", "--", ".gitignore"], check_output=True
            )
            if tracked and tracked.strip():
                self.run_git_command_sync(["checkout", "HEAD", "--", ".gitignore"])
        except subprocess.CalledProcessError:
            # already logged by `run_git_command_sync`; the ensure call that follows
            # still writes the builder entries
            pass

    def commit_builder_gitignore_entries(self) -> None:
        """Add missing builder entries to `.gitignore` and commit them.

        Entries added to `BUILDER_GITIGNORE_ENTRIES` later (such as `builds/`) are
        appended to existing projects on open. Left uncommitted, they block
        publishing a branch to `main`. Only a `.gitignore` change that adds nothing
        but builder entries is committed, so a user's own edits stay theirs to
        save. Nothing is committed while other changes are staged, so no one
        else's staged changes end up in the commit; it is retried on the next
        call. A git failure is logged, never raised, so opening a workspace cannot
        fail on it.
        """
        try:
            if not self.git_dir.exists():
                return

            self.ensure_builder_gitignore_entries()
            if not self._has_only_builder_gitignore_changes():
                return
            if self._has_staged_changes_sync():
                structlogger.warning(
                    "git_service.commit_builder_gitignore_skipped_staged_changes",
                    project_folder=self.project_folder.as_posix(),
                )
                return

            self.run_git_command_sync(["add", GITIGNORE_FILE])
            self.commit_index_as_builder("Ignore builder folders")
            structlogger.info(
                "git_service.builder_gitignore_committed",
                project_folder=self.project_folder.as_posix(),
            )
        except Exception as e:
            structlogger.warning(
                "git_service.commit_builder_gitignore_failed",
                error=str(e),
                project_folder=self.project_folder.as_posix(),
            )

    def untrack_eval_results(self) -> None:
        """Stop tracking `eval/results/` and commit the removal.

        Builders created before `eval/results/` was ignored committed it with
        `git add .`. Ignoring alone does not untrack files git already tracks, so
        they are removed from the index and the removal is committed; the files
        stay on disk. Run after `commit_builder_gitignore_entries`, which adds the
        ignore rule. The untrack only runs when nothing else is staged, so no one
        else's staged changes end up in the commit; otherwise it is skipped and
        retried on the next call. A git failure is logged, never raised, so
        opening a workspace cannot fail on it.
        """
        try:
            if not self.git_dir.exists():
                return

            results_path = EVAL_RESULTS_FOLDER.rstrip("/")
            if not self._is_tracked(results_path):
                return
            if self._has_staged_changes_sync():
                structlogger.warning(
                    "git_service.untrack_eval_results_skipped_staged_changes",
                    project_folder=self.project_folder.as_posix(),
                )
                return

            self.run_git_command_sync(["rm", "-r", "--cached", "--quiet", results_path])
            self.commit_index_as_builder(f"Stop tracking {results_path}")
            structlogger.info(
                "git_service.eval_results_untracked",
                project_folder=self.project_folder.as_posix(),
            )
        except Exception as e:
            structlogger.warning(
                "git_service.untrack_eval_results_failed",
                error=str(e),
                project_folder=self.project_folder.as_posix(),
            )

    def _is_tracked(self, path: str) -> bool:
        """Return whether git tracks `path` or any file under it."""
        tracked = self.run_git_command_sync(["ls-files", "--", path], check_output=True)
        return bool(tracked and tracked.strip())

    def _has_staged_changes_sync(self) -> bool:
        """Return whether the index differs from `HEAD`."""
        staged = self.run_git_command_sync(
            ["diff", "--cached", "--name-only"], check_output=True
        )
        return bool(staged and staged.strip())

    def _has_only_builder_gitignore_changes(self) -> bool:
        """Return whether `.gitignore`'s unstaged change only adds builder entries.

        Lines written by `ensure_builder_gitignore_entries` (the header, blank
        lines, and `BUILDER_GITIGNORE_ENTRIES`) count as builder entries. Any
        removed line or other added line means the user edited the file too.
        """
        if not self._is_tracked(GITIGNORE_FILE):
            return False
        diff = self.run_git_command_sync(
            ["diff", "--unified=0", "--", GITIGNORE_FILE], check_output=True
        )
        allowed_lines = {"", BUILDER_GITIGNORE_HEADER, *BUILDER_GITIGNORE_ENTRIES}
        added_lines = []
        for line in (diff or "").splitlines():
            if line.startswith(("+++", "---")):
                continue
            if line.startswith("-"):
                return False
            if line.startswith("+"):
                added_lines.append(line[1:].strip())
        return bool(added_lines) and all(line in allowed_lines for line in added_lines)

    def commit_index_as_builder(self, message: str) -> None:
        """Commit the index with the builder as author and committer.

        Args:
            message: The commit message.

        Raises:
            subprocess.CalledProcessError: If git refuses the commit, such as
                when nothing is staged.
        """
        # A plain commit, not `commit -- <paths>`: with paths git takes the
        # content from the working tree and tracks untracked files again.
        author = DEFAULT_COMMIT_INFO.author
        email = DEFAULT_COMMIT_INFO.email
        self.run_git_command_sync(
            [
                "-c",
                f"user.name={author}",
                "-c",
                f"user.email={email}",
                "commit",
                "-m",
                message,
                "--author",
                f"{author} <{email}>",
            ]
        )

    def ensure_builder_gitignore_entries(self) -> None:
        """Ensure the builder's folders (`BUILDER_GITIGNORE_ENTRIES`) are ignored.

        This is important for cloned repositories where init_repo() returns
        early because .git already exists. We need to ensure internal builder
        directories don't get committed even if the cloned repo's .gitignore
        doesn't have them.
        """
        gitignore_path = self.project_folder / GITIGNORE_FILE

        # Required entries for builder operation
        required_entries = set(BUILDER_GITIGNORE_ENTRIES)

        # Read existing gitignore if it exists
        content = ""
        existing_entries = set()
        if gitignore_path.exists():
            content = gitignore_path.read_text()
            existing_entries = {
                line.strip() for line in content.splitlines() if line.strip()
            }

        # Check what's missing
        missing_entries = required_entries - existing_entries

        if missing_entries:
            # Append missing entries
            with gitignore_path.open("a") as f:
                if existing_entries and not content.endswith("\n"):
                    f.write("\n")
                f.write(f"\n{BUILDER_GITIGNORE_HEADER}\n")
                for entry in sorted(missing_entries):
                    f.write(f"{entry}\n")

            structlogger.info(
                "git_service.gitignore_entries_added",
                entries=sorted(missing_entries),
            )

    async def commit_changes(self, commit_info: GitCommitInfo) -> str:
        """Create Git commit and return commit SHA.

        Args:
            commit_info: Information about the commit

        Returns:
            Commit SHA of the created commit

        Raises:
            GitOperationInProgressError: If another operation is in progress
        """
        async with self.git_operation():
            return await self._commit_changes_internal(commit_info)

    async def _commit_changes_internal(self, commit_info: GitCommitInfo) -> str:
        """Internal commit implementation (assumes lock is already held).

        Args:
            commit_info: Information about the commit

        Returns:
            Commit SHA of the created commit

        Raises:
            SecretInCommitError: If a staged file holds a secret.
        """
        await self._stage_all_changes()

        if not await self._has_staged_changes():
            structlogger.info("git_service.no_changes_to_commit")
            return await self.get_current_commit_sha()

        await self._unstage_and_raise_if_secrets_staged()
        await self._create_commit(commit_info)
        commit_sha = await self.get_current_commit_sha()

        # The author is a Studio user's name and email, which stay out of the logs.
        structlogger.info("git_service.commit_created", commit_sha=commit_sha)
        return commit_sha

    async def _stage_all_changes(self) -> None:
        """Stage all changes for commit, keeping `eval/results` out of the index.

        A rollback can discard an uncommitted ignore rule, or revert the commit that
        untracked old results. The ignore rule is restored first and the results are
        dropped from the index after staging, so neither case commits them. This
        stays here because workspaces are cached and do not rerun the startup fix.
        """
        try:
            self.ensure_builder_gitignore_entries()
        except OSError as exc:
            structlogger.warning(
                "git_service.ensure_gitignore_before_staging_failed",
                error=str(exc),
            )
        await self.run_git_command(["add", "."])
        await self.run_git_command(
            [
                "rm",
                "-r",
                "--cached",
                "--quiet",
                "--ignore-unmatch",
                EVAL_RESULTS_FOLDER,
            ]
        )

    async def _has_staged_changes(self) -> bool:
        """Check if there are staged changes to commit."""
        try:
            # in this case it is ok if the exit code is not 0
            await self.run_git_command(
                ["diff", "--cached", "--exit-code"], skip_error_logging=True
            )
            return False
        except subprocess.CalledProcessError:
            # in case of an error we assume there are changes not yet committed
            return True

    async def commit_paths_unlocked(
        self, paths: List[str], commit_info: GitCommitInfo
    ) -> str:
        """Commit only `paths`, leaving any other change uncommitted.

        Assumes the caller holds the git operation lock.

        Args:
            paths: Paths relative to the project folder.
            commit_info: Information about the commit.

        Returns:
            Commit SHA of the created commit.

        Raises:
            SecretInCommitError: If one of `paths` holds a secret.
        """
        await self.run_git_command(["add", "--", *paths])
        await self._unstage_and_raise_if_secrets_staged(paths)
        await self._create_commit(commit_info, paths)
        return await self.get_current_commit_sha()

    async def _unstage_and_raise_if_secrets_staged(
        self, paths: Optional[List[str]] = None
    ) -> None:
        """Refuse the commit when a staged file holds a secret.

        Pushed history leaks whatever it holds, so a secret must never be
        committed. Only the index is reset: the working tree keeps every file
        as it was, so the secret can be replaced and the commit retried.

        Args:
            paths: Check and unstage only these paths. All staged files if not
                given.

        Raises:
            SecretInCommitError: If a staged file holds a secret.
        """
        findings = scan_files(await self._read_staged_files(paths))
        if not findings:
            return
        await self.run_git_command(["reset", "-q", *(["--", *paths] if paths else [])])
        structlogger.warning(
            "git_service.commit_refused_secret",
            file_paths=sorted({finding.file_path for finding in findings}),
        )
        raise SecretInCommitError(findings)

    async def _read_staged_files(self, paths: Optional[List[str]]) -> Dict[str, str]:
        """Return the staged text of added and modified files."""
        # Not `run_git_command`, which strips the output and with it the
        # leading spaces of the first path, so ` x.py` would be read as `x.py`.
        listing = await self._execute_git(
            [
                "diff",
                "--cached",
                "--name-only",
                "--diff-filter=ACMR",
                "-z",
                *(["--", *paths] if paths else []),
            ]
        )
        files: Dict[str, str] = {}
        for path in filter(None, listing.decode("utf-8").split("\0")):
            # One byte that is not UTF-8 must not hide a key in the rest of
            # the file, so undecodable bytes are replaced, not the file skipped.
            content = await self._execute_git(["show", f":{path}"])
            files[path] = content.decode("utf-8", errors="replace")
        return files

    async def _create_commit(
        self, commit_info: GitCommitInfo, paths: Optional[List[str]] = None
    ) -> None:
        """Create a commit with author attribution, of `paths` only if given."""
        message = commit_message(commit_info)
        # Set committer identity via env vars to avoid "Committer identity unknown"
        # errors in environments without global git config (e.g., containers).
        # The --author flag only sets the author, not the committer.
        committer_env = {
            "GIT_COMMITTER_NAME": commit_info.author,
            "GIT_COMMITTER_EMAIL": commit_info.email,
        }
        await self.run_git_command(
            [
                "commit",
                "-m",
                message,
                "--allow-empty",
                "--author",
                f"{commit_info.author} <{commit_info.email}>",
                *(["--", *paths] if paths else []),
            ],
            env=committer_env,
        )

    async def get_current_commit_sha(self) -> str:
        """Get current HEAD commit SHA.

        Returns:
            Current HEAD commit SHA, empty string if no commits exist
        """
        try:
            result = await self.run_git_command(
                ["rev-parse", "HEAD"], check_output=True, skip_error_logging=True
            )
            return result.strip() if result else ""
        except subprocess.CalledProcessError:
            # No commits yet
            return ""

    async def is_commit_reachable(self, commit_sha: str) -> bool:
        """Return whether `commit_sha` is HEAD or one of its ancestors.

        Args:
            commit_sha: Full or abbreviated SHA of a commit.

        Returns:
            True if the commit is in the history of the checked-out branch;
            False if it is not, or if it names no commit.
        """
        try:
            await self.run_git_command(
                ["merge-base", "--is-ancestor", "--end-of-options", commit_sha, "HEAD"],
                skip_error_logging=True,
            )
            return True
        except subprocess.CalledProcessError:
            return False

    async def read_file_at_commit(self, commit_sha: str, path: str) -> bytes:
        """Return the exact content of `path` in commit `commit_sha`.

        Args:
            commit_sha: SHA of the commit.
            path: Path relative to the repository root.

        Returns:
            The file content, unstripped and undecoded.

        Raises:
            subprocess.CalledProcessError: If the commit or the file is missing.
        """
        return await self._execute_git(
            ["show", f"{commit_sha}:{path}"], skip_error_logging=True
        )

    async def merge_texts(self, base: str, ours: str, theirs: str) -> Optional[str]:
        """Merge two edits of one text line by line, as `git merge` merges a file.

        Edits of the same or adjacent lines overlap. The same edit made on both
        sides does not. Nothing in the repository is read or changed.

        Args:
            base: The text both edits started from.
            ours: One edited text.
            theirs: The other edited text.

        Returns:
            The text with both edits, or `None` if the edits overlap.

        Raises:
            subprocess.CalledProcessError: If git fails to merge the texts.
        """
        with tempfile.TemporaryDirectory() as folder:
            paths = []
            for name, text in (("ours", ours), ("base", base), ("theirs", theirs)):
                file = Path(folder) / name
                file.write_bytes(text.encode("utf-8"))
                paths.append(file.as_posix())
            try:
                merged = await self._execute_git(
                    ["merge-file", "--stdout", "--", *paths], skip_error_logging=True
                )
            except subprocess.CalledProcessError as exc:
                # Exit codes 1 to 127 count the conflicts; higher ones are errors.
                if 0 < exc.returncode < 128:
                    return None
                raise
        return merged.decode("utf-8")

    async def archive_commit(self, commit_sha: str) -> bytes:
        """Return the files of `commit_sha` as an uncompressed tar archive.

        Args:
            commit_sha: SHA of the commit to archive.

        Returns:
            The tar archive produced by `git archive`.

        Raises:
            subprocess.CalledProcessError: If `commit_sha` names no commit.
        """
        return await self._execute_git(
            ["archive", "--format=tar", "--end-of-options", commit_sha]
        )

    async def get_commit_history(
        self, limit: int = 50, since: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get Git commit history.

        Args:
            limit: Maximum number of commits to return
            since: A commit SHA. When given, only the non-merge commits that
                `since..HEAD` adds are returned. The caller must have validated
                it as a commit.

        Returns:
            List of commit information dictionaries
        """
        range_args = (
            [f"{since}..{await self.get_current_commit_sha()}", "--no-merges"]
            if since
            else []
        )
        git_log_output = await self._get_git_log_output(limit, range_args)
        if not git_log_output:
            return []

        return self._parse_commit_log(git_log_output)

    async def get_changed_paths(self, commit_shas: List[str]) -> Dict[str, List[str]]:
        """Return the paths that each of `commit_shas` changed, by commit SHA."""
        if not commit_shas:
            return {}
        output = await self._execute_git(
            ["log", "-z", "--format=%x00%H", "--name-only", "--no-walk", *commit_shas]
        )
        return _parse_paths_by_sha(output.decode("utf-8", errors="replace"))

    async def is_commit(self, revision: str) -> bool:
        """Return whether `revision` names a commit in the repository."""
        return await self.answers_yes(
            ["rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}"]
        )

    async def answers_yes(self, args: List[str], stdin: Optional[bytes] = None) -> bool:
        """Run a git command that exits 0 for yes and 1 for no.

        Raises:
            subprocess.CalledProcessError: If git exits with another code.
        """
        try:
            await self.run_git_command(args, skip_error_logging=True, stdin=stdin)
        except subprocess.CalledProcessError as error:
            if error.returncode != 1:
                raise
            return False
        return True

    async def _get_git_log_output(
        self, limit: int, range_args: Optional[List[str]] = None
    ) -> Optional[str]:
        """Get raw git log output."""
        try:
            return await self.run_git_command(
                ["log", "--oneline", _COMMIT_FORMAT, f"-{limit}", *(range_args or [])],
                check_output=True,
            )
        except subprocess.CalledProcessError:
            # No commits yet
            return None

    def _parse_commit_log(self, git_log_output: str) -> List[Dict[str, Any]]:
        """Parse git log output into commit dictionaries."""
        commits = []
        for line in git_log_output.strip().split("\n"):
            if not line:
                continue

            commit_data = self._parse_commit_line(line)
            if commit_data:
                commits.append(commit_data)

        return commits

    def _parse_commit_line(self, line: str) -> Optional[Dict[str, Any]]:
        """Parse a single commit line into a commit dictionary."""
        try:
            sha, author, email, timestamp, co_authored_by, message = line.split("|", 5)
            return {
                "sha": sha,
                "short_sha": sha[:7],
                "author": author,
                "email": email,
                "timestamp": int(timestamp),
                "co_authored_by": co_authored_by or None,
                "message": message,
            }
        except ValueError:
            # Skip malformed lines
            return None

    async def rollback_to_commit(
        self, commit_sha: str, author: Optional[StudioUser] = None
    ) -> str:
        """Create a new commit that restores the repository to the given commit.

        The new commit has the files of ``commit_sha`` and the current HEAD as
        its parent, so history is kept. It is built from the target's tree
        rather than by reverting each later commit, because `git revert`
        refuses merge commits, such as the one a push to a repository with its
        own history creates. Uncommitted changes and untracked files are
        discarded first, except in the builder's kept folders.

        Args:
            commit_sha: SHA of the commit to restore to
            author: The Studio user who asked for the restore, or None to write
                the commit as Rasa

        Returns:
            The SHA of the new rollback commit

        Raises:
            GitOperationInProgressError: If another operation is in progress
            subprocess.CalledProcessError: If `commit_sha` names no commit
        """
        async with self.git_operation():
            await self.run_git_command(["reset", "--hard", "HEAD"])
            await self.run_git_command(_git_clean_args())

            commit_info = await self.get_commit_info(commit_sha)
            new_sha = await self._commit_tree_on_head(
                commit_sha,
                commit_info_for(author, f"Restore '{commit_info['message']}'"),
            )
            await self.run_git_command(["reset", "--hard", new_sha])

            structlogger.info(
                "git_service.rollback_completed",
                target_commit_sha=commit_sha,
                new_commit_sha=new_sha,
                project_folder=self.project_folder.as_posix(),
            )
            return new_sha

    async def _commit_tree_on_head(
        self, commit_sha: str, commit_info: GitCommitInfo
    ) -> str:
        """Commit the files of `commit_sha` on top of HEAD, without moving HEAD."""
        new_sha = await self.run_git_command(
            [
                "commit-tree",
                f"{commit_sha}^{{tree}}",
                "-p",
                "HEAD",
                "-m",
                commit_message(commit_info),
            ],
            check_output=True,
            env=commit_identity_env(commit_info),
        )
        return str(new_sha)

    async def get_commit_diff_with_contents(
        self, commit_sha: str
    ) -> CommitDiffWithContentsResponse:
        """Get commit diff with contents."""
        # First verify the commit exists
        try:
            if not await self._commit_exists(commit_sha):
                structlogger.error(
                    "git_service.get_commit_diff_with_content_not_found",
                    commit_sha=commit_sha,
                )
                raise CommitNotFoundError(
                    f"Commit {commit_sha} does not exist in this repository"
                )
            parent_sha = await self._get_parent_sha(commit_sha)
            files = await self._get_changed_files(commit_sha)
            file_diffs: dict[str, CommitFileContents] = await self._build_file_diffs(
                files, parent_sha, commit_sha
            )
            return CommitDiffWithContentsResponse(
                files=file_diffs,
            )
        except subprocess.CalledProcessError as e:
            structlogger.error(
                "git_service.get_commit_diff_with_content_failed", error=str(e)
            )
            raise

    async def _build_file_diffs(
        self, files: list[tuple[str, str, str | None]], parent_sha: str, commit_sha: str
    ) -> dict[str, CommitFileContents]:
        file_diffs: dict[str, CommitFileContents] = {}
        for status, old_path, new_path in files:
            path = new_path or old_path

            original_path = None
            modified_path = None
            original: str | None = ""
            modified: str | None = ""

            if not parent_sha or status == "A":
                modified = await self._git_show(commit_sha, path)
                original = self._derive_empty_diff_counterpart(modified)
            elif status.startswith("R"):  # rename
                if status == "R100":
                    original = await self._git_show(parent_sha, old_path)
                    modified = original
                else:
                    original = await self._git_show(parent_sha, old_path)
                    modified = await self._git_show(commit_sha, new_path)
                original_path = old_path
                modified_path = new_path
                status = "R"
            elif status == "D":  # deleted
                original = await self._git_show(parent_sha, old_path)
                modified = self._derive_empty_diff_counterpart(original)
            elif status == "M":  # modified
                original = await self._git_show(parent_sha, old_path)
                modified = await self._git_show(commit_sha, path)
            else:  # others are not supported
                structlogger.error(
                    "git_service.get_commit_diff_with_contents_unsupported_status",
                    status=status,
                    commit_sha=commit_sha,
                    parent_sha=parent_sha,
                    old_path=old_path,
                    new_path=new_path,
                )
                raise ValueError(
                    f"Unsupported status: {status} for file {path} "
                    f"in commit {commit_sha}"
                )
            file_diffs[path] = CommitFileContents(
                status=status,
                content_original=original,
                content_modified=modified,
                path_original=original_path,
                path_modified=modified_path,
            )
        return file_diffs

    def _derive_empty_diff_counterpart(self, content: str | None) -> str | None:
        if content is None:
            return None
        else:
            return ""

    async def _commit_exists(self, commit_sha: str) -> bool:
        """Check if a commit exists in the repository."""
        try:
            await self.run_git_command(
                ["cat-file", "-e", commit_sha], check_output=False
            )
            return True
        except subprocess.CalledProcessError:
            return False

    async def _get_parent_sha(self, commit_sha: str) -> str:
        """Get parent SHA of a commit. Returns empty string if no parent exists."""
        try:
            result = await self.run_git_command(
                ["rev-parse", f"{commit_sha}^1"], check_output=True
            )
            return (result or "").strip()
        except subprocess.CalledProcessError:
            # Commit has no parent (initial commit)
            return ""

    async def _get_changed_files(
        self, commit_sha: str
    ) -> List[tuple[str, str, str | None]]:
        """Get changed files for a commit."""
        diff_tree_result = await self.run_git_command(
            [
                "diff-tree",
                "--root",
                "--no-commit-id",
                "--name-status",
                "-r",
                "-M",
                commit_sha,
            ],
            check_output=True,
        )
        if not diff_tree_result:
            return []

        files: list[tuple[str, str, str | None]] = []
        for line in diff_tree_result.strip().splitlines():
            parts = line.split("\t")
            # R0-100, A, M, D
            status = parts[0]
            if status.startswith("R"):  # R0-100 old new
                files.append((status, parts[1], parts[2]))
            else:
                files.append((status, parts[1], None))
        return files

    async def _git_show(self, sha: str, path: str) -> str | None:
        if not sha or not path:
            return ""
        try:
            return await self.run_git_command(
                ["show", f"{sha}:{path}"], check_output=True
            )
        except UnicodeDecodeError:
            # Binary files cannot be decoded
            return None
        except subprocess.CalledProcessError as e:
            structlogger.error(
                "git_service._git_show_failed",
                error=str(e),
                sha=sha,
                path=path,
            )
            raise

    async def _get_commit_info(self, commit_sha: str) -> Dict[str, Any]:
        """Get commit information (author, timestamp, message)."""
        commit_info_output = await self.run_git_command(
            ["show", _COMMIT_FORMAT, "--no-patch", commit_sha],
            check_output=True,
        )

        if not commit_info_output:
            return {}

        return self._parse_commit_line(commit_info_output.strip()) or {}

    async def get_commit_info(self, commit_sha: str) -> Dict[str, Any]:
        """Get info for a specific commit (cached).

        Args:
            commit_sha: SHA of the commit

        Returns:
            Dictionary with commit information copy
        """
        # Check cache first
        if commit_sha in self._commit_info_cache:
            return self._commit_info_cache[commit_sha].copy()

        try:
            commit_info = await self._get_commit_info(commit_sha)
            # Cache the result
            self._commit_info_cache[commit_sha] = commit_info
            return commit_info.copy()
        except subprocess.CalledProcessError as e:
            structlogger.error(
                "git_service.get_commit_info_failed",
                error=str(e),
                commit_sha=commit_sha,
            )
            raise

    async def get_current_branch(self) -> str:
        """Get the current Git branch name.

        Returns:
            Current branch name
        """
        result = await self.run_git_command(
            ["branch", "--show-current"], check_output=True
        )
        return result.strip() if result else "main"

    async def has_uncommitted_changes(self) -> bool:
        """Check if there are uncommitted changes.

        Returns:
            True if there are uncommitted changes, False otherwise
        """
        try:
            # in this case it is ok if the exit code is not 0
            await self.run_git_command(["diff", "--exit-code"], skip_error_logging=True)
            await self.run_git_command(
                ["diff", "--cached", "--exit-code"], skip_error_logging=True
            )
            return False
        except subprocess.CalledProcessError:
            # in case of any error, we assume that there are still
            # uncommitted changes
            return True

    async def discard_uncommitted_changes(self) -> None:
        """Reset the working tree to HEAD, keeping the builder's kept folders.

        Raises:
            GitOperationInProgressError: If another operation is in progress.
            subprocess.CalledProcessError: If git fails, for example with no HEAD.
        """
        async with self.git_operation():
            await self.run_git_command(["reset", "--hard", "HEAD"])
            await self.run_git_command(_git_clean_args())

    async def checkout_branch(
        self, branch_name: str, create_if_not_exists: bool = False
    ) -> None:
        """Checkout a Git branch, handling dirty workspace.

        This method will discard any uncommitted changes to ensure
        the checkout succeeds regardless of workspace state.

        Args:
            branch_name: Name of the branch to checkout
            create_if_not_exists: Whether to create the branch if it doesn't exist

        Raises:
            GitOperationInProgressError: If another operation is in progress
        """
        async with self.git_operation():
            try:
                # First try a regular checkout
                await self.run_git_command(["checkout", branch_name])
                structlogger.info(
                    "git_service.checkout_success",
                    branch_name=branch_name,
                    project_folder=self.project_folder.as_posix(),
                )
            except subprocess.CalledProcessError:
                if create_if_not_exists:
                    # For new branch creation, discard changes and create
                    await self._discard_changes_and_checkout_new(branch_name)
                else:
                    # For existing branch, try discarding changes first
                    await self._discard_changes_and_checkout_existing(branch_name)

    async def _discard_changes_and_checkout_new(self, branch_name: str) -> None:
        """Discard all changes and create a new branch."""
        try:
            # Reset any staged changes
            await self.run_git_command(["reset", "--hard", "HEAD"])
            # Clean untracked files, keeping the builder's kept folders
            await self.run_git_command(_git_clean_args())
            # Create and checkout new branch
            await self.run_git_command(["checkout", "-b", branch_name])
            structlogger.info(
                "git_service.checkout_created_after_cleanup",
                branch_name=branch_name,
                project_folder=self.project_folder.as_posix(),
            )
        except subprocess.CalledProcessError as e:
            structlogger.error(
                "git_service.checkout_new_failed",
                branch_name=branch_name,
                error=str(e),
            )
            raise

    async def _discard_changes_and_checkout_existing(self, branch_name: str) -> None:
        """Discard all changes and checkout existing branch."""
        try:
            # Reset any staged changes
            await self.run_git_command(["reset", "--hard", "HEAD"])
            # Clean untracked files, keeping the builder's kept folders
            await self.run_git_command(_git_clean_args())
            # Try checkout again
            await self.run_git_command(["checkout", branch_name])
            structlogger.info(
                "git_service.checkout_success_after_cleanup",
                branch_name=branch_name,
                project_folder=self.project_folder.as_posix(),
            )
        except subprocess.CalledProcessError as e:
            structlogger.error(
                "git_service.checkout_existing_failed",
                branch_name=branch_name,
                error=str(e),
            )
            raise

    def _is_readonly_command(self, args: List[str]) -> bool:
        """Check if a git command is read-only and safe to run without lock.

        Args:
            args: Git command arguments (without 'git')

        Returns:
            True if the command is read-only and doesn't require a lock
        """
        if not args:
            return False

        command = args[0]

        # Whitelist of read-only commands that are safe without lock
        # Any command NOT in this list will require the lock
        readonly_commands = {
            "show",
            "log",
            "diff",
            "diff-tree",
            "status",
            "branch",
            "rev-parse",
            "ls-files",
            "ls-remote",
            "cat-file",
            "rev-list",
            "for-each-ref",
            "merge-base",
            "ls-tree",
            "archive",
            "check-ignore",
            "config",  # For reading config (writes during init are sync)
        }

        if command in readonly_commands:
            return True

        if command == "fetch":
            return self._is_sync_ref_fetch(args[1:])

        # Special case: 'tag' command can be read-only or write depending on flags
        if command == "tag":
            # Read-only tag operations: -l/--list, --points-at
            # Write operations: -a, -f, -d, -m
            readonly_tag_flags = {"-l", "--list", "--points-at"}
            write_tag_flags = {
                "-a",
                "--annotate",
                "-f",
                "--force",
                "-d",
                "--delete",
                "-m",
            }

            # Check if any flag is present in args
            for arg in args[1:]:
                if arg in readonly_tag_flags:
                    return True
                if arg in write_tag_flags:
                    return False

            # If called with no flags or only value arguments (not in either set),
            # default to requiring lock for safety
            return False

        return False

    @staticmethod
    def _is_sync_ref_fetch(args: List[str]) -> bool:
        """Return True for a fetch that only writes `refs/remote-sync/` refs."""
        if "--no-write-fetch-head" not in args:
            return False
        refspecs = [arg for arg in args if arg.lstrip("+").startswith("refs/")]
        return bool(refspecs) and all(
            refspec.partition(":")[2].startswith("refs/remote-sync/")
            for refspec in refspecs
        )

    async def push_commit(
        self,
        url: str,
        commit_sha: str,
        remote_branch: str,
        env: Dict[str, str],
        timeout: float,
    ) -> None:
        """Push one commit to one branch of `url`, without the git lock.

        The push never forces, and it changes no file, index or branch of the
        checkout, so a commit can run alongside.

        Raises:
            subprocess.CalledProcessError: If the push fails.
            subprocess.TimeoutExpired: If the push runs past `timeout`.
        """
        await self._execute_git(
            [
                "push",
                "--no-recurse-submodules",
                url,
                f"{commit_sha}:refs/heads/{remote_branch}",
            ],
            env=env,
            timeout=timeout,
        )

    async def move_sync_ref(
        self, local_branch: str, commit_sha: str, expected: Optional[str]
    ) -> None:
        """Move the sync ref of `local_branch` to `commit_sha`, without the git lock.

        Git moves it only while it still holds `expected`, or while it does not
        exist when `expected` is None.

        Raises:
            subprocess.CalledProcessError: If the sync ref moved meanwhile.
        """
        await self._execute_git(
            ["update-ref", sync_ref(local_branch), commit_sha, expected or ""]
        )

    async def delete_sync_ref(self, local_branch: str, expected: str) -> None:
        """Delete the sync ref of `local_branch`, without the git lock.

        Git deletes it only while it still holds `expected`.

        Raises:
            subprocess.CalledProcessError: If the sync ref moved meanwhile.
        """
        await self._execute_git(
            ["update-ref", "-d", sync_ref(local_branch), expected],
            skip_error_logging=True,
        )

    async def run_git_command(
        self,
        args: List[str],
        check_output: bool = False,
        skip_error_logging: bool = False,
        env: Optional[Dict[str, str]] = None,
        stdin: Optional[bytes] = None,
        decode_errors: str = "strict",
        timeout: Optional[float] = None,
    ) -> Optional[str]:
        """Run a Git command in the project folder.

        Args:
            args: Git command arguments (without 'git')
            check_output: Whether to return the command output
            skip_error_logging: Whether to ignore errors
            env: Optional environment variables to add to the command
            stdin: Optional input for the command
            decode_errors: How to decode output that is not UTF-8
            timeout: Seconds after which the git process, and every process it
                started, is killed, or None

        Returns:
            Command output if check_output is True, None otherwise

        Raises:
            subprocess.CalledProcessError: If the Git command fails
            subprocess.TimeoutExpired: If the Git command runs past `timeout`
            GitOperationInProgressError: If a non-readonly command is run without lock
            asyncio.CancelledError: If the caller is cancelled. The git process
                is allowed to exit, and its result is handled, before this
                propagates.
        """
        # Ensure lock is held for all commands except known read-only ones
        if not self._is_readonly_command(args) and not self._operation_lock.locked():
            raise GitOperationInProgressError(
                f"Cannot run git command '{args[0]}' without acquiring lock. "
                "If this is a read-only command, add it to the "
                "readonly_commands whitelist. This is a bug in the implementation."
            )

        stdout = await self._execute_git(
            args,
            skip_error_logging=skip_error_logging,
            env=env,
            stdin=stdin,
            timeout=timeout,
        )
        if check_output:
            return stdout.decode("utf-8", errors=decode_errors).strip()
        return None

    async def _execute_git(
        self,
        args: List[str],
        skip_error_logging: bool = False,
        env: Optional[Dict[str, str]] = None,
        stdin: Optional[bytes] = None,
        timeout: Optional[float] = None,
    ) -> bytes:
        """Run a Git command in the project folder and return its raw stdout.

        Callers check the lock; this only runs the process.

        Raises:
            subprocess.CalledProcessError: If the Git command fails
            subprocess.TimeoutExpired: If the Git command runs past `timeout`
        """
        cmd = ["git"] + args

        # Merge custom env with current environment
        process_env = None
        if env is not None:
            process_env = os.environ.copy()
            process_env.update(env)

        # Sanic's Windows selector loop does not implement subprocess transports.
        # Output stays bytes: `git archive` writes binary data.
        async with complete_to_thread(
            _run_git_process, cmd, self.project_folder, process_env, stdin, timeout
        ) as result:
            stdout = result.stdout or b""
            stderr = result.stderr or b""
            try:
                if result.returncode != 0:
                    raise subprocess.CalledProcessError(
                        result.returncode,
                        cmd,
                        stdout.decode("utf-8", errors="replace"),
                        stderr.decode("utf-8", errors="replace"),
                    )

                return stdout
            except subprocess.CalledProcessError as e:
                if not skip_error_logging:
                    structlogger.error(
                        "git_service.command_failed",
                        error=str(e),
                        project_folder=self.project_folder.as_posix(),
                    )
                raise

    def run_git_command_sync(
        self, args: List[str], check_output: bool = False
    ) -> Optional[str]:
        """Run a Git command synchronously (for use in __init__).

        Note: This method is only used during initialization and migration,
        so it bypasses the lock check.

        Args:
            args: Git command arguments (without 'git')
            check_output: Whether to return the command output

        Returns:
            Command output if check_output is True, None otherwise

        Raises:
            subprocess.CalledProcessError: If the Git command fails
        """
        cmd = ["git"] + args

        try:
            if check_output:
                result = subprocess.run(
                    cmd,
                    cwd=self.project_folder,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                return result.stdout
            else:
                subprocess.run(
                    cmd,
                    cwd=self.project_folder,
                    check=True,
                    capture_output=True,
                )
                return None
        except subprocess.CalledProcessError as e:
            structlogger.error(
                "git_service.command_failed",
                error=str(e),
                project_folder=self.project_folder.as_posix(),
            )
            raise

    async def create_model_tag(self, commit_sha: str, model_file_path: str) -> str:
        """Create a git tag linking model to commit.

        Args:
            commit_sha: SHA of the commit the model was trained on
            model_file_path: Path to the trained model file

        Returns:
            The created tag name

        Raises:
            GitOperationInProgressError: If another operation is in progress
        """
        # Extract model name from file path (remove .tar.gz extension)
        model_name = Path(model_file_path).name
        if model_name.endswith(".tar.gz"):
            model_name = model_name[:-7]  # Remove .tar.gz
        elif model_name.endswith(".tar"):
            model_name = model_name[:-4]  # Remove .tar
        else:
            model_name = Path(model_file_path).stem  # Fallback to stem
        tag_name = f"{MODEL_TAG_PREFIX}{model_name}"

        # Create annotated tag with model metadata
        author = await self._get_commit_author(commit_sha)
        timestamp = await self._get_commit_timestamp(commit_sha)

        tag_message = (
            f"Model trained on commit {commit_sha[:8]}\n"
            f"Model file: {model_file_path}\n"
            f"Author: {author}\n"
            f"Timestamp: {timestamp}"
        )

        # Set tagger identity via env vars to avoid "Committer identity unknown"
        # errors in environments without global git config (e.g., containers).
        tagger_env = {
            "GIT_COMMITTER_NAME": DEFAULT_COMMIT_INFO.author,
            "GIT_COMMITTER_EMAIL": DEFAULT_COMMIT_INFO.email,
        }

        # Acquire lock for tag creation (modifies repository)
        async with self.git_operation():
            # Use -f flag to force update if tag already exists (e.g., from retraining)
            await self.run_git_command(
                ["tag", "-f", "-a", tag_name, commit_sha, "-m", tag_message],
                env=tagger_env,
            )

        structlogger.info(
            "git_service.model_tag_created",
            commit_sha=commit_sha,
            model_path=model_file_path,
            tag_name=tag_name,
        )

        return tag_name

    async def get_model_tags(self) -> List[Dict[str, str]]:
        """Get all model tags in the repository.

        Returns:
            List of dictionaries with tag info
        """
        try:
            # Get all tags with the model/ prefix
            result = await self.run_git_command(
                [
                    "tag",
                    "-l",
                    f"{MODEL_TAG_PREFIX}*",
                    "--format=%(refname:short)|%(objectname)|%(contents:subject)",
                ],
                check_output=True,
            )

            if not result:
                return []

            tags = []
            for line in result.strip().split("\n"):
                if not line:
                    continue
                try:
                    tag_name, commit_sha, subject = line.split("|", 2)
                    tags.append(
                        {
                            "tag_name": tag_name,
                            "commit_sha": commit_sha,
                            "model_name": tag_name.replace(MODEL_TAG_PREFIX, ""),
                            "subject": subject,
                        }
                    )
                except ValueError:
                    continue

            return tags
        except subprocess.CalledProcessError:
            return []

    async def get_model_for_commit(self, commit_sha: str) -> Optional[str]:
        """Get model tag for a specific commit.

        Args:
            commit_sha: SHA of the commit

        Returns:
            Model tag name if found, None otherwise
        """
        try:
            # Get tags pointing to this commit
            result = await self.run_git_command(
                ["tag", "--points-at", commit_sha, "--list", f"{MODEL_TAG_PREFIX}*"],
                check_output=True,
            )

            if not result:
                return None

            # Return the first model tag found
            tags = result.strip().split("\n")
            return tags[0] if tags and tags[0] else None

        except subprocess.CalledProcessError:
            return None

    async def _get_commit_timestamp(self, commit_sha: str) -> int:
        """Get timestamp for a commit.

        Args:
            commit_sha: SHA of the commit

        Returns:
            Unix timestamp of the commit
        """
        try:
            result = await self.run_git_command(
                ["show", "--format=%at", "--no-patch", commit_sha], check_output=True
            )
            return int(result.strip()) if result else 0
        except (subprocess.CalledProcessError, ValueError):
            return 0

    async def _get_commit_author(self, commit_sha: str) -> str:
        """Get author for a commit.

        Args:
            commit_sha: SHA of the commit

        Returns:
            Author name of the commit
        """
        try:
            result = await self.run_git_command(
                ["show", "--format=%an", "--no-patch", commit_sha], check_output=True
            )
            return result.strip() if result else "unknown"
        except subprocess.CalledProcessError:
            return "unknown"

    async def load_model_for_commit(self, commit_sha: str) -> Optional[Any]:
        """Try to load an existing model for a specific commit using git tags.

        Args:
            commit_sha: SHA of the commit

        Returns:
            Loaded agent if model exists, None otherwise
        """
        try:
            # Avoid circular import
            from rasa.builder.training_service import try_load_existing_agent

            # Get model tag for this commit
            model_tag = await self.get_model_for_commit(commit_sha)
            if not model_tag:
                return None

            # Extract model name from tag
            model_name = model_tag.replace(MODEL_TAG_PREFIX, "")

            # Look for the model file in the models directory
            models_dir = self.project_folder / resolve_default_models_path(
                self.project_folder
            )
            if not models_dir.exists():
                return None

            # Find model files with this name
            model_files = list(models_dir.glob(f"{model_name}*.tar.gz"))
            if not model_files:
                return None

            # Use the most recent model file with this name
            model_file = max(model_files, key=lambda f: f.stat().st_mtime)

            # Try to load the specific model file
            return await try_load_existing_agent(self.project_folder, model_file)

        except Exception as e:
            structlogger.warning(
                "load_model_for_commit.failed", commit_sha=commit_sha, error=str(e)
            )
            return None


async def link_model_to_commit(
    git_service: GitService, agent: Any, commit_sha: str
) -> None:
    """Link a trained model to its commit SHA using git tags.

    Args:
        git_service: The GitService instance
        agent: The trained agent
        commit_sha: SHA of the commit to link to
    """
    model_file = extract_model_file_path(git_service.project_folder, agent)
    if model_file:
        await git_service.create_model_tag(commit_sha, model_file)


def extract_model_file_path(project_folder: Path, agent: Any) -> Optional[str]:
    """Extract model file path from agent or find latest model.

    Args:
        project_folder: Path to the project folder
        agent: The agent to extract model path from

    Returns:
        Path to the model file if found, None otherwise
    """
    if (
        agent
        and hasattr(agent, "model_metadata")
        and isinstance(agent.model_metadata, dict)
        and agent.model_metadata.get("model_file")
    ):
        return agent.model_metadata["model_file"]
    elif (
        agent
        and hasattr(agent, "_model_metadata")
        and isinstance(agent._model_metadata, dict)
        and agent._model_metadata.get("model_file")
    ):
        return agent._model_metadata["model_file"]
    else:
        # Try to get the latest model file
        from rasa.model import get_latest_model

        return get_latest_model(
            str(project_folder / resolve_default_models_path(project_folder))
        )
