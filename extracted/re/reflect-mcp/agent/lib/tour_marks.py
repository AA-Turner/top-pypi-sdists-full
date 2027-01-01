# @scry.entry
# id: code.tour-marks~7a6867f1
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:tour-mode", "tour-mode", "scope:runtime", "runtime", "topic:redaction", "redaction"]
# summary: >
#   Reads tour mode's config and says which repo and file a path belongs
#   to and whether it may air: public repos and tracks, private repos
#   that override them, the reflect checkout's source path list,
#   worktrees mapped to their repo, gitignored files held, and the
#   config's held_words. Also: Marks,
#   path_airs, cwd_is_public, source_paths, public_tracks, public_repos,
#   private_repos.
# rationale: >
#   The reflect checkout holds source and instance records, so a repo
#   mark alone would publish mail.
# applies: >
#   marking a repo or a track public, changing the public source paths,
#   asking why a file name did not air
# seeded_questions:
#   - "How do I mark a repo public for the tour stream?"
#   - "tour public repo source paths"
# depends_on:
#   - "design.tour-mode-stream~125687f0"
# @scry.entry.end
"""Tour mode's public marks: which repo and file a path belongs to.

Reads ``agent/runtime/tour.yaml``. A repo or a track is public only when
that file marks it, a private repo overrides a public track, and inside
the reflect checkout only the listed source paths are public
(design.tour-mode-stream~125687f0, "What a public stream may carry").
"""
from __future__ import annotations

import fnmatch
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from agent.lib.tour_names import WorkingNames
from agent.lib.tour_private import (
    ConfigError, PrivateRules, absolute, is_within, load_raw, string_list,
)

_NEVER_PARTS = {".git", "__pycache__", "node_modules", "secrets"}


@dataclass(frozen=True)
class Repo:
    root: str
    sources: tuple[str, ...] = ()
    excludes: tuple[str, ...] = ()


def _matches(rel: str, pattern: str) -> bool:
    """``dir/**`` is the whole tree; ``*`` otherwise stays in one folder."""
    if pattern.endswith("/**"):
        return is_within(rel, pattern[:-3])
    return rel.count("/") == pattern.count("/") and fnmatch.fnmatchcase(rel, pattern)


