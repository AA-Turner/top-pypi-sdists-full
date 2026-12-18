import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_app_run_approval_response_200_changes import GetAppRunApprovalResponse200Changes
    from ..models.get_app_run_approval_response_200_runnables_item import GetAppRunApprovalResponse200RunnablesItem


T = TypeVar("T", bound="GetAppRunApprovalResponse200")


@_attrs_define
class GetAppRunApprovalResponse200:
    """
    Attributes:
        runs_as_viewer (bool):
        approved (bool): Nothing to approve for the caller.
        version (int):
        settings_digest (str): Covers the version, its settings and the versions of the runnables it names; a POST names
            it back.
        deployed_by (str):
        deployed_at (datetime.datetime):
        runnables (List['GetAppRunApprovalResponse200RunnablesItem']):
        settings_edited_by (Union[Unset, str]): Who changed the app's settings since this version was deployed, without
            deploying one.
        sdk_scopes (Union[Unset, List[str]]):
        changes (Union[Unset, GetAppRunApprovalResponse200Changes]): What changed since the version the caller approved
            last.
    """

    runs_as_viewer: bool
    approved: bool
    version: int
    settings_digest: str
    deployed_by: str
    deployed_at: datetime.datetime
    runnables: List["GetAppRunApprovalResponse200RunnablesItem"]
    settings_edited_by: Union[Unset, str] = UNSET
    sdk_scopes: Union[Unset, List[str]] = UNSET
    changes: Union[Unset, "GetAppRunApprovalResponse200Changes"] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        runs_as_viewer = self.runs_as_viewer
        approved = self.approved
        version = self.version
        settings_digest = self.settings_digest
        deployed_by = self.deployed_by
        deployed_at = self.deployed_at.isoformat()

        runnables = []
        for runnables_item_data in self.runnables:
            runnables_item = runnables_item_data.to_dict()

            runnables.append(runnables_item)

        settings_edited_by = self.settings_edited_by
        sdk_scopes: Union[Unset, List[str]] = UNSET
        if not isinstance(self.sdk_scopes, Unset):
            sdk_scopes = self.sdk_scopes

        changes: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.changes, Unset):
            changes = self.changes.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "runs_as_viewer": runs_as_viewer,
                "approved": approved,
                "version": version,
                "settings_digest": settings_digest,
                "deployed_by": deployed_by,
                "deployed_at": deployed_at,
                "runnables": runnables,
            }
        )
        if settings_edited_by is not UNSET:
            field_dict["settings_edited_by"] = settings_edited_by
        if sdk_scopes is not UNSET:
            field_dict["sdk_scopes"] = sdk_scopes
        if changes is not UNSET:
            field_dict["changes"] = changes

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_app_run_approval_response_200_changes import GetAppRunApprovalResponse200Changes
        from ..models.get_app_run_approval_response_200_runnables_item import GetAppRunApprovalResponse200RunnablesItem

        d = src_dict.copy()
        runs_as_viewer = d.pop("runs_as_viewer")

        approved = d.pop("approved")

        version = d.pop("version")

        settings_digest = d.pop("settings_digest")

        deployed_by = d.pop("deployed_by")

        deployed_at = isoparse(d.pop("deployed_at"))

        runnables = []
        _runnables = d.pop("runnables")
        for runnables_item_data in _runnables:
            runnables_item = GetAppRunApprovalResponse200RunnablesItem.from_dict(runnables_item_data)

            runnables.append(runnables_item)

        settings_edited_by = d.pop("settings_edited_by", UNSET)

        sdk_scopes = cast(List[str], d.pop("sdk_scopes", UNSET))

        _changes = d.pop("changes", UNSET)
        changes: Union[Unset, GetAppRunApprovalResponse200Changes]
        if isinstance(_changes, Unset):
            changes = UNSET
        else:
            changes = GetAppRunApprovalResponse200Changes.from_dict(_changes)

        get_app_run_approval_response_200 = cls(
            runs_as_viewer=runs_as_viewer,
            approved=approved,
            version=version,
            settings_digest=settings_digest,
            deployed_by=deployed_by,
            deployed_at=deployed_at,
            runnables=runnables,
            settings_edited_by=settings_edited_by,
            sdk_scopes=sdk_scopes,
            changes=changes,
        )

        get_app_run_approval_response_200.additional_properties = d
        return get_app_run_approval_response_200

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
