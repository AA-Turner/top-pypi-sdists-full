from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_offering_input_objective import AdsOfferingInputObjective
from ..models.ads_offering_kind import AdsOfferingKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_offering_input_markets_item import AdsOfferingInputMarketsItem


T = TypeVar("T", bound="UpdateAdsOfferingBody")


@_attrs_define
class UpdateAdsOfferingBody:
    """
    Attributes:
        org_id (UUID | Unset): On create, which of the caller's organisations owns it (required when there are several).
        archived (bool | Unset): On update, archive (true) or restore (false) the offering.
        name (str | Unset):
        kind (AdsOfferingKind | Unset):
        tags (list[str] | Unset):
        urls (list[str] | Unset):
        markets (list[AdsOfferingInputMarketsItem] | Unset):
        monthly_budget_minor (int | None | Unset):
        currency (str | Unset):
        objective (AdsOfferingInputObjective | Unset):
    """

    org_id: UUID | Unset = UNSET
    archived: bool | Unset = UNSET
    name: str | Unset = UNSET
    kind: AdsOfferingKind | Unset = UNSET
    tags: list[str] | Unset = UNSET
    urls: list[str] | Unset = UNSET
    markets: list[AdsOfferingInputMarketsItem] | Unset = UNSET
    monthly_budget_minor: int | None | Unset = UNSET
    currency: str | Unset = UNSET
    objective: AdsOfferingInputObjective | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        archived = self.archived

        name = self.name

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        tags: list[str] | Unset = UNSET
        if not isinstance(self.tags, Unset):
            tags = self.tags

        urls: list[str] | Unset = UNSET
        if not isinstance(self.urls, Unset):
            urls = self.urls

        markets: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.markets, Unset):
            markets = []
            for markets_item_data in self.markets:
                markets_item = markets_item_data.to_dict()
                markets.append(markets_item)

        monthly_budget_minor: int | None | Unset
        if isinstance(self.monthly_budget_minor, Unset):
            monthly_budget_minor = UNSET
        else:
            monthly_budget_minor = self.monthly_budget_minor

        currency = self.currency

        objective: str | Unset = UNSET
        if not isinstance(self.objective, Unset):
            objective = self.objective.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if archived is not UNSET:
            field_dict["archived"] = archived
        if name is not UNSET:
            field_dict["name"] = name
        if kind is not UNSET:
            field_dict["kind"] = kind
        if tags is not UNSET:
            field_dict["tags"] = tags
        if urls is not UNSET:
            field_dict["urls"] = urls
        if markets is not UNSET:
            field_dict["markets"] = markets
        if monthly_budget_minor is not UNSET:
            field_dict["monthly_budget_minor"] = monthly_budget_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if objective is not UNSET:
            field_dict["objective"] = objective

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_offering_input_markets_item import AdsOfferingInputMarketsItem  # noqa: PLC0415

        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        archived = d.pop("archived", UNSET)

        name = d.pop("name", UNSET)

        _kind = d.pop("kind", UNSET)
        kind: AdsOfferingKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = AdsOfferingKind(_kind)

        tags = cast(list[str], d.pop("tags", UNSET))

        urls = cast(list[str], d.pop("urls", UNSET))

        _markets = d.pop("markets", UNSET)
        markets: list[AdsOfferingInputMarketsItem] | Unset = UNSET
        if _markets is not UNSET:
            markets = []
            for markets_item_data in _markets:
                markets_item = AdsOfferingInputMarketsItem.from_dict(markets_item_data)

                markets.append(markets_item)

        def _parse_monthly_budget_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        monthly_budget_minor = _parse_monthly_budget_minor(d.pop("monthly_budget_minor", UNSET))

        currency = d.pop("currency", UNSET)

        _objective = d.pop("objective", UNSET)
        objective: AdsOfferingInputObjective | Unset
        if isinstance(_objective, Unset):
            objective = UNSET
        else:
            objective = AdsOfferingInputObjective(_objective)

        update_ads_offering_body = cls(
            org_id=org_id,
            archived=archived,
            name=name,
            kind=kind,
            tags=tags,
            urls=urls,
            markets=markets,
            monthly_budget_minor=monthly_budget_minor,
            currency=currency,
            objective=objective,
        )

        update_ads_offering_body.additional_properties = d
        return update_ads_offering_body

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
