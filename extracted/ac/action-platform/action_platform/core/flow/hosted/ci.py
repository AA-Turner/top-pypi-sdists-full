"""Whether a repository has any CI, read from its code host: a CI file at one of the refs, or a check the host once reported on them."""

from __future__ import annotations

from collections.abc import Iterable

from action_platform.abc.source_host import ReadsRepository, RemembersChecks
from action_platform.core.exception import ProviderError

ROOT_FILES = frozenset(
    {
        "Jenkinsfile",
        ".gitlab-ci.yml",
        "bitbucket-pipelines.yml",
        "azure-pipelines.yml",
        "appveyor.yml",
        ".appveyor.yml",
        ".cirrus.yml",
        ".drone.yml",
        ".travis.yml",
        ".woodpecker.yml",
    }
)
FOLDERS = (".github/workflows", ".circleci", ".buildkite", ".semaphore", ".woodpecker")


def has_ci(host: ReadsRepository, repo: str, refs: Iterable[str]) -> bool:
    """True also when the host does not say: a ref that lists no file at all, or checks the credentials may not read."""
    return any(
        _has_files(host, repo, ref) or _has_checks(host, repo, ref) for ref in refs
    )


def _has_files(host: ReadsRepository, repo: str, ref: str) -> bool:
    root = host.listing(repo, ref, "")

    if not root or ROOT_FILES.intersection(root):
        return True

    return any(
        path.endswith((".yml", ".yaml"))
        for folder in FOLDERS
        for path in host.listing(repo, ref, folder)
    )


def _has_checks(host: ReadsRepository, repo: str, ref: str) -> bool:
    if not isinstance(host, RemembersChecks):
        return False

    try:
        return host.has_checks(repo, ref)
    except ProviderError:
        return True
