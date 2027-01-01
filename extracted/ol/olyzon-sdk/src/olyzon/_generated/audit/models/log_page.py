from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.decision_log import DecisionLog
    from ..models.outcome_log import OutcomeLog


T = TypeVar("T", bound="LogPage")


@_attrs_define
class LogPage:
    """A page of the org's logs, in the order asked (`sort`).

    Attributes:
        data (list[DecisionLog | OutcomeLog]): This page's items. It may hold fewer than `limit` (those the session
            may not see are left out): only an absent `nextCursor` ends the list.
        next_cursor (str | Unset): The next page's `cursor`: absent on the last page.
    """

    data: list[DecisionLog | OutcomeLog]
    next_cursor: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.decision_log import DecisionLog  # noqa: PLC0415
        from ..models.outcome_log import OutcomeLog  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item: dict[str, Any]
            if isinstance(data_item_data, DecisionLog):
                data_item = data_item_data.to_dict()
            else:
                data_item = data_item_data.to_dict()

            data.append(data_item)

        next_cursor = self.next_cursor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )
        if next_cursor is not UNSET:
            field_dict["nextCursor"] = next_cursor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.decision_log import DecisionLog  # noqa: PLC0415
        from ..models.outcome_log import OutcomeLog  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:

            def _parse_data_item(data: object) -> DecisionLog | OutcomeLog:
                try:
                    if not isinstance(data, dict):
                        raise TypeError()
                    componentsschemas_audit_log_type_0 = DecisionLog.from_dict(data)

                    return componentsschemas_audit_log_type_0
                except (TypeError, ValueError, AttributeError, KeyError):
                    pass
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_audit_log_type_1 = OutcomeLog.from_dict(data)

                return componentsschemas_audit_log_type_1

            data_item = _parse_data_item(data_item_data)

            data.append(data_item)

        next_cursor = d.pop("nextCursor", UNSET)

        log_page = cls(
            data=data,
            next_cursor=next_cursor,
        )

        log_page.additional_properties = d
        return log_page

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
