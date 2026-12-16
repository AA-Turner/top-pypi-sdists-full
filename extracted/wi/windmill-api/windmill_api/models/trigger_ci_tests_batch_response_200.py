from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.trigger_ci_tests_batch_response_200_skipped_item import TriggerCiTestsBatchResponse200SkippedItem


T = TypeVar("T", bound="TriggerCiTestsBatchResponse200")


@_attrs_define
class TriggerCiTestsBatchResponse200:
    """
    Attributes:
        pending (List[str]):
        job_ids (List[str]):
        skipped (List['TriggerCiTestsBatchResponse200SkippedItem']):
    """

    pending: List[str]
    job_ids: List[str]
    skipped: List["TriggerCiTestsBatchResponse200SkippedItem"]
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        pending = self.pending

        job_ids = self.job_ids

        skipped = []
        for skipped_item_data in self.skipped:
            skipped_item = skipped_item_data.to_dict()

            skipped.append(skipped_item)

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "pending": pending,
                "job_ids": job_ids,
                "skipped": skipped,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.trigger_ci_tests_batch_response_200_skipped_item import TriggerCiTestsBatchResponse200SkippedItem

        d = src_dict.copy()
        pending = cast(List[str], d.pop("pending"))

        job_ids = cast(List[str], d.pop("job_ids"))

        skipped = []
        _skipped = d.pop("skipped")
        for skipped_item_data in _skipped:
            skipped_item = TriggerCiTestsBatchResponse200SkippedItem.from_dict(skipped_item_data)

            skipped.append(skipped_item)

        trigger_ci_tests_batch_response_200 = cls(
            pending=pending,
            job_ids=job_ids,
            skipped=skipped,
        )

        trigger_ci_tests_batch_response_200.additional_properties = d
        return trigger_ci_tests_batch_response_200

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
