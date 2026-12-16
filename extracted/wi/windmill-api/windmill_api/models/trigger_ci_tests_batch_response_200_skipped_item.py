from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="TriggerCiTestsBatchResponse200SkippedItem")


@_attrs_define
class TriggerCiTestsBatchResponse200SkippedItem:
    """
    Attributes:
        test_script_path (str):
        tested_item (str):
        reason (str):
    """

    test_script_path: str
    tested_item: str
    reason: str
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        test_script_path = self.test_script_path
        tested_item = self.tested_item
        reason = self.reason

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "test_script_path": test_script_path,
                "tested_item": tested_item,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        test_script_path = d.pop("test_script_path")

        tested_item = d.pop("tested_item")

        reason = d.pop("reason")

        trigger_ci_tests_batch_response_200_skipped_item = cls(
            test_script_path=test_script_path,
            tested_item=tested_item,
            reason=reason,
        )

        trigger_ci_tests_batch_response_200_skipped_item.additional_properties = d
        return trigger_ci_tests_batch_response_200_skipped_item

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
