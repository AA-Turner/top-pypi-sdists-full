from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.link_edit_request_action import LinkEditRequestAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="LinkEditRequest")


@_attrs_define
class LinkEditRequest:
    """
    Attributes:
        target_id (UUID):
        action (LinkEditRequestAction):
        href (str | Unset): Where the links should point, for a `rewrite`. **`http`/`https` or a site-relative path
            only** — a scheme-relative `//host` form is refused with a message telling the operator to type `https://`,
            because the check that tells that apart from a path is the same check that gets a `javascript:` variant wrong,
            and we are writing this into a customer's published pages.
        anchor_text (str | Unset): New visible text. Omit to keep whatever each link already says.
        site_ids (list[UUID] | Unset): Narrow the edit to these sites. **Omit the field entirely to change every site**;
            an empty array is refused, because it is a UI that failed to send a selection rather than a request to edit the
            whole network.
    """

    target_id: UUID
    action: LinkEditRequestAction
    href: str | Unset = UNSET
    anchor_text: str | Unset = UNSET
    site_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        target_id = str(self.target_id)

        action = self.action.value

        href = self.href

        anchor_text = self.anchor_text

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "target_id": target_id,
                "action": action,
            }
        )
        if href is not UNSET:
            field_dict["href"] = href
        if anchor_text is not UNSET:
            field_dict["anchor_text"] = anchor_text
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        target_id = UUID(d.pop("target_id"))

        action = LinkEditRequestAction(d.pop("action"))

        href = d.pop("href", UNSET)

        anchor_text = d.pop("anchor_text", UNSET)

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        link_edit_request = cls(
            target_id=target_id,
            action=action,
            href=href,
            anchor_text=anchor_text,
            site_ids=site_ids,
        )

        link_edit_request.additional_properties = d
        return link_edit_request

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
