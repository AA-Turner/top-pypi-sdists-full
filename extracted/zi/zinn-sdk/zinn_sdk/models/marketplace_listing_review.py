from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_field_definition import MarketplaceFieldDefinition
    from ..models.marketplace_listing_reveal import MarketplaceListingReveal
    from ..models.marketplace_policy_match import MarketplacePolicyMatch
    from ..models.marketplace_public_listing import MarketplacePublicListing
    from ..models.marketplace_review_history_entry import MarketplaceReviewHistoryEntry
    from ..models.marketplace_review_raw import MarketplaceReviewRaw
    from ..models.marketplace_review_vendor import MarketplaceReviewVendor


T = TypeVar("T", bound="MarketplaceListingReview")


@_attrs_define
class MarketplaceListingReview:
    """
    Attributes:
        listing_id (UUID):
        state (str):
        vendor (MarketplaceReviewVendor):
        rendered (MarketplacePublicListing):
        raw (MarketplaceReviewRaw): What the Zinner® actually stored, envelope and all.
        field_schema (list[MarketplaceFieldDefinition]):
        history (list[MarketplaceReviewHistoryEntry]):
        marketplace_key (str | Unset):
        reveal (MarketplaceListingReveal | None | Unset):
        policy_matches (list[MarketplacePolicyMatch] | Unset):
    """

    listing_id: UUID
    state: str
    vendor: MarketplaceReviewVendor
    rendered: MarketplacePublicListing
    raw: MarketplaceReviewRaw
    field_schema: list[MarketplaceFieldDefinition]
    history: list[MarketplaceReviewHistoryEntry]
    marketplace_key: str | Unset = UNSET
    reveal: MarketplaceListingReveal | None | Unset = UNSET
    policy_matches: list[MarketplacePolicyMatch] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_listing_reveal import MarketplaceListingReveal  # noqa: PLC0415

        listing_id = str(self.listing_id)

        state = self.state

        vendor = self.vendor.to_dict()

        rendered = self.rendered.to_dict()

        raw = self.raw.to_dict()

        field_schema = []
        for field_schema_item_data in self.field_schema:
            field_schema_item = field_schema_item_data.to_dict()
            field_schema.append(field_schema_item)

        history = []
        for history_item_data in self.history:
            history_item = history_item_data.to_dict()
            history.append(history_item)

        marketplace_key = self.marketplace_key

        reveal: dict[str, Any] | None | Unset
        if isinstance(self.reveal, Unset):
            reveal = UNSET
        elif isinstance(self.reveal, MarketplaceListingReveal):
            reveal = self.reveal.to_dict()
        else:
            reveal = self.reveal

        policy_matches: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.policy_matches, Unset):
            policy_matches = []
            for policy_matches_item_data in self.policy_matches:
                policy_matches_item = policy_matches_item_data.to_dict()
                policy_matches.append(policy_matches_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "listing_id": listing_id,
                "state": state,
                "vendor": vendor,
                "rendered": rendered,
                "raw": raw,
                "field_schema": field_schema,
                "history": history,
            }
        )
        if marketplace_key is not UNSET:
            field_dict["marketplace_key"] = marketplace_key
        if reveal is not UNSET:
            field_dict["reveal"] = reveal
        if policy_matches is not UNSET:
            field_dict["policy_matches"] = policy_matches

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_field_definition import MarketplaceFieldDefinition  # noqa: PLC0415
        from ..models.marketplace_listing_reveal import MarketplaceListingReveal  # noqa: PLC0415
        from ..models.marketplace_policy_match import MarketplacePolicyMatch  # noqa: PLC0415
        from ..models.marketplace_public_listing import MarketplacePublicListing  # noqa: PLC0415
        from ..models.marketplace_review_history_entry import MarketplaceReviewHistoryEntry  # noqa: PLC0415
        from ..models.marketplace_review_raw import MarketplaceReviewRaw  # noqa: PLC0415
        from ..models.marketplace_review_vendor import MarketplaceReviewVendor  # noqa: PLC0415

        d = dict(src_dict)
        listing_id = UUID(d.pop("listing_id"))

        state = d.pop("state")

        vendor = MarketplaceReviewVendor.from_dict(d.pop("vendor"))

        rendered = MarketplacePublicListing.from_dict(d.pop("rendered"))

        raw = MarketplaceReviewRaw.from_dict(d.pop("raw"))

        field_schema = []
        _field_schema = d.pop("field_schema")
        for field_schema_item_data in _field_schema:
            field_schema_item = MarketplaceFieldDefinition.from_dict(field_schema_item_data)

            field_schema.append(field_schema_item)

        history = []
        _history = d.pop("history")
        for history_item_data in _history:
            history_item = MarketplaceReviewHistoryEntry.from_dict(history_item_data)

            history.append(history_item)

        marketplace_key = d.pop("marketplace_key", UNSET)

        def _parse_reveal(data: object) -> MarketplaceListingReveal | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                reveal_type_1 = MarketplaceListingReveal.from_dict(data)

                return reveal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceListingReveal | None | Unset, data)

        reveal = _parse_reveal(d.pop("reveal", UNSET))

        _policy_matches = d.pop("policy_matches", UNSET)
        policy_matches: list[MarketplacePolicyMatch] | Unset = UNSET
        if _policy_matches is not UNSET:
            policy_matches = []
            for policy_matches_item_data in _policy_matches:
                policy_matches_item = MarketplacePolicyMatch.from_dict(policy_matches_item_data)

                policy_matches.append(policy_matches_item)

        marketplace_listing_review = cls(
            listing_id=listing_id,
            state=state,
            vendor=vendor,
            rendered=rendered,
            raw=raw,
            field_schema=field_schema,
            history=history,
            marketplace_key=marketplace_key,
            reveal=reveal,
            policy_matches=policy_matches,
        )

        marketplace_listing_review.additional_properties = d
        return marketplace_listing_review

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
