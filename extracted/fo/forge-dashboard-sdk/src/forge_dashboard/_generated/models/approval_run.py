from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="ApprovalRun")



@_attrs_define
class ApprovalRun:
    """ One workflow run waiting for an approval.

        Attributes:
            run_id (int):
            name (str): The workflow's name, as the run gives it. A deployment's line says
                "Deployment" when the commit's runs list doesn't name its run.
            url (str): The run's page on the forge.
            head_sha (str): The commit the run is of.
            head_owner (str): Owner of the repository that commit is in, a fork's for a pull request from a fork.
            deployment (bool): True when the run waits for a deployment review, false when it waits
                to be allowed to start.
            environments (list[str] | Unset): The environments of this run you can approve, by name. Approving the
                run approves them all. Absent when `deployment` is false.
            tag (str | Unset): The tag the waiting deployment is of. Set only under
                `deploymentApprovals`, and absent when it isn't of a tag.
            since (datetime.datetime | Unset): When the run was created. Absent when the forge doesn't say.
     """

    run_id: int
    name: str
    url: str
    head_sha: str
    head_owner: str
    deployment: bool
    environments: list[str] | Unset = UNSET
    tag: str | Unset = UNSET
    since: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        run_id = self.run_id

        name = self.name

        url = self.url

        head_sha = self.head_sha

        head_owner = self.head_owner

        deployment = self.deployment

        environments: list[str] | Unset = UNSET
        if not isinstance(self.environments, Unset):
            environments = self.environments



        tag = self.tag

        since: str | Unset = UNSET
        if not isinstance(self.since, Unset):
            since = self.since.isoformat()


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "runId": run_id,
            "name": name,
            "url": url,
            "headSha": head_sha,
            "headOwner": head_owner,
            "deployment": deployment,
        })
        if environments is not UNSET:
            field_dict["environments"] = environments
        if tag is not UNSET:
            field_dict["tag"] = tag
        if since is not UNSET:
            field_dict["since"] = since

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        run_id = d.pop("runId")

        name = d.pop("name")

        url = d.pop("url")

        head_sha = d.pop("headSha")

        head_owner = d.pop("headOwner")

        deployment = d.pop("deployment")

        environments = cast(list[str], d.pop("environments", UNSET))


        tag = d.pop("tag", UNSET)

        _since = d.pop("since", UNSET)
        since: datetime.datetime | Unset
        if isinstance(_since,  Unset):
            since = UNSET
        else:
            since = datetime.datetime.fromisoformat(_since)




        approval_run = cls(
            run_id=run_id,
            name=name,
            url=url,
            head_sha=head_sha,
            head_owner=head_owner,
            deployment=deployment,
            environments=environments,
            tag=tag,
            since=since,
        )


        approval_run.additional_properties = d
        return approval_run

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
