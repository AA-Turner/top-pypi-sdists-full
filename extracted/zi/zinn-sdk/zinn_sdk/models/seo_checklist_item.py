from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_checklist_item_kind import SeoChecklistItemKind
from ..models.seo_checklist_item_state import SeoChecklistItemState

if TYPE_CHECKING:
    from ..models.seo_checklist_item_instructions import SeoChecklistItemInstructions


T = TypeVar("T", bound="SeoChecklistItem")


@_attrs_define
class SeoChecklistItem:
    """
    Attributes:
        id (UUID):
        kind (SeoChecklistItemKind):
        state (SeoChecklistItemState):
        brand_id (UUID):
        listing_id (None | UUID):
        instructions (SeoChecklistItemInstructions):
        verify_detail (str):
        done_at (datetime.datetime | None):
        verified_at (datetime.datetime | None):
        created_at (datetime.datetime):
    """

    id: UUID
    kind: SeoChecklistItemKind
    state: SeoChecklistItemState
    brand_id: UUID
    listing_id: None | UUID
    instructions: SeoChecklistItemInstructions
    verify_detail: str
    done_at: datetime.datetime | None
    verified_at: datetime.datetime | None
    created_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        brand_id = str(self.brand_id)

        listing_id: None | str
        if isinstance(self.listing_id, UUID):
            listing_id = str(self.listing_id)
        else:
            listing_id = self.listing_id

        instructions = self.instructions.to_dict()

        verify_detail = self.verify_detail

        done_at: None | str
        if isinstance(self.done_at, datetime.datetime):
            done_at = self.done_at.isoformat()
        else:
            done_at = self.done_at

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
                "brand_id": brand_id,
                "listing_id": listing_id,
                "instructions": instructions,
                "verify_detail": verify_detail,
                "done_at": done_at,
                "verified_at": verified_at,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_checklist_item_instructions import SeoChecklistItemInstructions  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SeoChecklistItemKind(d.pop("kind"))

        state = SeoChecklistItemState(d.pop("state"))

        brand_id = UUID(d.pop("brand_id"))

        def _parse_listing_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                listing_id_type_0 = UUID(data)

                return listing_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        listing_id = _parse_listing_id(d.pop("listing_id"))

        instructions = SeoChecklistItemInstructions.from_dict(d.pop("instructions"))

        verify_detail = d.pop("verify_detail")

        def _parse_done_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                done_at_type_0 = datetime.datetime.fromisoformat(data)

                return done_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        done_at = _parse_done_at(d.pop("done_at"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        seo_checklist_item = cls(
            id=id,
            kind=kind,
            state=state,
            brand_id=brand_id,
            listing_id=listing_id,
            instructions=instructions,
            verify_detail=verify_detail,
            done_at=done_at,
            verified_at=verified_at,
            created_at=created_at,
        )

        seo_checklist_item.additional_properties = d
        return seo_checklist_item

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
