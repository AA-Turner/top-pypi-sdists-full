"""Git: a release is there when its tag exists on the repository consumers pull from."""

from __future__ import annotations

from action_platform.core.exception import TargetOptionMissing
from action_platform.providers.deploy.pipeline_published import PipelinePublishedTarget


class DeployGit(PipelinePublishedTarget):
    """
    Args:
        repository (str): the repository URL, e.g. https://github.com/acme/templates.
        tag_prefix (str): what precedes the version in the tag; default `v`.
    """

    name = "git"

    def __init__(
        self, repository: str = "", tag_prefix: str = "v", **_: object
    ) -> None:
        if not repository:
            raise TargetOptionMissing(
                "git",
                "repository",
                "https://github.com/owner/repo",
                "the repository whose tags consumers pull",
            )

        self.repository = repository.rstrip("/").removesuffix(".git")
        self.tag_prefix = tag_prefix

    def verify(self, version: str, stage: str | None = None) -> bool:
        return self._exists(
            f"{self.repository}/archive/refs/tags/{self.tag_prefix}{version}.tar.gz"
        )

    def url(self, version: str, stage: str | None = None) -> str | None:
        return f"{self.repository}/releases/tag/{self.tag_prefix}{version}"
