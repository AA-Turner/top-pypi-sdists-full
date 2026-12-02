from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_handover_item_state import MarketplaceHandoverItemState
from ..models.marketplace_handover_item_zinn_asset import MarketplaceHandoverItemZinnAsset
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_handover_item_zinn_refusal import MarketplaceHandoverItemZinnRefusal


T = TypeVar("T", bound="MarketplaceHandoverItem")


@_attrs_define
class MarketplaceHandoverItem:
    """
    Attributes:
        id (UUID):
        label (str):
        required (bool): Release gates on the REQUIRED items only. An optional extra a buyer never confirms must not be
            able to strand a seller's money.
        state (MarketplaceHandoverItemState): `transferred` is the seller's claim and is not delivery; only `confirmed`
            — the buyer's act — counts toward release.
        detail (str | Unset):
        seller_note (str | Unset): The seller's evidence — an auth code reference, a screenshot, a note.
        buyer_note (str | Unset):
        flagged_reason (str | Unset):
        transferred_at (datetime.datetime | None | Unset):
        confirmed_at (datetime.datetime | None | Unset):
        zinn_asset (MarketplaceHandoverItemZinnAsset | Unset): `site`, `domain` or `registrant` for a row the platform
            ticks when the asset has moved (docs/714 §3) — a seller cannot mark those transferred, and the buyer cannot
            confirm `registrant` until the domain's registrant record is theirs.
        zinn_refusal (MarketplaceHandoverItemZinnRefusal | Unset): Why the platform could not move the asset yet, as
            codes the screen renders in the reader's language — `code` (`ZONE_COLLISION`, `TRANSFER_REFUSED`, `NOT_SELLERS`,
            `GONE`, `FAILED`) and `blockers`, the site-transfer guard's own codes. Empty once the move has happened.
    """

    id: UUID
    label: str
    required: bool
    state: MarketplaceHandoverItemState
    detail: str | Unset = UNSET
    seller_note: str | Unset = UNSET
    buyer_note: str | Unset = UNSET
    flagged_reason: str | Unset = UNSET
    transferred_at: datetime.datetime | None | Unset = UNSET
    confirmed_at: datetime.datetime | None | Unset = UNSET
    zinn_asset: MarketplaceHandoverItemZinnAsset | Unset = UNSET
    zinn_refusal: MarketplaceHandoverItemZinnRefusal | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        label = self.label

        required = self.required

        state = self.state.value

        detail = self.detail

        seller_note = self.seller_note

        buyer_note = self.buyer_note

        flagged_reason = self.flagged_reason

        transferred_at: None | str | Unset
        if isinstance(self.transferred_at, Unset):
            transferred_at = UNSET
        elif isinstance(self.transferred_at, datetime.datetime):
            transferred_at = self.transferred_at.isoformat()
        else:
            transferred_at = self.transferred_at

        confirmed_at: None | str | Unset
        if isinstance(self.confirmed_at, Unset):
            confirmed_at = UNSET
        elif isinstance(self.confirmed_at, datetime.datetime):
            confirmed_at = self.confirmed_at.isoformat()
        else:
            confirmed_at = self.confirmed_at

        zinn_asset: str | Unset = UNSET
        if not isinstance(self.zinn_asset, Unset):
            zinn_asset = self.zinn_asset.value

        zinn_refusal: dict[str, Any] | Unset = UNSET
        if not isinstance(self.zinn_refusal, Unset):
            zinn_refusal = self.zinn_refusal.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "required": required,
                "state": state,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if seller_note is not UNSET:
            field_dict["seller_note"] = seller_note
        if buyer_note is not UNSET:
            field_dict["buyer_note"] = buyer_note
        if flagged_reason is not UNSET:
            field_dict["flagged_reason"] = flagged_reason
        if transferred_at is not UNSET:
            field_dict["transferred_at"] = transferred_at
        if confirmed_at is not UNSET:
            field_dict["confirmed_at"] = confirmed_at
        if zinn_asset is not UNSET:
            field_dict["zinn_asset"] = zinn_asset
        if zinn_refusal is not UNSET:
            field_dict["zinn_refusal"] = zinn_refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_handover_item_zinn_refusal import MarketplaceHandoverItemZinnRefusal  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        required = d.pop("required")

        state = MarketplaceHandoverItemState(d.pop("state"))

        detail = d.pop("detail", UNSET)

        seller_note = d.pop("seller_note", UNSET)

        buyer_note = d.pop("buyer_note", UNSET)

        flagged_reason = d.pop("flagged_reason", UNSET)

        def _parse_transferred_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                transferred_at_type_0 = datetime.datetime.fromisoformat(data)

                return transferred_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        transferred_at = _parse_transferred_at(d.pop("transferred_at", UNSET))

        def _parse_confirmed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                confirmed_at_type_0 = datetime.datetime.fromisoformat(data)

                return confirmed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        confirmed_at = _parse_confirmed_at(d.pop("confirmed_at", UNSET))

        _zinn_asset = d.pop("zinn_asset", UNSET)
        zinn_asset: MarketplaceHandoverItemZinnAsset | Unset
        if isinstance(_zinn_asset, Unset):
            zinn_asset = UNSET
        else:
            zinn_asset = MarketplaceHandoverItemZinnAsset(_zinn_asset)

        _zinn_refusal = d.pop("zinn_refusal", UNSET)
        zinn_refusal: MarketplaceHandoverItemZinnRefusal | Unset
        if isinstance(_zinn_refusal, Unset):
            zinn_refusal = UNSET
        else:
            zinn_refusal = MarketplaceHandoverItemZinnRefusal.from_dict(_zinn_refusal)

        marketplace_handover_item = cls(
            id=id,
            label=label,
            required=required,
            state=state,
            detail=detail,
            seller_note=seller_note,
            buyer_note=buyer_note,
            flagged_reason=flagged_reason,
            transferred_at=transferred_at,
            confirmed_at=confirmed_at,
            zinn_asset=zinn_asset,
            zinn_refusal=zinn_refusal,
        )

        marketplace_handover_item.additional_properties = d
        return marketplace_handover_item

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
