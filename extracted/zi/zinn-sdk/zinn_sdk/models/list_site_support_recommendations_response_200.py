from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_site_support_recommendations_response_200_code_care_type_1 import (
        ListSiteSupportRecommendationsResponse200CodeCareType1,
    )
    from ..models.support_recommendation import SupportRecommendation


T = TypeVar("T", bound="ListSiteSupportRecommendationsResponse200")


@_attrs_define
class ListSiteSupportRecommendationsResponse200:
    """
    Attributes:
        items (list[SupportRecommendation]):
        live (int): How many are still open — the number the panel badges.
        code_care (ListSiteSupportRecommendationsResponse200CodeCareType1 | None | Unset): P1-127. The Code Care offer
            the panel shows beside a row whose `code_care_kind` is set, priced by the engine in the org's billing currency.
            `null` for a reseller's client, a white-label brand, an org not in good standing, or when a read failed (never a
            guessed price). Every request is estimated first, so the rate is a "from", never a charge.
    """

    items: list[SupportRecommendation]
    live: int
    code_care: ListSiteSupportRecommendationsResponse200CodeCareType1 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.list_site_support_recommendations_response_200_code_care_type_1 import (
            ListSiteSupportRecommendationsResponse200CodeCareType1,  # noqa: PLC0415
        )

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        live = self.live

        code_care: dict[str, Any] | None | Unset
        if isinstance(self.code_care, Unset):
            code_care = UNSET
        elif isinstance(self.code_care, ListSiteSupportRecommendationsResponse200CodeCareType1):
            code_care = self.code_care.to_dict()
        else:
            code_care = self.code_care

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "live": live,
            }
        )
        if code_care is not UNSET:
            field_dict["code_care"] = code_care

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_site_support_recommendations_response_200_code_care_type_1 import (
            ListSiteSupportRecommendationsResponse200CodeCareType1,  # noqa: PLC0415
        )
        from ..models.support_recommendation import SupportRecommendation  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SupportRecommendation.from_dict(items_item_data)

            items.append(items_item)

        live = d.pop("live")

        def _parse_code_care(data: object) -> ListSiteSupportRecommendationsResponse200CodeCareType1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                code_care_type_1 = ListSiteSupportRecommendationsResponse200CodeCareType1.from_dict(data)

                return code_care_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ListSiteSupportRecommendationsResponse200CodeCareType1 | None | Unset, data)

        code_care = _parse_code_care(d.pop("code_care", UNSET))

        list_site_support_recommendations_response_200 = cls(
            items=items,
            live=live,
            code_care=code_care,
        )

        list_site_support_recommendations_response_200.additional_properties = d
        return list_site_support_recommendations_response_200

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
