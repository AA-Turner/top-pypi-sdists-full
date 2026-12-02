from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.compute_server_site_move_candidates_data_item import ComputeServerSiteMoveCandidatesDataItem


T = TypeVar("T", bound="ComputeServerSiteMoveCandidates")


@_attrs_define
class ComputeServerSiteMoveCandidates:
    """The sites that can move onto one server, and whether it can take one now.

    Attributes:
        server_id (UUID):
        can_move (bool):
        refusal (None | str):
        data (list[ComputeServerSiteMoveCandidatesDataItem]):
    """

    server_id: UUID
    can_move: bool
    refusal: None | str
    data: list[ComputeServerSiteMoveCandidatesDataItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        can_move = self.can_move

        refusal: None | str
        refusal = self.refusal

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "server_id": server_id,
                "can_move": can_move,
                "refusal": refusal,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_site_move_candidates_data_item import ComputeServerSiteMoveCandidatesDataItem  # noqa: PLC0415

        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        can_move = d.pop("can_move")

        def _parse_refusal(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        refusal = _parse_refusal(d.pop("refusal"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ComputeServerSiteMoveCandidatesDataItem.from_dict(data_item_data)

            data.append(data_item)

        compute_server_site_move_candidates = cls(
            server_id=server_id,
            can_move=can_move,
            refusal=refusal,
            data=data,
        )

        compute_server_site_move_candidates.additional_properties = d
        return compute_server_site_move_candidates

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
