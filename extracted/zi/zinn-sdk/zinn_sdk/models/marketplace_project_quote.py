from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_project_quote_state import MarketplaceProjectQuoteState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_project_quote_freelancer import MarketplaceProjectQuoteFreelancer
    from ..models.marketplace_project_quote_listing import MarketplaceProjectQuoteListing


T = TypeVar("T", bound="MarketplaceProjectQuote")


@_attrs_define
class MarketplaceProjectQuote:
    """
    Attributes:
        id (UUID):
        project_id (UUID):
        freelancer (MarketplaceProjectQuoteFreelancer):
        listing (MarketplaceProjectQuoteListing):
        price_minor (int):
        currency (str):
        delivery_days (int):
        message (str):
        state (MarketplaceProjectQuoteState):
        created_at (datetime.datetime):
        conversation_id (None | Unset | UUID):
        listing_package_id (None | Unset | UUID): Set once accepted — the reserved package the buyer checks out with.
    """

    id: UUID
    project_id: UUID
    freelancer: MarketplaceProjectQuoteFreelancer
    listing: MarketplaceProjectQuoteListing
    price_minor: int
    currency: str
    delivery_days: int
    message: str
    state: MarketplaceProjectQuoteState
    created_at: datetime.datetime
    conversation_id: None | Unset | UUID = UNSET
    listing_package_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        project_id = str(self.project_id)

        freelancer = self.freelancer.to_dict()

        listing = self.listing.to_dict()

        price_minor = self.price_minor

        currency = self.currency

        delivery_days = self.delivery_days

        message = self.message

        state = self.state.value

        created_at = self.created_at.isoformat()

        conversation_id: None | str | Unset
        if isinstance(self.conversation_id, Unset):
            conversation_id = UNSET
        elif isinstance(self.conversation_id, UUID):
            conversation_id = str(self.conversation_id)
        else:
            conversation_id = self.conversation_id

        listing_package_id: None | str | Unset
        if isinstance(self.listing_package_id, Unset):
            listing_package_id = UNSET
        elif isinstance(self.listing_package_id, UUID):
            listing_package_id = str(self.listing_package_id)
        else:
            listing_package_id = self.listing_package_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "project_id": project_id,
                "freelancer": freelancer,
                "listing": listing,
                "price_minor": price_minor,
                "currency": currency,
                "delivery_days": delivery_days,
                "message": message,
                "state": state,
                "created_at": created_at,
            }
        )
        if conversation_id is not UNSET:
            field_dict["conversation_id"] = conversation_id
        if listing_package_id is not UNSET:
            field_dict["listing_package_id"] = listing_package_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_project_quote_freelancer import MarketplaceProjectQuoteFreelancer  # noqa: PLC0415
        from ..models.marketplace_project_quote_listing import MarketplaceProjectQuoteListing  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        project_id = UUID(d.pop("project_id"))

        freelancer = MarketplaceProjectQuoteFreelancer.from_dict(d.pop("freelancer"))

        listing = MarketplaceProjectQuoteListing.from_dict(d.pop("listing"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        delivery_days = d.pop("delivery_days")

        message = d.pop("message")

        state = MarketplaceProjectQuoteState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_conversation_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                conversation_id_type_0 = UUID(data)

                return conversation_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        conversation_id = _parse_conversation_id(d.pop("conversation_id", UNSET))

        def _parse_listing_package_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_package_id_type_0 = UUID(data)

                return listing_package_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        listing_package_id = _parse_listing_package_id(d.pop("listing_package_id", UNSET))

        marketplace_project_quote = cls(
            id=id,
            project_id=project_id,
            freelancer=freelancer,
            listing=listing,
            price_minor=price_minor,
            currency=currency,
            delivery_days=delivery_days,
            message=message,
            state=state,
            created_at=created_at,
            conversation_id=conversation_id,
            listing_package_id=listing_package_id,
        )

        marketplace_project_quote.additional_properties = d
        return marketplace_project_quote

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
