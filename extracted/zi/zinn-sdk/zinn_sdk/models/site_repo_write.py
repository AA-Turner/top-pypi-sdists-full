from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.build_mode import BuildMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteRepoWrite")


@_attrs_define
class SiteRepoWrite:
    """
    Attributes:
        provider (str):
        repo (str):
        owner (str | Unset):
        branch (str | Unset):  Default: 'main'.
        build_mode (BuildMode | Unset): How the published files are produced. `publish` serves the repository's own
            files — right for plain HTML and for a repo whose generator output is committed. `ci` runs the build command in
            the repository's OWN CI, under the customer's identity and minutes, which commits the output to
            `publish_branch`; we publish that branch. ⛔ There is deliberately no third mode running a customer's build
            command on Zinn® workers: arbitrary code in a long-lived multi-tenant pod is the isolation boundary this
            platform is built on.
        build_command (str | Unset): One line. In `ci` mode the repository's own CI runs it. In `publish` mode it is
            refused (nothing would run it), except on an application site on our fleet (Node, Python or Ruby, Developer
            Hosting), where every deploy runs it as the site's own user inside the release before the switch (docs/715
            section 5).
        output_dir (str | Unset):
        publish_branch (str | Unset):  Default: 'zinn-build'.
        auto_deploy (bool | Unset):  Default: True.
    """

    provider: str
    repo: str
    owner: str | Unset = UNSET
    branch: str | Unset = "main"
    build_mode: BuildMode | Unset = UNSET
    build_command: str | Unset = UNSET
    output_dir: str | Unset = UNSET
    publish_branch: str | Unset = "zinn-build"
    auto_deploy: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider

        repo = self.repo

        owner = self.owner

        branch = self.branch

        build_mode: str | Unset = UNSET
        if not isinstance(self.build_mode, Unset):
            build_mode = self.build_mode.value

        build_command = self.build_command

        output_dir = self.output_dir

        publish_branch = self.publish_branch

        auto_deploy = self.auto_deploy

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "provider": provider,
                "repo": repo,
            }
        )
        if owner is not UNSET:
            field_dict["owner"] = owner
        if branch is not UNSET:
            field_dict["branch"] = branch
        if build_mode is not UNSET:
            field_dict["build_mode"] = build_mode
        if build_command is not UNSET:
            field_dict["build_command"] = build_command
        if output_dir is not UNSET:
            field_dict["output_dir"] = output_dir
        if publish_branch is not UNSET:
            field_dict["publish_branch"] = publish_branch
        if auto_deploy is not UNSET:
            field_dict["auto_deploy"] = auto_deploy

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = d.pop("provider")

        repo = d.pop("repo")

        owner = d.pop("owner", UNSET)

        branch = d.pop("branch", UNSET)

        _build_mode = d.pop("build_mode", UNSET)
        build_mode: BuildMode | Unset
        if isinstance(_build_mode, Unset):
            build_mode = UNSET
        else:
            build_mode = BuildMode(_build_mode)

        build_command = d.pop("build_command", UNSET)

        output_dir = d.pop("output_dir", UNSET)

        publish_branch = d.pop("publish_branch", UNSET)

        auto_deploy = d.pop("auto_deploy", UNSET)

        site_repo_write = cls(
            provider=provider,
            repo=repo,
            owner=owner,
            branch=branch,
            build_mode=build_mode,
            build_command=build_command,
            output_dir=output_dir,
            publish_branch=publish_branch,
            auto_deploy=auto_deploy,
        )

        return site_repo_write
