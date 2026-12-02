from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.zinn_campaigns_registration_admin import ZinnCampaignsRegistrationAdmin


T = TypeVar("T", bound="ListZinnCampaignsRegistrationsResponse200")


@_attrs_define
class ListZinnCampaignsRegistrationsResponse200:
    """
    Attributes:
        data (list[ZinnCampaignsRegistrationAdmin]):
        next_after (None | UUID):
    """

    data: list[ZinnCampaignsRegistrationAdmin]
    next_after: None | UUID

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        next_after: None | str
        if isinstance(self.next_after, UUID):
            next_after = str(self.next_after)
        else:
            next_after = self.next_after

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "next_after": next_after,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_campaigns_registration_admin import ZinnCampaignsRegistrationAdmin  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ZinnCampaignsRegistrationAdmin.from_dict(data_item_data)

            data.append(data_item)

        def _parse_next_after(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_after_type_0 = UUID(data)

                return next_after_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        next_after = _parse_next_after(d.pop("next_after"))

        list_zinn_campaigns_registrations_response_200 = cls(
            data=data,
            next_after=next_after,
        )

        return list_zinn_campaigns_registrations_response_200
