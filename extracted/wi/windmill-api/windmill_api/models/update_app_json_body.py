from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.update_app_json_body_execution_mode import UpdateAppJsonBodyExecutionMode
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.update_app_json_body_icon import UpdateAppJsonBodyIcon
    from ..models.update_app_json_body_policy import UpdateAppJsonBodyPolicy


T = TypeVar("T", bound="UpdateAppJsonBody")


@_attrs_define
class UpdateAppJsonBody:
    """
    Attributes:
        path (Union[Unset, str]):
        summary (Union[Unset, str]):
        value (Union[Unset, Any]):
        policy (Union[Unset, UpdateAppJsonBodyPolicy]):
        execution_mode (Union[Unset, UpdateAppJsonBodyExecutionMode]): Changes who may open the app and leaves the rest
            of the deployed policy, its run-as user included, as it is. Applied under the same lock as a deploy, so neither
            overwrites the other. Cannot be sent with `policy`, which states its own mode. When the app runs as another
            user, refused to a caller who is neither an admin nor in 'wm_deployers', and to an operator with builder rights
            even in 'wm_deployers'; they change the mode by deploying.
        deployment_message (Union[Unset, str]):
        custom_path (Union[Unset, str]):
        preserve_on_behalf_of (Union[Unset, bool]): When true and the caller is a member of the 'wm_deployers' group,
            preserves the original on_behalf_of value in the policy instead of overwriting it.
        labels (Union[Unset, List[str]]):
        icon (Union[Unset, None, UpdateAppJsonBodyIcon]): Absent keeps the icon; null removes it.
        skip_draft_deletion (Union[Unset, bool]): When true (set by the CLI / git sync), deploying this app does not
            delete an existing user draft at the same path.
        allow_kind_change (Union[Unset, bool]): When true, this deploy may switch the app between low-code and raw.
            Without it, deploying a value to an app of the other kind is refused so an app is never converted by accident.
    """

    path: Union[Unset, str] = UNSET
    summary: Union[Unset, str] = UNSET
    value: Union[Unset, Any] = UNSET
    policy: Union[Unset, "UpdateAppJsonBodyPolicy"] = UNSET
    execution_mode: Union[Unset, UpdateAppJsonBodyExecutionMode] = UNSET
    deployment_message: Union[Unset, str] = UNSET
    custom_path: Union[Unset, str] = UNSET
    preserve_on_behalf_of: Union[Unset, bool] = UNSET
    labels: Union[Unset, List[str]] = UNSET
    icon: Union[Unset, None, "UpdateAppJsonBodyIcon"] = UNSET
    skip_draft_deletion: Union[Unset, bool] = UNSET
    allow_kind_change: Union[Unset, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        path = self.path
        summary = self.summary
        value = self.value
        policy: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.policy, Unset):
            policy = self.policy.to_dict()

        execution_mode: Union[Unset, str] = UNSET
        if not isinstance(self.execution_mode, Unset):
            execution_mode = self.execution_mode.value

        deployment_message = self.deployment_message
        custom_path = self.custom_path
        preserve_on_behalf_of = self.preserve_on_behalf_of
        labels: Union[Unset, List[str]] = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels

        icon: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.icon, Unset):
            icon = self.icon.to_dict() if self.icon else None

        skip_draft_deletion = self.skip_draft_deletion
        allow_kind_change = self.allow_kind_change

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if path is not UNSET:
            field_dict["path"] = path
        if summary is not UNSET:
            field_dict["summary"] = summary
        if value is not UNSET:
            field_dict["value"] = value
        if policy is not UNSET:
            field_dict["policy"] = policy
        if execution_mode is not UNSET:
            field_dict["execution_mode"] = execution_mode
        if deployment_message is not UNSET:
            field_dict["deployment_message"] = deployment_message
        if custom_path is not UNSET:
            field_dict["custom_path"] = custom_path
        if preserve_on_behalf_of is not UNSET:
            field_dict["preserve_on_behalf_of"] = preserve_on_behalf_of
        if labels is not UNSET:
            field_dict["labels"] = labels
        if icon is not UNSET:
            field_dict["icon"] = icon
        if skip_draft_deletion is not UNSET:
            field_dict["skip_draft_deletion"] = skip_draft_deletion
        if allow_kind_change is not UNSET:
            field_dict["allow_kind_change"] = allow_kind_change

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.update_app_json_body_icon import UpdateAppJsonBodyIcon
        from ..models.update_app_json_body_policy import UpdateAppJsonBodyPolicy

        d = src_dict.copy()
        path = d.pop("path", UNSET)

        summary = d.pop("summary", UNSET)

        value = d.pop("value", UNSET)

        _policy = d.pop("policy", UNSET)
        policy: Union[Unset, UpdateAppJsonBodyPolicy]
        if isinstance(_policy, Unset):
            policy = UNSET
        else:
            policy = UpdateAppJsonBodyPolicy.from_dict(_policy)

        _execution_mode = d.pop("execution_mode", UNSET)
        execution_mode: Union[Unset, UpdateAppJsonBodyExecutionMode]
        if isinstance(_execution_mode, Unset):
            execution_mode = UNSET
        else:
            execution_mode = UpdateAppJsonBodyExecutionMode(_execution_mode)

        deployment_message = d.pop("deployment_message", UNSET)

        custom_path = d.pop("custom_path", UNSET)

        preserve_on_behalf_of = d.pop("preserve_on_behalf_of", UNSET)

        labels = cast(List[str], d.pop("labels", UNSET))

        _icon = d.pop("icon", UNSET)
        icon: Union[Unset, None, UpdateAppJsonBodyIcon]
        if _icon is None:
            icon = None
        elif isinstance(_icon, Unset):
            icon = UNSET
        else:
            icon = UpdateAppJsonBodyIcon.from_dict(_icon)

        skip_draft_deletion = d.pop("skip_draft_deletion", UNSET)

        allow_kind_change = d.pop("allow_kind_change", UNSET)

        update_app_json_body = cls(
            path=path,
            summary=summary,
            value=value,
            policy=policy,
            execution_mode=execution_mode,
            deployment_message=deployment_message,
            custom_path=custom_path,
            preserve_on_behalf_of=preserve_on_behalf_of,
            labels=labels,
            icon=icon,
            skip_draft_deletion=skip_draft_deletion,
            allow_kind_change=allow_kind_change,
        )

        update_app_json_body.additional_properties = d
        return update_app_json_body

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
