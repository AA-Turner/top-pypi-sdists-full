"""GitHub release: a release is there when the repository's release of the tag holds the files a job attaches to it."""

from __future__ import annotations

from action_platform.core.exception import ProviderError, TargetOptionMissing
from action_platform.providers.deploy.pipeline_published import PipelinePublishedTarget

API = "https://api.github.com/repos"


class DeployGithubRelease(PipelinePublishedTarget):
    """
    Args:
        repository (str): the public repository holding the releases, owner/name or its URL.
        assets (str | list): the files the release must hold, `{version}` standing for the version; any file when empty.
        tag_prefix (str): what precedes the version in the tag; default `v`.
    """

    name = "github-release"

    def __init__(
        self,
        repository: str = "",
        assets: str | list[str] = "",
        tag_prefix: str = "v",
        **_: object,
    ) -> None:
        slug = repository.strip().rstrip("/").removesuffix(".git")
        slug = slug.removeprefix("https://github.com/")

        if slug.count("/") != 1 or ":" in slug:
            raise TargetOptionMissing(
                "github-release",
                "repository",
                "owner/name",
                "the GitHub repository whose releases hold the files",
            )

        listed = assets.split(",") if isinstance(assets, str) else assets
        self.repository = slug
        self.assets = tuple(name.strip() for name in listed if name.strip())
        self.tag_prefix = tag_prefix

    def verify(self, version: str, stage: str | None = None) -> bool:
        tag = f"{self.tag_prefix}{version}"
        release = self._json(f"{API}/{self.repository}/releases/tags/{tag}")

        if release is None:
            if self._json(f"{API}/{self.repository}") is None:
                raise ProviderError(
                    f"{self.repository} cannot be read without credentials: only the releases of a public repository are checked"
                )

            return False

        attached = {str(a.get("name")) for a in release.get("assets") or []}
        wanted = {name.replace("{version}", version) for name in self.assets}

        return wanted <= attached if wanted else bool(attached)

    def url(self, version: str, stage: str | None = None) -> str | None:
        return f"https://github.com/{self.repository}/releases/tag/{self.tag_prefix}{version}"
