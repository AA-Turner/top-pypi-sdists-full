from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.deployment_attempt_cannot_approve import DeploymentAttemptCannotApprove
from ..models.deployment_attempt_state import DeploymentAttemptState
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.environment_deployment_actor import EnvironmentDeploymentActor





T = TypeVar("T", bound="DeploymentAttempt")



@_attrs_define
class DeploymentAttempt:
    """ 
        Attributes:
            sha (str): The deployed commit, shortened to seven characters.
            full_sha (str): The deployed commit.
            state (DeploymentAttemptState): "running" is queued, pending or in progress. "approval" waits
                for a required reviewer. "waiting" is held by anything else,
                such as a wait timer.
            tag (str | Unset): The tag that was deployed. Absent when a branch or a bare commit was.
            at (datetime.datetime | Unset): When it succeeded or failed, or for an attempt when it got to its
                state. Absent when the forge didn't say.
            actor (EnvironmentDeploymentActor | Unset): Who started the deployment.
            run_id (int | Unset): The GitHub Actions run that made the deployment. Absent when its link names none.
            run_url (str | Unset): That run's page. Only a run of the same repository on the same host is sent.
            address (str | Unset): Where the environment is served, as the deployment reports it. Only
                an http or https address without a user name or password is sent,
                and the server never fetches it.
            can_approve (bool | Unset): True when you can approve it here: you are one of the reviewers
                it waits for and nothing else is in the way. Absent otherwise.
                To approve, send runId and fullSha (as expectedHeadSha) to
                POST /api/v1/checks/approve-run.
            cannot_approve (DeploymentAttemptCannotApprove | Unset): Why canApprove is false, on an "approval" attempt.
                Absent
                otherwise. "no_linked_account": the server uses a GitHub App
                and you have not linked your account, so it can't tell whether
                you are a reviewer. "missing_permission": the App installation
                lacks Deployments write. A newly accepted permission counts
                once GitHub's webhook for it arrives, else within an hour. "not_reviewer": you
                are not one of the required reviewers.
            environments (list[str] | Unset): Every environment of this run that one approval deploys to, by
                name, this one among them: approval covers the whole run.
                Present only when canApprove is true.
     """

    sha: str
    full_sha: str
    state: DeploymentAttemptState
    tag: str | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    actor: EnvironmentDeploymentActor | Unset = UNSET
    run_id: int | Unset = UNSET
    run_url: str | Unset = UNSET
    address: str | Unset = UNSET
    can_approve: bool | Unset = UNSET
    cannot_approve: DeploymentAttemptCannotApprove | Unset = UNSET
    environments: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.environment_deployment_actor import EnvironmentDeploymentActor # noqa: PLC0415
        sha = self.sha

        full_sha = self.full_sha

        state = self.state.value

        tag = self.tag

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        actor: dict[str, Any] | Unset = UNSET
        if not isinstance(self.actor, Unset):
            actor = self.actor.to_dict()

        run_id = self.run_id

        run_url = self.run_url

        address = self.address

        can_approve = self.can_approve

        cannot_approve: str | Unset = UNSET
        if not isinstance(self.cannot_approve, Unset):
            cannot_approve = self.cannot_approve.value


        environments: list[str] | Unset = UNSET
        if not isinstance(self.environments, Unset):
            environments = self.environments




        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "sha": sha,
            "fullSha": full_sha,
            "state": state,
        })
        if tag is not UNSET:
            field_dict["tag"] = tag
        if at is not UNSET:
            field_dict["at"] = at
        if actor is not UNSET:
            field_dict["actor"] = actor
        if run_id is not UNSET:
            field_dict["runId"] = run_id
        if run_url is not UNSET:
            field_dict["runUrl"] = run_url
        if address is not UNSET:
            field_dict["address"] = address
        if can_approve is not UNSET:
            field_dict["canApprove"] = can_approve
        if cannot_approve is not UNSET:
            field_dict["cannotApprove"] = cannot_approve
        if environments is not UNSET:
            field_dict["environments"] = environments

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.environment_deployment_actor import EnvironmentDeploymentActor # noqa: PLC0415
        d = dict(src_dict)
        sha = d.pop("sha")

        full_sha = d.pop("fullSha")

        state = DeploymentAttemptState(d.pop("state"))




        tag = d.pop("tag", UNSET)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at,  Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)




        _actor = d.pop("actor", UNSET)
        actor: EnvironmentDeploymentActor | Unset
        if isinstance(_actor,  Unset):
            actor = UNSET
        else:
            actor = EnvironmentDeploymentActor.from_dict(_actor)




        run_id = d.pop("runId", UNSET)

        run_url = d.pop("runUrl", UNSET)

        address = d.pop("address", UNSET)

        can_approve = d.pop("canApprove", UNSET)

        _cannot_approve = d.pop("cannotApprove", UNSET)
        cannot_approve: DeploymentAttemptCannotApprove | Unset
        if isinstance(_cannot_approve,  Unset):
            cannot_approve = UNSET
        else:
            cannot_approve = DeploymentAttemptCannotApprove(_cannot_approve)




        environments = cast(list[str], d.pop("environments", UNSET))


        deployment_attempt = cls(
            sha=sha,
            full_sha=full_sha,
            state=state,
            tag=tag,
            at=at,
            actor=actor,
            run_id=run_id,
            run_url=run_url,
            address=address,
            can_approve=can_approve,
            cannot_approve=cannot_approve,
            environments=environments,
        )


        deployment_attempt.additional_properties = d
        return deployment_attempt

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
