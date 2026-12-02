from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_panel_card_audience import AdminPanelCardAudience
from ..models.admin_panel_card_placement import AdminPanelCardPlacement

T = TypeVar("T", bound="AdminPanelCard")


@_attrs_define
class AdminPanelCard:
    """One card, as staff edit it.

    Attributes:
        id (UUID):
        slug (str): Stable identifier. ⛔ Immutable after creation — it is the key this card's translations in 57
            languages hang off.
        placement (AdminPanelCardPlacement): Where it appears. ⭐ The plugin **drops a placement it does not recognise**,
            so an estate on an older version degrades by showing fewer cards rather than breaking.
        title (str):
        body (str):
        cta_label (str):
        cta_url (str):
        audience (AdminPanelCardAudience): Who sees it. ⛔ `all` is the default and reaches **every hosted site**, which
            is the direction that needs stating: a promotion written for one product line otherwise reaches customers on
            every other one.
        product_line (str): Which line, when `audience` is `product_line`. ⛔ Blank with that audience matches
            **nothing** rather than everything, and the API refuses that combination.
        position (int): Lower sorts first.
        is_active (bool): ⛔ A disabled card is KEPT, translations and all. Retiring a seasonal promotion and destroying
            its 57 translations are different acts.
        reason (str): Why this card exists
        updated_by (str):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    slug: str
    placement: AdminPanelCardPlacement
    title: str
    body: str
    cta_label: str
    cta_url: str
    audience: AdminPanelCardAudience
    product_line: str
    position: int
    is_active: bool
    reason: str
    updated_by: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        placement = self.placement.value

        title = self.title

        body = self.body

        cta_label = self.cta_label

        cta_url = self.cta_url

        audience = self.audience.value

        product_line = self.product_line

        position = self.position

        is_active = self.is_active

        reason = self.reason

        updated_by = self.updated_by

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "placement": placement,
                "title": title,
                "body": body,
                "cta_label": cta_label,
                "cta_url": cta_url,
                "audience": audience,
                "product_line": product_line,
                "position": position,
                "is_active": is_active,
                "reason": reason,
                "updated_by": updated_by,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        placement = AdminPanelCardPlacement(d.pop("placement"))

        title = d.pop("title")

        body = d.pop("body")

        cta_label = d.pop("cta_label")

        cta_url = d.pop("cta_url")

        audience = AdminPanelCardAudience(d.pop("audience"))

        product_line = d.pop("product_line")

        position = d.pop("position")

        is_active = d.pop("is_active")

        reason = d.pop("reason")

        updated_by = d.pop("updated_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        admin_panel_card = cls(
            id=id,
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
            updated_by=updated_by,
            created_at=created_at,
            updated_at=updated_at,
        )

        return admin_panel_card
