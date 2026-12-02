from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.build_mode import BuildMode

T = TypeVar("T", bound="SiteRepo")


@_attrs_define
class SiteRepo:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        provider (str): The git provider — `github` or `gitlab`. A machine identifier.
        owner (str): The account or namespace the repository lives under.
        repo (str):
        full_name (str): `owner/repo`, or just the repo when the account owns its namespace.
        branch (str): The branch a push deploys from.
        build_mode (BuildMode): How the published files are produced. `publish` serves the repository's own files —
            right for plain HTML and for a repo whose generator output is committed. `ci` runs the build command in the
            repository's OWN CI, under the customer's identity and minutes, which commits the output to `publish_branch`; we
            publish that branch. ⛔ There is deliberately no third mode running a customer's build command on Zinn® workers:
            arbitrary code in a long-lived multi-tenant pod is the isolation boundary this platform is built on.
        build_command (str): Blank in `publish` mode — a stored command nothing runs would read as a build.
        output_dir (str): Which directory is published. Blank means the repository root.
        publish_branch (str): Where CI commits the built output in `ci` mode.
        auto_deploy (bool): Whether a push deploys automatically. Off still records every delivery, so a customer can
            watch pushes arriving before letting us act on them.
        webhook_url (str): The URL the provider was told to deliver to. Computed, never stored — a stored copy would
            keep naming the origin that was current when the row was written. Blank on an environment with no public origin
            configured.
        webhook_registered (bool): Whether a provider-side hook actually exists. False here with a connection present
            means pushes are NOT being watched.
        last_delivery_at (datetime.datetime | None): When the provider last delivered anything, or null for NEVER. Null
            is the single most useful diagnostic on this screen: "connected but never delivered" is what a mis-scoped token
            looks like, and it is otherwise invisible on both sides.
        last_delivery_note (str): What we did with the last delivery, including when we ignored it. Written for every
            delivery, because "never delivered" and "delivering, ignored" are different problems with different fixes.
        connected_account (str): The label of the credential connection this repository is read with.
    """

    site_id: UUID
    provider: str
    owner: str
    repo: str
    full_name: str
    branch: str
    build_mode: BuildMode
    build_command: str
    output_dir: str
    publish_branch: str
    auto_deploy: bool
    webhook_url: str
    webhook_registered: bool
    last_delivery_at: datetime.datetime | None
    last_delivery_note: str
    connected_account: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        provider = self.provider

        owner = self.owner

        repo = self.repo

        full_name = self.full_name

        branch = self.branch

        build_mode = self.build_mode.value

        build_command = self.build_command

        output_dir = self.output_dir

        publish_branch = self.publish_branch

        auto_deploy = self.auto_deploy

        webhook_url = self.webhook_url

        webhook_registered = self.webhook_registered

        last_delivery_at: None | str
        if isinstance(self.last_delivery_at, datetime.datetime):
            last_delivery_at = self.last_delivery_at.isoformat()
        else:
            last_delivery_at = self.last_delivery_at

        last_delivery_note = self.last_delivery_note

        connected_account = self.connected_account

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "provider": provider,
                "owner": owner,
                "repo": repo,
                "full_name": full_name,
                "branch": branch,
                "build_mode": build_mode,
                "build_command": build_command,
                "output_dir": output_dir,
                "publish_branch": publish_branch,
                "auto_deploy": auto_deploy,
                "webhook_url": webhook_url,
                "webhook_registered": webhook_registered,
                "last_delivery_at": last_delivery_at,
                "last_delivery_note": last_delivery_note,
                "connected_account": connected_account,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        provider = d.pop("provider")

        owner = d.pop("owner")

        repo = d.pop("repo")

        full_name = d.pop("full_name")

        branch = d.pop("branch")

        build_mode = BuildMode(d.pop("build_mode"))

        build_command = d.pop("build_command")

        output_dir = d.pop("output_dir")

        publish_branch = d.pop("publish_branch")

        auto_deploy = d.pop("auto_deploy")

        webhook_url = d.pop("webhook_url")

        webhook_registered = d.pop("webhook_registered")

        def _parse_last_delivery_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_delivery_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_delivery_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_delivery_at = _parse_last_delivery_at(d.pop("last_delivery_at"))

        last_delivery_note = d.pop("last_delivery_note")

        connected_account = d.pop("connected_account")

        site_repo = cls(
            site_id=site_id,
            provider=provider,
            owner=owner,
            repo=repo,
            full_name=full_name,
            branch=branch,
            build_mode=build_mode,
            build_command=build_command,
            output_dir=output_dir,
            publish_branch=publish_branch,
            auto_deploy=auto_deploy,
            webhook_url=webhook_url,
            webhook_registered=webhook_registered,
            last_delivery_at=last_delivery_at,
            last_delivery_note=last_delivery_note,
            connected_account=connected_account,
        )

        site_repo.additional_properties = d
        return site_repo

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
