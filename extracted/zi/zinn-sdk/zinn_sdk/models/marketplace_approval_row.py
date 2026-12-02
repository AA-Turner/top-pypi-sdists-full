from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_policy_match import MarketplacePolicyMatch


T = TypeVar("T", bound="MarketplaceApprovalRow")


@_attrs_define
class MarketplaceApprovalRow:
    """
    Attributes:
        review_id (UUID):
        listing_id (UUID):
        title (str):
        state (str):
        vendor_id (UUID):
        first_submission (bool): The first thing this VENDOR has ever submitted — not this listing. A vendor's second
            listing is not a first submission however new it is, which is what makes the filter worth having.
        submitted_at (datetime.datetime):
        age_hours (float): Computed by the engine. A console deriving it from a timestamp would be a second
            implementation of the SLA, and the two disagree the first time a clock moves.
        slug (str | Unset):
        marketplace_key (str | Unset):
        listing_type_key (str | Unset):
        category_path (None | str | Unset):
        vendor_display_name (str | Unset):
        vendor_state (str | Unset):
        policy_matches (list[MarketplacePolicyMatch] | Unset):
        price_minor (int | Unset):
        price_max_minor (int | Unset):
        currency (str | Unset):
    """

    review_id: UUID
    listing_id: UUID
    title: str
    state: str
    vendor_id: UUID
    first_submission: bool
    submitted_at: datetime.datetime
    age_hours: float
    slug: str | Unset = UNSET
    marketplace_key: str | Unset = UNSET
    listing_type_key: str | Unset = UNSET
    category_path: None | str | Unset = UNSET
    vendor_display_name: str | Unset = UNSET
    vendor_state: str | Unset = UNSET
    policy_matches: list[MarketplacePolicyMatch] | Unset = UNSET
    price_minor: int | Unset = UNSET
    price_max_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        review_id = str(self.review_id)

        listing_id = str(self.listing_id)

        title = self.title

        state = self.state

        vendor_id = str(self.vendor_id)

        first_submission = self.first_submission

        submitted_at = self.submitted_at.isoformat()

        age_hours = self.age_hours

        slug = self.slug

        marketplace_key = self.marketplace_key

        listing_type_key = self.listing_type_key

        category_path: None | str | Unset
        if isinstance(self.category_path, Unset):
            category_path = UNSET
        else:
            category_path = self.category_path

        vendor_display_name = self.vendor_display_name

        vendor_state = self.vendor_state

        policy_matches: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.policy_matches, Unset):
            policy_matches = []
            for policy_matches_item_data in self.policy_matches:
                policy_matches_item = policy_matches_item_data.to_dict()
                policy_matches.append(policy_matches_item)

        price_minor = self.price_minor

        price_max_minor = self.price_max_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "review_id": review_id,
                "listing_id": listing_id,
                "title": title,
                "state": state,
                "vendor_id": vendor_id,
                "first_submission": first_submission,
                "submitted_at": submitted_at,
                "age_hours": age_hours,
            }
        )
        if slug is not UNSET:
            field_dict["slug"] = slug
        if marketplace_key is not UNSET:
            field_dict["marketplace_key"] = marketplace_key
        if listing_type_key is not UNSET:
            field_dict["listing_type_key"] = listing_type_key
        if category_path is not UNSET:
            field_dict["category_path"] = category_path
        if vendor_display_name is not UNSET:
            field_dict["vendor_display_name"] = vendor_display_name
        if vendor_state is not UNSET:
            field_dict["vendor_state"] = vendor_state
        if policy_matches is not UNSET:
            field_dict["policy_matches"] = policy_matches
        if price_minor is not UNSET:
            field_dict["price_minor"] = price_minor
        if price_max_minor is not UNSET:
            field_dict["price_max_minor"] = price_max_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_policy_match import MarketplacePolicyMatch  # noqa: PLC0415

        d = dict(src_dict)
        review_id = UUID(d.pop("review_id"))

        listing_id = UUID(d.pop("listing_id"))

        title = d.pop("title")

        state = d.pop("state")

        vendor_id = UUID(d.pop("vendor_id"))

        first_submission = d.pop("first_submission")

        submitted_at = datetime.datetime.fromisoformat(d.pop("submitted_at"))

        age_hours = d.pop("age_hours")

        slug = d.pop("slug", UNSET)

        marketplace_key = d.pop("marketplace_key", UNSET)

        listing_type_key = d.pop("listing_type_key", UNSET)

        def _parse_category_path(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        category_path = _parse_category_path(d.pop("category_path", UNSET))

        vendor_display_name = d.pop("vendor_display_name", UNSET)

        vendor_state = d.pop("vendor_state", UNSET)

        _policy_matches = d.pop("policy_matches", UNSET)
        policy_matches: list[MarketplacePolicyMatch] | Unset = UNSET
        if _policy_matches is not UNSET:
            policy_matches = []
            for policy_matches_item_data in _policy_matches:
                policy_matches_item = MarketplacePolicyMatch.from_dict(policy_matches_item_data)

                policy_matches.append(policy_matches_item)

        price_minor = d.pop("price_minor", UNSET)

        price_max_minor = d.pop("price_max_minor", UNSET)

        currency = d.pop("currency", UNSET)

        marketplace_approval_row = cls(
            review_id=review_id,
            listing_id=listing_id,
            title=title,
            state=state,
            vendor_id=vendor_id,
            first_submission=first_submission,
            submitted_at=submitted_at,
            age_hours=age_hours,
            slug=slug,
            marketplace_key=marketplace_key,
            listing_type_key=listing_type_key,
            category_path=category_path,
            vendor_display_name=vendor_display_name,
            vendor_state=vendor_state,
            policy_matches=policy_matches,
            price_minor=price_minor,
            price_max_minor=price_max_minor,
            currency=currency,
        )

        marketplace_approval_row.additional_properties = d
        return marketplace_approval_row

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
