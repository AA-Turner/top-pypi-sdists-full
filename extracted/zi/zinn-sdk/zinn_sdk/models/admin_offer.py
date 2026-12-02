from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_offer_audience import AdminOfferAudience
from ..models.admin_offer_signal import AdminOfferSignal
from ..models.admin_offer_tone import AdminOfferTone

T = TypeVar("T", bound="AdminOffer")


@_attrs_define
class AdminOffer:
    """One offer as staff see it — every field, and the SOURCE copy.

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        key (str): Stable slug. Seeding upserts on it, so it is effectively immutable.
        is_active (bool): ⚖️ The owner's *"siple on off swithc"*. ⛔ Re-seeding the built-in offers deliberately does
            **not** overwrite this — a seed that reset it every deploy would silently switch an offer staff had turned off
            back on, which is the switch not working.
        rank (int): Lower sorts first. Decides which survive when more qualify than fit.
        tone (AdminOfferTone):
        icon (str):
        title (str):
        body (str):
        cta_label (str):
        cta_url (str):
        signal (AdminOfferSignal): Which computed rule earns this offer a slot. ⛔ A name from a fixed registry, never
            code — and an unknown name is treated as **not eligible** rather than always-eligible, so a typo hides an offer
            instead of advertising it to every customer on the estate. The write path refuses one anyway, because a silently
            invisible offer is a support ticket nobody can answer.
        audience (AdminOfferAudience): ⚖️ The owner's worked example, 2026-08-28: *"there is no point in promoting
            resller hosting to someone who is alrady a reseller"*. ⛔ `everyone` is a value an operator has to choose, not a
            default they get for free — a broadcasting default is how a targeting requirement gets violated by accident.
        product_line (str): Restrict to one product line. Empty means any.
        is_seeded (bool): Whether this row came from the built-in seed. Informational, and what lets the admin screen
            warn that the next seed run will overwrite an edit to its copy.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        updated_by (str):
    """

    id: UUID
    key: str
    is_active: bool
    rank: int
    tone: AdminOfferTone
    icon: str
    title: str
    body: str
    cta_label: str
    cta_url: str
    signal: AdminOfferSignal
    audience: AdminOfferAudience
    product_line: str
    is_seeded: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime
    updated_by: str

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        is_active = self.is_active

        rank = self.rank

        tone = self.tone.value

        icon = self.icon

        title = self.title

        body = self.body

        cta_label = self.cta_label

        cta_url = self.cta_url

        signal = self.signal.value

        audience = self.audience.value

        product_line = self.product_line

        is_seeded = self.is_seeded

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        updated_by = self.updated_by

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "key": key,
                "is_active": is_active,
                "rank": rank,
                "tone": tone,
                "icon": icon,
                "title": title,
                "body": body,
                "cta_label": cta_label,
                "cta_url": cta_url,
                "signal": signal,
                "audience": audience,
                "product_line": product_line,
                "is_seeded": is_seeded,
                "created_at": created_at,
                "updated_at": updated_at,
                "updated_by": updated_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        is_active = d.pop("is_active")

        rank = d.pop("rank")

        tone = AdminOfferTone(d.pop("tone"))

        icon = d.pop("icon")

        title = d.pop("title")

        body = d.pop("body")

        cta_label = d.pop("cta_label")

        cta_url = d.pop("cta_url")

        signal = AdminOfferSignal(d.pop("signal"))

        audience = AdminOfferAudience(d.pop("audience"))

        product_line = d.pop("product_line")

        is_seeded = d.pop("is_seeded")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        updated_by = d.pop("updated_by")

        admin_offer = cls(
            id=id,
            key=key,
            is_active=is_active,
            rank=rank,
            tone=tone,
            icon=icon,
            title=title,
            body=body,
            cta_label=cta_label,
            cta_url=cta_url,
            signal=signal,
            audience=audience,
            product_line=product_line,
            is_seeded=is_seeded,
            created_at=created_at,
            updated_at=updated_at,
            updated_by=updated_by,
        )

        return admin_offer
