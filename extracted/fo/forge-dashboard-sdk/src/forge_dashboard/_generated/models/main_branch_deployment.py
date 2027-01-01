from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.main_branch_deployment_state import MainBranchDeploymentState
from ..types import UNSET, Unset
from typing import cast
import datetime

if TYPE_CHECKING:
  from ..models.main_branch_deployment_live import MainBranchDeploymentLive





T = TypeVar("T", bound="MainBranchDeployment")



@_attrs_define
class MainBranchDeployment:
    """ The newest finished deployment to one environment of a repository.

        Attributes:
            environment (str):
            state (MainBranchDeploymentState):
            sha (str): The deployed commit, shortened to seven characters.
            at (datetime.datetime | None): When the forge last reported on the deployment, or null when it didn't say.
            hide_id (str | Unset): Only on a failed deployment. Names this failure to POST /api/v1/needs-you/hide and
                /unhide. Send it
                back as it is, and don't read anything into it.
            hidden (bool | Unset): True while this item is hidden. Absent otherwise.
            hidden_until (datetime.datetime | Unset): When the hide ends by itself. Absent when it has no end.
            tag (str | Unset): The tag that was deployed. Absent when a branch or a bare commit was.
            url (str | Unset): The deployment's log page. Only an http or https address is ever sent.
            live (MainBranchDeploymentLive | Unset): What the environment still runs after a failure. Only on a failed
                deployment.
            behind (int | Unset): How many commits the default branch holds beyond what the
                environment runs: the deployed commit, or for a failed deployment
                the one still live (`live`). Absent when the environment is on the
                head, when nothing is known to be live and when the forge couldn't
                compare, so a client never shows a missing count as zero. Compared
                again only when either commit moves.
     """

    environment: str
    state: MainBranchDeploymentState
    sha: str
    at: datetime.datetime | None
    hide_id: str | Unset = UNSET
    hidden: bool | Unset = UNSET
    hidden_until: datetime.datetime | Unset = UNSET
    tag: str | Unset = UNSET
    url: str | Unset = UNSET
    live: MainBranchDeploymentLive | Unset = UNSET
    behind: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        from ..models.main_branch_deployment_live import MainBranchDeploymentLive # noqa: PLC0415
        environment = self.environment

        state = self.state.value

        sha = self.sha

        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        hide_id = self.hide_id

        hidden = self.hidden

        hidden_until: str | Unset = UNSET
        if not isinstance(self.hidden_until, Unset):
            hidden_until = self.hidden_until.isoformat()

        tag = self.tag

        url = self.url

        live: dict[str, Any] | Unset = UNSET
        if not isinstance(self.live, Unset):
            live = self.live.to_dict()

        behind = self.behind


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "environment": environment,
            "state": state,
            "sha": sha,
            "at": at,
        })
        if hide_id is not UNSET:
            field_dict["hideId"] = hide_id
        if hidden is not UNSET:
            field_dict["hidden"] = hidden
        if hidden_until is not UNSET:
            field_dict["hiddenUntil"] = hidden_until
        if tag is not UNSET:
            field_dict["tag"] = tag
        if url is not UNSET:
            field_dict["url"] = url
        if live is not UNSET:
            field_dict["live"] = live
        if behind is not UNSET:
            field_dict["behind"] = behind

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.main_branch_deployment_live import MainBranchDeploymentLive # noqa: PLC0415
        d = dict(src_dict)
        environment = d.pop("environment")

        state = MainBranchDeploymentState(d.pop("state"))




        sha = d.pop("sha")

        def _parse_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)



                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        at = _parse_at(d.pop("at"))


        hide_id = d.pop("hideId", UNSET)

        hidden = d.pop("hidden", UNSET)

        _hidden_until = d.pop("hiddenUntil", UNSET)
        hidden_until: datetime.datetime | Unset
        if isinstance(_hidden_until,  Unset):
            hidden_until = UNSET
        else:
            hidden_until = datetime.datetime.fromisoformat(_hidden_until)




        tag = d.pop("tag", UNSET)

        url = d.pop("url", UNSET)

        _live = d.pop("live", UNSET)
        live: MainBranchDeploymentLive | Unset
        if isinstance(_live,  Unset):
            live = UNSET
        else:
            live = MainBranchDeploymentLive.from_dict(_live)




        behind = d.pop("behind", UNSET)

        main_branch_deployment = cls(
            environment=environment,
            state=state,
            sha=sha,
            at=at,
            hide_id=hide_id,
            hidden=hidden,
            hidden_until=hidden_until,
            tag=tag,
            url=url,
            live=live,
            behind=behind,
        )


        main_branch_deployment.additional_properties = d
        return main_branch_deployment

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
