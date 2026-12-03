from dataclasses import dataclass, field
from typing import Literal

from blokhus_common.secrets import BasicSecret, HeaderSecret


@dataclass(frozen=True, slots=True)
class GitHubConnector:
    """Sugar for two bindings of the Mistral connector `name`: git over HTTPS to
    github.com with `GIT_TOKEN`, and the GitHub API with `GH_TOKEN`, which gh reads."""

    name: str
    type: Literal["github_connector"] = field(default="github_connector", init=False)

    def bindings(self) -> tuple[BasicSecret, HeaderSecret]:
        reference = f"connector:{self.name}"
        return (
            BasicSecret(
                reference=reference,
                env="GIT_TOKEN",
                hosts=("github.com",),
                username="x-access-token",
            ),
            HeaderSecret(
                reference=reference,
                env="GH_TOKEN",
                header="authorization",
                prefix="token ",
                hosts=("api.github.com",),
            ),
        )


@dataclass(frozen=True, slots=True)
class GitLabConnector:
    """Sugar for two bindings of the Mistral connector `name`: git over HTTPS to
    `host` with `GITLAB_GIT_TOKEN`, and the GitLab API with `GITLAB_TOKEN`, which glab
    reads as an OAuth token when `GLAB_IS_OAUTH2=true`."""

    name: str
    host: str = "gitlab.com"
    type: Literal["gitlab_connector"] = field(default="gitlab_connector", init=False)

    def bindings(self) -> tuple[BasicSecret, HeaderSecret]:
        reference = f"connector:{self.name}"
        return (
            BasicSecret(
                reference=reference,
                env="GITLAB_GIT_TOKEN",
                hosts=(self.host,),
                username="oauth2",
            ),
            HeaderSecret(
                reference=reference,
                env="GITLAB_TOKEN",
                header="authorization",
                prefix="Bearer ",
                hosts=(self.host,),
            ),
        )


type Connector = GitHubConnector | GitLabConnector
