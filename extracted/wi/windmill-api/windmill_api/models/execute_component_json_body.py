from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.execute_component_json_body_force_viewer_one_of_fields import (
        ExecuteComponentJsonBodyForceViewerOneOfFields,
    )
    from ..models.execute_component_json_body_force_viewer_static_fields import (
        ExecuteComponentJsonBodyForceViewerStaticFields,
    )
    from ..models.execute_component_json_body_raw_code import ExecuteComponentJsonBodyRawCode
    from ..models.execute_component_json_body_run_query_params import ExecuteComponentJsonBodyRunQueryParams
    from ..models.execute_component_json_body_temp_script_refs import ExecuteComponentJsonBodyTempScriptRefs


T = TypeVar("T", bound="ExecuteComponentJsonBody")


@_attrs_define
class ExecuteComponentJsonBody:
    """
    Attributes:
        component (str):
        args (Any):
        path (Union[Unset, str]):
        hash_ (Union[Unset, str]): The version of a `script/<path>` runnable to run. Honored in preview only: a deployed
            app runs the version its policy pins.
        version (Union[Unset, int]):
        raw_code (Union[Unset, ExecuteComponentJsonBodyRawCode]):
        id (Union[Unset, int]):
        force_viewer_static_fields (Union[Unset, ExecuteComponentJsonBodyForceViewerStaticFields]):
        force_viewer_one_of_fields (Union[Unset, ExecuteComponentJsonBodyForceViewerOneOfFields]):
        force_viewer_allow_user_resources (Union[Unset, List[str]]):
        force_viewer_sensitive_inputs (Union[Unset, List[str]]):
        force_viewer_delete_after_secs (Union[Unset, int]):
        run_query_params (Union[Unset, ExecuteComponentJsonBodyRunQueryParams]): Runnable query parameters
        temp_script_refs (Union[Unset, None, ExecuteComponentJsonBodyTempScriptRefs]): Map of relative-import script
            path -> temp storage hash. Only honored for inline-script (raw_code) execution so app dev resolves those imports
            from not-yet-deployed local content.
        on_behalf_of (Union[Unset, None, str]): Preview mode (force_viewer_static_fields set) only: run as this identity
            (an email, `u/<username>` or `g/<group>`) instead of the caller. Naming anyone other than yourself requires
            being an admin or a member of wm_deployers.
        use_drafts (Union[Unset, bool]): Preview mode only: run the caller's own draft of the workspace script a
            `script/<path>` runnable names, instead of its deployed version. `/drafts/linked` lists which drafts that is.
        viewer_data_access (Union[Unset, None, bool]): Preview mode only: the inline runnable's viewer_data_access
            policy setting (run mode reads it from the deployed policy).
    """

    component: str
    args: Any
    path: Union[Unset, str] = UNSET
    hash_: Union[Unset, str] = UNSET
    version: Union[Unset, int] = UNSET
    raw_code: Union[Unset, "ExecuteComponentJsonBodyRawCode"] = UNSET
    id: Union[Unset, int] = UNSET
    force_viewer_static_fields: Union[Unset, "ExecuteComponentJsonBodyForceViewerStaticFields"] = UNSET
    force_viewer_one_of_fields: Union[Unset, "ExecuteComponentJsonBodyForceViewerOneOfFields"] = UNSET
    force_viewer_allow_user_resources: Union[Unset, List[str]] = UNSET
    force_viewer_sensitive_inputs: Union[Unset, List[str]] = UNSET
    force_viewer_delete_after_secs: Union[Unset, int] = UNSET
    run_query_params: Union[Unset, "ExecuteComponentJsonBodyRunQueryParams"] = UNSET
    temp_script_refs: Union[Unset, None, "ExecuteComponentJsonBodyTempScriptRefs"] = UNSET
    on_behalf_of: Union[Unset, None, str] = UNSET
    use_drafts: Union[Unset, bool] = UNSET
    viewer_data_access: Union[Unset, None, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        component = self.component
        args = self.args
        path = self.path
        hash_ = self.hash_
        version = self.version
        raw_code: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.raw_code, Unset):
            raw_code = self.raw_code.to_dict()

        id = self.id
        force_viewer_static_fields: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.force_viewer_static_fields, Unset):
            force_viewer_static_fields = self.force_viewer_static_fields.to_dict()

        force_viewer_one_of_fields: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.force_viewer_one_of_fields, Unset):
            force_viewer_one_of_fields = self.force_viewer_one_of_fields.to_dict()

        force_viewer_allow_user_resources: Union[Unset, List[str]] = UNSET
        if not isinstance(self.force_viewer_allow_user_resources, Unset):
            force_viewer_allow_user_resources = self.force_viewer_allow_user_resources

        force_viewer_sensitive_inputs: Union[Unset, List[str]] = UNSET
        if not isinstance(self.force_viewer_sensitive_inputs, Unset):
            force_viewer_sensitive_inputs = self.force_viewer_sensitive_inputs

        force_viewer_delete_after_secs = self.force_viewer_delete_after_secs
        run_query_params: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.run_query_params, Unset):
            run_query_params = self.run_query_params.to_dict()

        temp_script_refs: Union[Unset, None, Dict[str, Any]] = UNSET
        if not isinstance(self.temp_script_refs, Unset):
            temp_script_refs = self.temp_script_refs.to_dict() if self.temp_script_refs else None

        on_behalf_of = self.on_behalf_of
        use_drafts = self.use_drafts
        viewer_data_access = self.viewer_data_access

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "component": component,
                "args": args,
            }
        )
        if path is not UNSET:
            field_dict["path"] = path
        if hash_ is not UNSET:
            field_dict["hash"] = hash_
        if version is not UNSET:
            field_dict["version"] = version
        if raw_code is not UNSET:
            field_dict["raw_code"] = raw_code
        if id is not UNSET:
            field_dict["id"] = id
        if force_viewer_static_fields is not UNSET:
            field_dict["force_viewer_static_fields"] = force_viewer_static_fields
        if force_viewer_one_of_fields is not UNSET:
            field_dict["force_viewer_one_of_fields"] = force_viewer_one_of_fields
        if force_viewer_allow_user_resources is not UNSET:
            field_dict["force_viewer_allow_user_resources"] = force_viewer_allow_user_resources
        if force_viewer_sensitive_inputs is not UNSET:
            field_dict["force_viewer_sensitive_inputs"] = force_viewer_sensitive_inputs
        if force_viewer_delete_after_secs is not UNSET:
            field_dict["force_viewer_delete_after_secs"] = force_viewer_delete_after_secs
        if run_query_params is not UNSET:
            field_dict["run_query_params"] = run_query_params
        if temp_script_refs is not UNSET:
            field_dict["temp_script_refs"] = temp_script_refs
        if on_behalf_of is not UNSET:
            field_dict["on_behalf_of"] = on_behalf_of
        if use_drafts is not UNSET:
            field_dict["use_drafts"] = use_drafts
        if viewer_data_access is not UNSET:
            field_dict["viewer_data_access"] = viewer_data_access

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.execute_component_json_body_force_viewer_one_of_fields import (
            ExecuteComponentJsonBodyForceViewerOneOfFields,
        )
        from ..models.execute_component_json_body_force_viewer_static_fields import (
            ExecuteComponentJsonBodyForceViewerStaticFields,
        )
        from ..models.execute_component_json_body_raw_code import ExecuteComponentJsonBodyRawCode
        from ..models.execute_component_json_body_run_query_params import ExecuteComponentJsonBodyRunQueryParams
        from ..models.execute_component_json_body_temp_script_refs import ExecuteComponentJsonBodyTempScriptRefs

        d = src_dict.copy()
        component = d.pop("component")

        args = d.pop("args")

        path = d.pop("path", UNSET)

        hash_ = d.pop("hash", UNSET)

        version = d.pop("version", UNSET)

        _raw_code = d.pop("raw_code", UNSET)
        raw_code: Union[Unset, ExecuteComponentJsonBodyRawCode]
        if isinstance(_raw_code, Unset):
            raw_code = UNSET
        else:
            raw_code = ExecuteComponentJsonBodyRawCode.from_dict(_raw_code)

        id = d.pop("id", UNSET)

        _force_viewer_static_fields = d.pop("force_viewer_static_fields", UNSET)
        force_viewer_static_fields: Union[Unset, ExecuteComponentJsonBodyForceViewerStaticFields]
        if isinstance(_force_viewer_static_fields, Unset):
            force_viewer_static_fields = UNSET
        else:
            force_viewer_static_fields = ExecuteComponentJsonBodyForceViewerStaticFields.from_dict(
                _force_viewer_static_fields
            )

        _force_viewer_one_of_fields = d.pop("force_viewer_one_of_fields", UNSET)
        force_viewer_one_of_fields: Union[Unset, ExecuteComponentJsonBodyForceViewerOneOfFields]
        if isinstance(_force_viewer_one_of_fields, Unset):
            force_viewer_one_of_fields = UNSET
        else:
            force_viewer_one_of_fields = ExecuteComponentJsonBodyForceViewerOneOfFields.from_dict(
                _force_viewer_one_of_fields
            )

        force_viewer_allow_user_resources = cast(List[str], d.pop("force_viewer_allow_user_resources", UNSET))

        force_viewer_sensitive_inputs = cast(List[str], d.pop("force_viewer_sensitive_inputs", UNSET))

        force_viewer_delete_after_secs = d.pop("force_viewer_delete_after_secs", UNSET)

        _run_query_params = d.pop("run_query_params", UNSET)
        run_query_params: Union[Unset, ExecuteComponentJsonBodyRunQueryParams]
        if isinstance(_run_query_params, Unset):
            run_query_params = UNSET
        else:
            run_query_params = ExecuteComponentJsonBodyRunQueryParams.from_dict(_run_query_params)

        _temp_script_refs = d.pop("temp_script_refs", UNSET)
        temp_script_refs: Union[Unset, None, ExecuteComponentJsonBodyTempScriptRefs]
        if _temp_script_refs is None:
            temp_script_refs = None
        elif isinstance(_temp_script_refs, Unset):
            temp_script_refs = UNSET
        else:
            temp_script_refs = ExecuteComponentJsonBodyTempScriptRefs.from_dict(_temp_script_refs)

        on_behalf_of = d.pop("on_behalf_of", UNSET)

        use_drafts = d.pop("use_drafts", UNSET)

        viewer_data_access = d.pop("viewer_data_access", UNSET)

        execute_component_json_body = cls(
            component=component,
            args=args,
            path=path,
            hash_=hash_,
            version=version,
            raw_code=raw_code,
            id=id,
            force_viewer_static_fields=force_viewer_static_fields,
            force_viewer_one_of_fields=force_viewer_one_of_fields,
            force_viewer_allow_user_resources=force_viewer_allow_user_resources,
            force_viewer_sensitive_inputs=force_viewer_sensitive_inputs,
            force_viewer_delete_after_secs=force_viewer_delete_after_secs,
            run_query_params=run_query_params,
            temp_script_refs=temp_script_refs,
            on_behalf_of=on_behalf_of,
            use_drafts=use_drafts,
            viewer_data_access=viewer_data_access,
        )

        execute_component_json_body.additional_properties = d
        return execute_component_json_body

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
