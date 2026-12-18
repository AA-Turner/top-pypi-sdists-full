import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..models.app_with_last_version_execution_mode import AppWithLastVersionExecutionMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.app_with_last_version_extra_perms import AppWithLastVersionExtraPerms
    from ..models.app_with_last_version_icon import AppWithLastVersionIcon
    from ..models.app_with_last_version_policy import AppWithLastVersionPolicy


T = TypeVar("T", bound="AppWithLastVersion")


@_attrs_define
class AppWithLastVersion:
    """
    Attributes:
        id (int):
        workspace_id (str):
        path (str):
        summary (str):
        versions (List[int]):
        created_by (str):
        created_at (datetime.datetime):
        value (Any):
        policy (AppWithLastVersionPolicy):
        execution_mode (AppWithLastVersionExecutionMode):
        extra_perms (AppWithLastVersionExtraPerms):
        raw_app (bool):
        custom_path (Union[Unset, str]):
        bundle_secret (Union[Unset, str]):
        labels (Union[Unset, List[str]]):
        icon (Union[Unset, AppWithLastVersionIcon]): The icon an app's author picks: a Lucide icon on a color, or an
            uploaded image.
            An image carries `src` where the image itself is sent or read whole (create, update,
            the full get) and `hash` where it is not (the app list, the lite get): the image is
            then at `/apps/icon/{path}?v={hash}`. An update may name an image by `hash` alone to
            set the image the app stores under it: setting a Lucide icon keeps the stored image,
            and removing the icon (`null`) deletes it.
        sandbox_optional (Union[Unset, bool]): The app was not isolated when new apps started running isolated, so its
            deployer may turn
            `policy.sandbox` off. Absent means false: the app always runs isolated.
            Returned by the get-app-by-path endpoints (full and lite) only.
    """

    id: int
    workspace_id: str
    path: str
    summary: str
    versions: List[int]
    created_by: str
    created_at: datetime.datetime
    value: Any
    policy: "AppWithLastVersionPolicy"
    execution_mode: AppWithLastVersionExecutionMode
    extra_perms: "AppWithLastVersionExtraPerms"
    raw_app: bool
    custom_path: Union[Unset, str] = UNSET
    bundle_secret: Union[Unset, str] = UNSET
    labels: Union[Unset, List[str]] = UNSET
    icon: Union[Unset, "AppWithLastVersionIcon"] = UNSET
    sandbox_optional: Union[Unset, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        id = self.id
        workspace_id = self.workspace_id
        path = self.path
        summary = self.summary
        versions = self.versions

        created_by = self.created_by
        created_at = self.created_at.isoformat()

        value = self.value
        policy = self.policy.to_dict()

        execution_mode = self.execution_mode.value

        extra_perms = self.extra_perms.to_dict()

        raw_app = self.raw_app
        custom_path = self.custom_path
        bundle_secret = self.bundle_secret
        labels: Union[Unset, List[str]] = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels

        icon: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.icon, Unset):
            icon = self.icon.to_dict()

        sandbox_optional = self.sandbox_optional

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "workspace_id": workspace_id,
                "path": path,
                "summary": summary,
                "versions": versions,
                "created_by": created_by,
                "created_at": created_at,
                "value": value,
                "policy": policy,
                "execution_mode": execution_mode,
                "extra_perms": extra_perms,
                "raw_app": raw_app,
            }
        )
        if custom_path is not UNSET:
            field_dict["custom_path"] = custom_path
        if bundle_secret is not UNSET:
            field_dict["bundle_secret"] = bundle_secret
        if labels is not UNSET:
            field_dict["labels"] = labels
        if icon is not UNSET:
            field_dict["icon"] = icon
        if sandbox_optional is not UNSET:
            field_dict["sandbox_optional"] = sandbox_optional

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.app_with_last_version_extra_perms import AppWithLastVersionExtraPerms
        from ..models.app_with_last_version_icon import AppWithLastVersionIcon
        from ..models.app_with_last_version_policy import AppWithLastVersionPolicy

        d = src_dict.copy()
        id = d.pop("id")

        workspace_id = d.pop("workspace_id")

        path = d.pop("path")

        summary = d.pop("summary")

        versions = cast(List[int], d.pop("versions"))

        created_by = d.pop("created_by")

        created_at = isoparse(d.pop("created_at"))

        value = d.pop("value")

        policy = AppWithLastVersionPolicy.from_dict(d.pop("policy"))

        execution_mode = AppWithLastVersionExecutionMode(d.pop("execution_mode"))

        extra_perms = AppWithLastVersionExtraPerms.from_dict(d.pop("extra_perms"))

        raw_app = d.pop("raw_app")

        custom_path = d.pop("custom_path", UNSET)

        bundle_secret = d.pop("bundle_secret", UNSET)

        labels = cast(List[str], d.pop("labels", UNSET))

        _icon = d.pop("icon", UNSET)
        icon: Union[Unset, AppWithLastVersionIcon]
        if isinstance(_icon, Unset):
            icon = UNSET
        else:
            icon = AppWithLastVersionIcon.from_dict(_icon)

        sandbox_optional = d.pop("sandbox_optional", UNSET)

        app_with_last_version = cls(
            id=id,
            workspace_id=workspace_id,
            path=path,
            summary=summary,
            versions=versions,
            created_by=created_by,
            created_at=created_at,
            value=value,
            policy=policy,
            execution_mode=execution_mode,
            extra_perms=extra_perms,
            raw_app=raw_app,
            custom_path=custom_path,
            bundle_secret=bundle_secret,
            labels=labels,
            icon=icon,
            sandbox_optional=sandbox_optional,
        )

        app_with_last_version.additional_properties = d
        return app_with_last_version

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
