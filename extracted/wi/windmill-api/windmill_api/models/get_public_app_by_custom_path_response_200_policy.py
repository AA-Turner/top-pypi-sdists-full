from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_public_app_by_custom_path_response_200_policy_execution_mode import (
    GetPublicAppByCustomPathResponse200PolicyExecutionMode,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.get_public_app_by_custom_path_response_200_policy_allowed_s3_keys_item import (
        GetPublicAppByCustomPathResponse200PolicyAllowedS3KeysItem,
    )
    from ..models.get_public_app_by_custom_path_response_200_policy_s3_inputs_item import (
        GetPublicAppByCustomPathResponse200PolicyS3InputsItem,
    )
    from ..models.get_public_app_by_custom_path_response_200_policy_triggerables import (
        GetPublicAppByCustomPathResponse200PolicyTriggerables,
    )
    from ..models.get_public_app_by_custom_path_response_200_policy_triggerables_v2 import (
        GetPublicAppByCustomPathResponse200PolicyTriggerablesV2,
    )


T = TypeVar("T", bound="GetPublicAppByCustomPathResponse200Policy")


@_attrs_define
class GetPublicAppByCustomPathResponse200Policy:
    """
    Attributes:
        triggerables (Union[Unset, GetPublicAppByCustomPathResponse200PolicyTriggerables]):
        triggerables_v2 (Union[Unset, GetPublicAppByCustomPathResponse200PolicyTriggerablesV2]):
        s3_inputs (Union[Unset, List['GetPublicAppByCustomPathResponse200PolicyS3InputsItem']]):
        allowed_s3_keys (Union[Unset, List['GetPublicAppByCustomPathResponse200PolicyAllowedS3KeysItem']]):
        execution_mode (Union[Unset, GetPublicAppByCustomPathResponse200PolicyExecutionMode]): Who may open the app, and
            who its runnables execute as. Optional, and what omitting it means depends on the operation: creating an app
            defaults it to `publisher` (runs on behalf of the app's publisher and requires an authenticated viewer), while
            updating one keeps the mode the app is already deployed under. Neither `anonymous`, which makes the app publicly
            executable, nor `guest`, which opens it to anyone the identity provider authenticates, is ever assumed. Widening
            an app to `guest` is gated by the `RestrictGuestAppDeployment` protection rule
        on_behalf_of (Union[Unset, str]): The user or group the app runs as in anonymous or publisher mode (e.g.
            'u/admin' or 'g/mygroup'). The authority for the app's identity.
        on_behalf_of_email (Union[Unset, str]): Address of `on_behalf_of`, written through from it on every save and
            returned as stored. Optional; when absent it is derived from `on_behalf_of`. Sending it is optional too; it must
            name the same account as `on_behalf_of`, and a pair that disagrees is rejected.
        sandbox (Union[Unset, bool]): App sandbox isolation. When true or absent the app is isolated from each viewer's
            Windmill session. New apps always run isolated: the server stores true on create and refuses false, except on an
            app that was not isolated when this rule came in (`sandbox_optional`), where false runs the app same-origin with
            the session of viewers who are members of the app's workspace; anonymous viewers and everyone else always get
            the isolated render.
        frontend_sdk_scopes (Union[Unset, List[str]]): Raw apps: author-declared scopes for the frontend SDK token.
            Takes effect only when `sandbox` is also true — an unsandboxed bundle runs with the viewer's own session, so no
            token is advertised or minted for it and this list stays inert. On a sandboxed app a non-empty list lets viewers
            mint (after consenting) a short-lived token carrying their own identity restricted to these scopes, handed to
            the app bundle so `windmill-client` calls run as the viewer. Must be a subset of the server's curated allowlist
            (jobs:run, jobs:read, users:read, resources:read, variables:read, flow_conversations:read,
            flow_conversations:write). Every such token can call whoami without consent, whether `users:read` is declared or
            not.
    """

    triggerables: Union[Unset, "GetPublicAppByCustomPathResponse200PolicyTriggerables"] = UNSET
    triggerables_v2: Union[Unset, "GetPublicAppByCustomPathResponse200PolicyTriggerablesV2"] = UNSET
    s3_inputs: Union[Unset, List["GetPublicAppByCustomPathResponse200PolicyS3InputsItem"]] = UNSET
    allowed_s3_keys: Union[Unset, List["GetPublicAppByCustomPathResponse200PolicyAllowedS3KeysItem"]] = UNSET
    execution_mode: Union[Unset, GetPublicAppByCustomPathResponse200PolicyExecutionMode] = UNSET
    on_behalf_of: Union[Unset, str] = UNSET
    on_behalf_of_email: Union[Unset, str] = UNSET
    sandbox: Union[Unset, bool] = UNSET
    frontend_sdk_scopes: Union[Unset, List[str]] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        triggerables: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.triggerables, Unset):
            triggerables = self.triggerables.to_dict()

        triggerables_v2: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.triggerables_v2, Unset):
            triggerables_v2 = self.triggerables_v2.to_dict()

        s3_inputs: Union[Unset, List[Dict[str, Any]]] = UNSET
        if not isinstance(self.s3_inputs, Unset):
            s3_inputs = []
            for s3_inputs_item_data in self.s3_inputs:
                s3_inputs_item = s3_inputs_item_data.to_dict()

                s3_inputs.append(s3_inputs_item)

        allowed_s3_keys: Union[Unset, List[Dict[str, Any]]] = UNSET
        if not isinstance(self.allowed_s3_keys, Unset):
            allowed_s3_keys = []
            for allowed_s3_keys_item_data in self.allowed_s3_keys:
                allowed_s3_keys_item = allowed_s3_keys_item_data.to_dict()

                allowed_s3_keys.append(allowed_s3_keys_item)

        execution_mode: Union[Unset, str] = UNSET
        if not isinstance(self.execution_mode, Unset):
            execution_mode = self.execution_mode.value

        on_behalf_of = self.on_behalf_of
        on_behalf_of_email = self.on_behalf_of_email
        sandbox = self.sandbox
        frontend_sdk_scopes: Union[Unset, List[str]] = UNSET
        if not isinstance(self.frontend_sdk_scopes, Unset):
            frontend_sdk_scopes = self.frontend_sdk_scopes

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if triggerables is not UNSET:
            field_dict["triggerables"] = triggerables
        if triggerables_v2 is not UNSET:
            field_dict["triggerables_v2"] = triggerables_v2
        if s3_inputs is not UNSET:
            field_dict["s3_inputs"] = s3_inputs
        if allowed_s3_keys is not UNSET:
            field_dict["allowed_s3_keys"] = allowed_s3_keys
        if execution_mode is not UNSET:
            field_dict["execution_mode"] = execution_mode
        if on_behalf_of is not UNSET:
            field_dict["on_behalf_of"] = on_behalf_of
        if on_behalf_of_email is not UNSET:
            field_dict["on_behalf_of_email"] = on_behalf_of_email
        if sandbox is not UNSET:
            field_dict["sandbox"] = sandbox
        if frontend_sdk_scopes is not UNSET:
            field_dict["frontend_sdk_scopes"] = frontend_sdk_scopes

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.get_public_app_by_custom_path_response_200_policy_allowed_s3_keys_item import (
            GetPublicAppByCustomPathResponse200PolicyAllowedS3KeysItem,
        )
        from ..models.get_public_app_by_custom_path_response_200_policy_s3_inputs_item import (
            GetPublicAppByCustomPathResponse200PolicyS3InputsItem,
        )
        from ..models.get_public_app_by_custom_path_response_200_policy_triggerables import (
            GetPublicAppByCustomPathResponse200PolicyTriggerables,
        )
        from ..models.get_public_app_by_custom_path_response_200_policy_triggerables_v2 import (
            GetPublicAppByCustomPathResponse200PolicyTriggerablesV2,
        )

        d = src_dict.copy()
        _triggerables = d.pop("triggerables", UNSET)
        triggerables: Union[Unset, GetPublicAppByCustomPathResponse200PolicyTriggerables]
        if isinstance(_triggerables, Unset):
            triggerables = UNSET
        else:
            triggerables = GetPublicAppByCustomPathResponse200PolicyTriggerables.from_dict(_triggerables)

        _triggerables_v2 = d.pop("triggerables_v2", UNSET)
        triggerables_v2: Union[Unset, GetPublicAppByCustomPathResponse200PolicyTriggerablesV2]
        if isinstance(_triggerables_v2, Unset):
            triggerables_v2 = UNSET
        else:
            triggerables_v2 = GetPublicAppByCustomPathResponse200PolicyTriggerablesV2.from_dict(_triggerables_v2)

        s3_inputs = []
        _s3_inputs = d.pop("s3_inputs", UNSET)
        for s3_inputs_item_data in _s3_inputs or []:
            s3_inputs_item = GetPublicAppByCustomPathResponse200PolicyS3InputsItem.from_dict(s3_inputs_item_data)

            s3_inputs.append(s3_inputs_item)

        allowed_s3_keys = []
        _allowed_s3_keys = d.pop("allowed_s3_keys", UNSET)
        for allowed_s3_keys_item_data in _allowed_s3_keys or []:
            allowed_s3_keys_item = GetPublicAppByCustomPathResponse200PolicyAllowedS3KeysItem.from_dict(
                allowed_s3_keys_item_data
            )

            allowed_s3_keys.append(allowed_s3_keys_item)

        _execution_mode = d.pop("execution_mode", UNSET)
        execution_mode: Union[Unset, GetPublicAppByCustomPathResponse200PolicyExecutionMode]
        if isinstance(_execution_mode, Unset):
            execution_mode = UNSET
        else:
            execution_mode = GetPublicAppByCustomPathResponse200PolicyExecutionMode(_execution_mode)

        on_behalf_of = d.pop("on_behalf_of", UNSET)

        on_behalf_of_email = d.pop("on_behalf_of_email", UNSET)

        sandbox = d.pop("sandbox", UNSET)

        frontend_sdk_scopes = cast(List[str], d.pop("frontend_sdk_scopes", UNSET))

        get_public_app_by_custom_path_response_200_policy = cls(
            triggerables=triggerables,
            triggerables_v2=triggerables_v2,
            s3_inputs=s3_inputs,
            allowed_s3_keys=allowed_s3_keys,
            execution_mode=execution_mode,
            on_behalf_of=on_behalf_of,
            on_behalf_of_email=on_behalf_of_email,
            sandbox=sandbox,
            frontend_sdk_scopes=frontend_sdk_scopes,
        )

        get_public_app_by_custom_path_response_200_policy.additional_properties = d
        return get_public_app_by_custom_path_response_200_policy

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
