from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.try_catch_try_item_suspend_resume_form_schema import TryCatchTryItemSuspendResumeFormSchema


T = TypeVar("T", bound="TryCatchTryItemSuspendResumeForm")


@_attrs_define
class TryCatchTryItemSuspendResumeForm:
    """Form schema for collecting input when resuming

    Attributes:
        schema (Union[Unset, TryCatchTryItemSuspendResumeFormSchema]): JSON Schema for the resume form
    """

    schema: Union[Unset, "TryCatchTryItemSuspendResumeFormSchema"] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        schema: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.schema, Unset):
            schema = self.schema.to_dict()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if schema is not UNSET:
            field_dict["schema"] = schema

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.try_catch_try_item_suspend_resume_form_schema import TryCatchTryItemSuspendResumeFormSchema

        d = src_dict.copy()
        _schema = d.pop("schema", UNSET)
        schema: Union[Unset, TryCatchTryItemSuspendResumeFormSchema]
        if isinstance(_schema, Unset):
            schema = UNSET
        else:
            schema = TryCatchTryItemSuspendResumeFormSchema.from_dict(_schema)

        try_catch_try_item_suspend_resume_form = cls(
            schema=schema,
        )

        try_catch_try_item_suspend_resume_form.additional_properties = d
        return try_catch_try_item_suspend_resume_form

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
