"""What a repository already has before the platform is installed in it: its CI files, and the code host its remote points at."""

from __future__ import annotations

import re
from pathlib import Path

from action_platform.core.flow.local.repository import Repository

CI_MARKERS = {
    "jenkins": "Jenkinsfile",
    "gitlab": ".gitlab-ci.yml",
    "bitbucket": "bitbucket-pipelines.yml",
    "github": ".github/workflows",
}


def ci_in_repository(root: Path) -> list[str]:
    """The CIs the repository already has, from their files."""
    found = [
        kind
        for kind, marker in CI_MARKERS.items()
        if kind != "github" and (root / marker).is_file()
    ]
    workflows = root / CI_MARKERS["github"]

    if workflows.is_dir() and any(
        p.suffix in (".yml", ".yaml") for p in workflows.iterdir()
    ):
        found.append("github")

    return found


def ci_for_remote(repo: Repository) -> str:
    """The CI that matches where the repository lives: GitLab CI, Bitbucket Pipelines, else GitHub Actions."""
    remote = repo.remote_url()

    if "gitlab" in remote:
        return "gitlab"

    if "bitbucket" in remote:
        return "bitbucket"

    return "github"


def source_host_of(remote: str) -> tuple[str, str, str]:
    """The source host a remote URL points at — kind, `owner/name` path and, for a self-hosted GitLab, its base URL; empty when it is none the platform knows."""
    found = re.match(
        r"^(?:[a-z+]+://)?(?:[^@/]+@)?(?P<host>[^:/]+)(?::\d+)?[:/](?P<path>.+?)(?:\.git)?/?$",
        remote.strip(),
    )

    if not found:
        return "", "", ""

    host, path = found.group("host").lower(), found.group("path").strip("/")

    if host == "github.com":
        return "github", path, ""

    if host == "bitbucket.org":
        return "bitbucket", path, ""

    if host == "gitlab.com":
        return "gitlab", path, ""

    if "gitlab" in host:
        return "gitlab", path, f"https://{host}"

    return "", "", ""