@dataclass
class Marks:
    project_root: Path
    enabled: bool
    public_tracks: frozenset[str]
    public_repos: tuple[Repo, ...]
    private_repos: tuple[str, ...]
    data_tools: tuple[str, ...]
    data_markers: tuple[str, ...]
    air_programs: frozenset[str]
    private: PrivateRules
    held_words: tuple[str, ...] = ()
    # folder holding a .git -> the repo's main root (a worktree maps to
    # its repo; kept so a removed worktree still resolves).
    roots: dict[str, str] = field(default_factory=dict)
    working_names: WorkingNames = field(default_factory=WorkingNames)

    @classmethod
    def load(cls, project_root: Path, roots: dict | None = None) -> "Marks | None":
        """None when there is no config; raises ConfigError when it is bad."""
        data = load_raw(project_root)
        if data is None:
            return None
        base = Path(os.path.realpath(project_root))

        def real(p: str) -> str:
            return os.path.realpath(absolute(p, base))

        repos = []
        for entry in data.get("public_repos") or []:
            if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
                raise ConfigError("each public_repos entry needs a path")
            sources = tuple(string_list(entry, "source_paths"))
            root = real(entry["path"])
            if root == str(base) and not sources:
                raise ConfigError("the reflect checkout needs source_paths")
            repos.append(Repo(root, sources, tuple(string_list(entry, "exclude"))))
        data_cfg = data.get("instance_data") or {}
        if not isinstance(data_cfg, dict):
            raise ConfigError("instance_data must be a mapping")
        enabled = data.get("enabled", False)
        if not isinstance(enabled, bool):
            raise ConfigError("enabled must be true or false")
        return cls(
            project_root=base,
            enabled=enabled,
            public_tracks=frozenset(string_list(data, "public_tracks")),
            public_repos=tuple(repos),
            private_repos=tuple(real(p) for p in string_list(data, "private_repos")),
            data_tools=tuple(string_list(data_cfg, "tools")),
            data_markers=tuple(string_list(data_cfg, "markers")),
            air_programs=frozenset(string_list(data, "air_programs")),
            private=PrivateRules(base, string_list(data, "private_paths")),
            held_words=tuple(string_list(data, "held_words")),
            roots=roots if roots is not None else {},
            working_names=WorkingNames.from_config(data.get("working_names")),
        )

    # ── repos ────────────────────────────────────────────────────────

    def repo_root(self, path: str) -> str | None:
        """The main root of the repo holding ``path`` (a real path)."""
        folder = path
        while True:
            if folder in self.roots:
                return self.roots[folder]
            dot_git = os.path.join(folder, ".git")
            if os.path.isdir(dot_git):
                self.roots[folder] = folder
                return folder
            if os.path.isfile(dot_git):
                main = self._worktree_main(dot_git, folder)
                if main:
                    self.roots[folder] = main
                return main
            parent = os.path.dirname(folder)
            if parent == folder:
                return None
            folder = parent

    @staticmethod
    def _worktree_main(dot_git: str, folder: str) -> str | None:
        try:
            line = Path(dot_git).read_text().strip()
        except OSError:
            return None
        if not line.startswith("gitdir:"):
            return None
        gitdir = absolute(line[len("gitdir:"):].strip(), Path(folder))
        head, sep, _ = gitdir.partition("/.git/worktrees/")
        return os.path.realpath(head) if sep else None

    def _checkout_of(self, path: str) -> str:
        """The folder of the checkout or worktree that holds ``path``."""
        folder = path
        while folder != os.path.dirname(folder):
            if folder in self.roots or os.path.exists(os.path.join(folder, ".git")):
                return folder
            folder = os.path.dirname(folder)
        return folder

    def locate(self, path: str, cwd: str | None = None) -> tuple[str, str] | None:
        """(repo main root, path inside it), or None outside every repo."""
        full = os.path.realpath(absolute(path, Path(cwd or self.project_root)))
        root = self.repo_root(full)
        if root is None:
            return None
        rel = os.path.relpath(full, self._checkout_of(full))
        return root, "" if rel == "." else rel

    def in_private_repo(self, path: str, cwd: str | None = None) -> bool:
        full = os.path.realpath(absolute(path, Path(cwd or self.project_root)))
        root = self.repo_root(full)
        return any(
            is_within(full, p) or (root is not None and root == p)
            for p in self.private_repos
        )

    def _public_repo(self, root: str) -> Repo | None:
        return next((r for r in self.public_repos if r.root == root), None)

    # ── what airs ────────────────────────────────────────────────────

    def path_airs(self, path: str, cwd: str | None, track_public: bool,
                  folder: bool = False) -> tuple[str, str] | None:
        """(repo name, path inside it) when the file may air, else None.

        ``folder=True`` asks about a folder a command reads: it airs only
        when everything under it is public source.
        """
        full = os.path.realpath(absolute(path, Path(cwd or self.project_root)))
        if self.private.path_is_private(full) or self.in_private_repo(full):
            return None
        found = self.locate(full)
        if found is None:
            return None
        root, rel = found
        if set(rel.split("/")) & _NEVER_PARTS:
            return None
        name = os.path.basename(root)
        repo = self._public_repo(root)
        if repo is None:
            if root == str(self.project_root) or not track_public:
                return None
            repo = Repo(root)
        if repo.sources and not self._in_sources(repo, rel, full, folder):
            return None
        if rel and self._ignored(self._checkout_of(full), rel):
            return None
        return name, rel

    def _in_sources(self, repo: Repo, rel: str, full: str, folder: bool) -> bool:
        if folder or os.path.isdir(full):
            if any(is_within(x.removesuffix("/**"), rel or x) for x in repo.excludes):
                return False
            return bool(rel) and any(
                p.endswith("/**") and is_within(rel, p[:-3]) for p in repo.sources
            ) and not any(_matches(rel, x) for x in repo.excludes)
        if any(_matches(rel, x) for x in repo.excludes):
            return False
        return any(_matches(rel, p) for p in repo.sources)

    @staticmethod
    def _ignored(checkout: str, rel: str) -> bool:
        try:
            done = subprocess.run(
                ["git", "-C", checkout, "check-ignore", "-q", "--", rel],
                capture_output=True, timeout=5,
            )
        except (OSError, subprocess.SubprocessError):
            return True
        return done.returncode != 1  # 1: not ignored; anything else: hold it

    def cwd_is_public(self, cwd: str, track_public: bool) -> bool:
        """Whether a command run here may air (its paths are checked apart)."""
        full = os.path.realpath(cwd)
        if self.private.path_is_private(full) or self.in_private_repo(full):
            return False
        found = self.locate(full)
        if found is None:
            return False
        root, rel = found
        repo = self._public_repo(root)
        if root == str(self.project_root):
            if repo is None:
                return False
            # A folder on the way to source (dashboard-ui) holds no
            # records; what a command reads there is checked path by path.
            return (not rel or self._in_sources(repo, rel, full, True)
                    or any(p.startswith(rel + "/") for p in repo.sources))
        return repo is not None or track_public

    def is_data_tool(self, name: str) -> bool:
        return any(fnmatch.fnmatchcase(name, p) for p in self.data_tools)

    def mentions_data(self, text: str) -> bool:
        return any(m in text for m in self.data_markers)
