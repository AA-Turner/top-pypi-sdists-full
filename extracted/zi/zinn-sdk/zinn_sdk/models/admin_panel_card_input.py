from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.admin_panel_card_input_audience import AdminPanelCardInputAudience
from ..models.admin_panel_card_input_placement import AdminPanelCardInputPlacement
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPanelCardInput")


@_attrs_define
class AdminPanelCardInput:
    """Fields to create or update a card. Everything is optional on a `PATCH`; `slug` is accepted only on create.

    Attributes:
        slug (str | Unset):
        placement (AdminPanelCardInputPlacement | Unset):
        title (str | Unset):
        body (str | Unset):
        cta_label (str | Unset):
        cta_url (str | Unset):
        audience (AdminPanelCardInputAudience | Unset):
        product_line (str | Unset):
        position (int | Unset):
        is_active (bool | Unset):
        reason (str | Unset):
    """

    slug: str | Unset = UNSET
    placement: AdminPanelCardInputPlacement | Unset = UNSET
    title: str | Unset = UNSET
    body: str | Unset = UNSET
    cta_label: str | Unset = UNSET
    cta_url: str | Unset = UNSET
    audience: AdminPanelCardInputAudience | Unset = UNSET
    product_line: str | Unset = UNSET
    position: int | Unset = UNSET
    is_active: bool | Unset = UNSET
    reason: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        placement: str | Unset = UNSET
        if not isinstance(self.placement, Unset):
            placement = self.placement.value

        title = self.title

        body = self.body

        cta_label = self.cta_label

        cta_url = self.cta_url

        audience: str | Unset = UNSET
        if not isinstance(self.audience, Unset):
            audience = self.audience.value

        product_line = self.product_line

        position = self.position

        is_active = self.is_active

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if slug is not UNSET:
            field_dict["slug"] = slug
        if placement is not UNSET:
            field_dict["placement"] = placement
        if title is not UNSET:
            field_dict["title"] = title
        if body is not UNSET:
            field_dict["body"] = body
        if cta_label is not UNSET:
            field_dict["cta_label"] = cta_label
        if cta_url is not UNSET:
            field_dict["cta_url"] = cta_url
        if audience is not UNSET:
            field_dict["audience"] = audience
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if position is not UNSET:
            field_dict["position"] = position
        if is_active is not UNSET:
            field_dict["is_active"] = is_active
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug", UNSET)

        _placement = d.pop("placement", UNSET)
        placement: AdminPanelCardInputPlacement | Unset
        if isinstance(_placement, Unset):
            placement = UNSET
        else:
            placement = AdminPanelCardInputPlacement(_placement)

        title = d.pop("title", UNSET)

        body = d.pop("body", UNSET)

        cta_label = d.pop("cta_label", UNSET)

        cta_url = d.pop("cta_url", UNSET)

        _audience = d.pop("audience", UNSET)
        audience: AdminPanelCardInputAudience | Unset
        if isinstance(_audience, Unset):
            audience = UNSET
        else:
            audience = AdminPanelCardInputAudience(_audience)

        product_line = d.pop("product_line", UNSET)

        position = d.pop("position", UNSET)

        is_active = d.pop("is_active", UNSET)

        reason = d.pop("reason", UNSET)

        admin_panel_card_input = cls(
            slug=slug,
            placement=placement,
            title=title,
            body=body,
            cta_label=cta_label,
            cta_url=cta_url,
            audience=audience,
            product_line=product_line,
            position=position,
            is_active=is_active,
            reason=reason,
        )

        return admin_panel_card_input
