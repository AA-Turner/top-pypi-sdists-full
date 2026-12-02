from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_move_board_summary_cancel_reasons_item import AiMoveBoardSummaryCancelReasonsItem
    from ..models.ai_move_board_summary_real import AiMoveBoardSummaryReal


T = TypeVar("T", bound="AiMoveBoardSummary")


@_attrs_define
class AiMoveBoardSummary:
    """The AI Move board's product measure (P4-041), over every move: done rate of NON-test moves and the cancel causes
    split test / real.

        Attributes:
            real (AiMoveBoardSummaryReal):
            test_total (int): Moves on our own test/proof orgs (by name), kept out of the rate.
            cancel_reasons (list[AiMoveBoardSummaryCancelReasonsItem]):
    """

    real: AiMoveBoardSummaryReal
    test_total: int
    cancel_reasons: list[AiMoveBoardSummaryCancelReasonsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        real = self.real.to_dict()

        test_total = self.test_total

        cancel_reasons = []
        for cancel_reasons_item_data in self.cancel_reasons:
            cancel_reasons_item = cancel_reasons_item_data.to_dict()
            cancel_reasons.append(cancel_reasons_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "real": real,
                "test_total": test_total,
                "cancel_reasons": cancel_reasons,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_move_board_summary_cancel_reasons_item import AiMoveBoardSummaryCancelReasonsItem  # noqa: PLC0415
        from ..models.ai_move_board_summary_real import AiMoveBoardSummaryReal  # noqa: PLC0415

        d = dict(src_dict)
        real = AiMoveBoardSummaryReal.from_dict(d.pop("real"))

        test_total = d.pop("test_total")

        cancel_reasons = []
        _cancel_reasons = d.pop("cancel_reasons")
        for cancel_reasons_item_data in _cancel_reasons:
            cancel_reasons_item = AiMoveBoardSummaryCancelReasonsItem.from_dict(cancel_reasons_item_data)

            cancel_reasons.append(cancel_reasons_item)

        ai_move_board_summary = cls(
            real=real,
            test_total=test_total,
            cancel_reasons=cancel_reasons,
        )

        ai_move_board_summary.additional_properties = d
        return ai_move_board_summary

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
