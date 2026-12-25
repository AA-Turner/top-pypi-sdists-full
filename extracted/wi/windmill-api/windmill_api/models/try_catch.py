from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.try_catch_type import TryCatchType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.try_catch_catch_item import TryCatchCatchItem
    from ..models.try_catch_try_item import TryCatchTryItem


T = TypeVar("T", bound="TryCatch")


@_attrs_define
class TryCatch:
    """Runs the steps in 'try' and, when one of them fails after its own retries, the steps in 'catch', which read the
    error as 'error'. A caught error does not fail the flow or run its failure_module. A cancel, the timeout of the
    whole flow, a worker crash and an out of memory kill are never caught. The result of the step is the result of the
    last step that ran

        Attributes:
            try_ (List['TryCatchTryItem']): Steps to execute first
            catch (List['TryCatchCatchItem']): Steps to execute when a step in 'try' fails. Their expressions read the
                caught error as 'error', with 'error.name', 'error.message', 'error.stack' and 'error.step_id'. If empty, the
                error is ignored
            type (TryCatchType):
            catch_if (Union[Unset, str]): JavaScript expression that returns true to handle the error with 'catch'. Use
                'error' for the error, 'flow_input' and 'results.step_id' for steps before this one. If absent, every error is
                caught. When false, the step fails with the error of 'try'
    """

    try_: List["TryCatchTryItem"]
    catch: List["TryCatchCatchItem"]
    type: TryCatchType
    catch_if: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        try_ = []
        for try_item_data in self.try_:
            try_item = try_item_data.to_dict()

            try_.append(try_item)

        catch = []
        for catch_item_data in self.catch:
            catch_item = catch_item_data.to_dict()

            catch.append(catch_item)

        type = self.type.value

        catch_if = self.catch_if

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "try": try_,
                "catch": catch,
                "type": type,
            }
        )
        if catch_if is not UNSET:
            field_dict["catch_if"] = catch_if

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.try_catch_catch_item import TryCatchCatchItem
        from ..models.try_catch_try_item import TryCatchTryItem

        d = src_dict.copy()
        try_ = []
        _try_ = d.pop("try")
        for try_item_data in _try_:
            try_item = TryCatchTryItem.from_dict(try_item_data)

            try_.append(try_item)

        catch = []
        _catch = d.pop("catch")
        for catch_item_data in _catch:
            catch_item = TryCatchCatchItem.from_dict(catch_item_data)

            catch.append(catch_item)

        type = TryCatchType(d.pop("type"))

        catch_if = d.pop("catch_if", UNSET)

        try_catch = cls(
            try_=try_,
            catch=catch,
            type=type,
            catch_if=catch_if,
        )

        try_catch.additional_properties = d
        return try_catch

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
