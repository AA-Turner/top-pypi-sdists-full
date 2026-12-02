from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_listing_update_state import MarketplaceListingUpdateState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_faq import MarketplaceFaq
    from ..models.marketplace_listing_update_field_values import MarketplaceListingUpdateFieldValues
    from ..models.marketplace_listing_update_inclusion_items_item import MarketplaceListingUpdateInclusionItemsItem


T = TypeVar("T", bound="MarketplaceListingUpdate")


@_attrs_define
class MarketplaceListingUpdate:
    """
    Attributes:
        description (str | Unset): s1006 — plain-text long description (blank line between paragraphs, `- ` list lines).
            ⛔ Changing it, the title, the summary or the FAQ on a live third-party listing sends it back to review, like any
            other content change.
        faqs (list[MarketplaceFaq] | Unset): Question/answer pairs; an entry missing either half is dropped.
        inclusion_items (list[MarketplaceListingUpdateInclusionItemsItem] | Unset): The handover checklist a buyer
            confirms receipt of, for an asset-transfer listing (a website, a domain, a Shopify store). The seller composes
            it; the listing type's `handover_template` is offered as `handover_suggestions` on the GET and is never applied
            for them, because a template copied in silently would put "Instagram account" on the order of a seller who has
            not got one — and the buyer would then be entitled to it.

            ⛔ **Money does not release on an asset transfer until every REQUIRED item is buyer-confirmed**, and an order
            with no checklist at all is refused rather than treated as complete. Editing the list on a live listing is
            append-only and bumps `inclusion_revision`, which the buyer sees.
        title (str | Unset):
        summary (str | Unset):
        slug (str | Unset):
        field_values (MarketplaceListingUpdateFieldValues | Unset): Plain `{key: value}` — the envelope is added by the
            engine.
        publish (bool | Unset): Validate against the stamped schema, require a package, recompute the price cache and go
            live — in one transaction.
        state (MarketplaceListingUpdateState | Unset): Take a Zinn® off sale, put it back, or retire it. Applied AFTER
            any value edit in the same request, so the storefront projection is rebuilt once from the state the listing
            actually ends in.

            ⛔ A pause removes the listing from the storefront projection in the same transaction. A pause that leaves it
            searchable is not a pause — it keeps taking enquiries the vendor has been told it will not take.

            ⛔ `archived` is one-way. docs/78 §4.5 archives rather than deletes so the public URL keeps resolving and the
            orders behind it stay explicable; a resurrect path would let one slug come to mean a different thing.
    """

    description: str | Unset = UNSET
    faqs: list[MarketplaceFaq] | Unset = UNSET
    inclusion_items: list[MarketplaceListingUpdateInclusionItemsItem] | Unset = UNSET
    title: str | Unset = UNSET
    summary: str | Unset = UNSET
    slug: str | Unset = UNSET
    field_values: MarketplaceListingUpdateFieldValues | Unset = UNSET
    publish: bool | Unset = UNSET
    state: MarketplaceListingUpdateState | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        description = self.description

        faqs: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.faqs, Unset):
            faqs = []
            for faqs_item_data in self.faqs:
                faqs_item = faqs_item_data.to_dict()
                faqs.append(faqs_item)

        inclusion_items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.inclusion_items, Unset):
            inclusion_items = []
            for inclusion_items_item_data in self.inclusion_items:
                inclusion_items_item = inclusion_items_item_data.to_dict()
                inclusion_items.append(inclusion_items_item)

        title = self.title

        summary = self.summary

        slug = self.slug

        field_values: dict[str, Any] | Unset = UNSET
        if not isinstance(self.field_values, Unset):
            field_values = self.field_values.to_dict()

        publish = self.publish

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if description is not UNSET:
            field_dict["description"] = description
        if faqs is not UNSET:
            field_dict["faqs"] = faqs
        if inclusion_items is not UNSET:
            field_dict["inclusion_items"] = inclusion_items
        if title is not UNSET:
            field_dict["title"] = title
        if summary is not UNSET:
            field_dict["summary"] = summary
        if slug is not UNSET:
            field_dict["slug"] = slug
        if field_values is not UNSET:
            field_dict["field_values"] = field_values
        if publish is not UNSET:
            field_dict["publish"] = publish
        if state is not UNSET:
            field_dict["state"] = state

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_faq import MarketplaceFaq  # noqa: PLC0415
        from ..models.marketplace_listing_update_field_values import MarketplaceListingUpdateFieldValues  # noqa: PLC0415
        from ..models.marketplace_listing_update_inclusion_items_item import MarketplaceListingUpdateInclusionItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        description = d.pop("description", UNSET)

        _faqs = d.pop("faqs", UNSET)
        faqs: list[MarketplaceFaq] | Unset = UNSET
        if _faqs is not UNSET:
            faqs = []
            for faqs_item_data in _faqs:
                faqs_item = MarketplaceFaq.from_dict(faqs_item_data)

                faqs.append(faqs_item)

        _inclusion_items = d.pop("inclusion_items", UNSET)
        inclusion_items: list[MarketplaceListingUpdateInclusionItemsItem] | Unset = UNSET
        if _inclusion_items is not UNSET:
            inclusion_items = []
            for inclusion_items_item_data in _inclusion_items:
                inclusion_items_item = MarketplaceListingUpdateInclusionItemsItem.from_dict(inclusion_items_item_data)

                inclusion_items.append(inclusion_items_item)

        title = d.pop("title", UNSET)

        summary = d.pop("summary", UNSET)

        slug = d.pop("slug", UNSET)

        _field_values = d.pop("field_values", UNSET)
        field_values: MarketplaceListingUpdateFieldValues | Unset
        if isinstance(_field_values, Unset):
            field_values = UNSET
        else:
            field_values = MarketplaceListingUpdateFieldValues.from_dict(_field_values)

        publish = d.pop("publish", UNSET)

        _state = d.pop("state", UNSET)
        state: MarketplaceListingUpdateState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = MarketplaceListingUpdateState(_state)

        marketplace_listing_update = cls(
            description=description,
            faqs=faqs,
            inclusion_items=inclusion_items,
            title=title,
            summary=summary,
            slug=slug,
            field_values=field_values,
            publish=publish,
            state=state,
        )

        marketplace_listing_update.additional_properties = d
        return marketplace_listing_update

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
