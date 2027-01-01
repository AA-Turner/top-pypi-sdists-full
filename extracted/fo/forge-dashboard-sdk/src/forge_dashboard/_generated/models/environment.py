from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset
from typing import cast

if TYPE_CHECKING:
  from ..models.deployment_attempt import DeploymentAttempt
  from ..models.environment_deployment import EnvironmentDeployment
  from ..models.finished_deployment import FinishedDeployment





T = TypeVar("T", bound="Environment")



@_attrs_define
class Environment:
    """ One environment, as separate facts. An unfinished `attempt` never
    replaces `finished`: a retry of a failed deployment is both.

        Attributes:
            name (str):
            history_url (str | Unset): The environment's deployments on the forge.
            finished (FinishedDeployment | Unset):
            live (EnvironmentDeployment | Unset):
            attempt (DeploymentAttempt | Unset):
            behind (int | Unset): How many commits the default branch holds beyond `live`. 0 is up to
                date. Absent when it isn't known, so a client never shows a missing
                count as 0.
     """

    name: str
    history_url: str | Unset = UNSET
    finished: FinishedDeployment | Unset = UNSET
    live: EnvironmentDeployment | Unset = UNSET
    attempt: DeploymentAttempt | Unset = UNSET
    behind: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.deployment_attempt import DeploymentAttempt # noqa: PLC0415
        from ..models.environment_deployment import EnvironmentDeployment # noqa: PLC0415
        from ..models.finished_deployment import FinishedDeployment # noqa: PLC0415
        name = self.name

        history_url = self.history_url

        finished: dict[str, Any] | Unset = UNSET
        if not isinstance(self.finished, Unset):
            finished = self.finished.to_dict()

        live: dict[str, Any] | Unset = UNSET
        if not isinstance(self.live, Unset):
            live = self.live.to_dict()

        attempt: dict[str, Any] | Unset = UNSET
        if not isinstance(self.attempt, Unset):
            attempt = self.attempt.to_dict()

        behind = self.behind


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "name": name,
        })
        if history_url is not UNSET:
            field_dict["historyUrl"] = history_url
        if finished is not UNSET:
            field_dict["finished"] = finished
        if live is not UNSET:
            field_dict["live"] = live
        if attempt is not UNSET:
            field_dict["attempt"] = attempt
        if behind is not UNSET:
            field_dict["behind"] = behind

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.deployment_attempt import DeploymentAttempt # noqa: PLC0415
        from ..models.environment_deployment import EnvironmentDeployment # noqa: PLC0415
        from ..models.finished_deployment import FinishedDeployment # noqa: PLC0415
        d = dict(src_dict)
        name = d.pop("name")

        history_url = d.pop("historyUrl", UNSET)

        _finished = d.pop("finished", UNSET)
        finished: FinishedDeployment | Unset
        if isinstance(_finished,  Unset):
            finished = UNSET
        else:
            finished = FinishedDeployment.from_dict(_finished)




        _live = d.pop("live", UNSET)
        live: EnvironmentDeployment | Unset
        if isinstance(_live,  Unset):
            live = UNSET
        else:
            live = EnvironmentDeployment.from_dict(_live)




        _attempt = d.pop("attempt", UNSET)
        attempt: DeploymentAttempt | Unset
        if isinstance(_attempt,  Unset):
            attempt = UNSET
        else:
            attempt = DeploymentAttempt.from_dict(_attempt)




        behind = d.pop("behind", UNSET)

        environment = cls(
            name=name,
            history_url=history_url,
            finished=finished,
            live=live,
            attempt=attempt,
            behind=behind,
        )


        environment.additional_properties = d
        return environment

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
