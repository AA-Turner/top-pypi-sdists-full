from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.admin_offer_write_audience import AdminOfferWriteAudience
from ..models.admin_offer_write_tone import AdminOfferWriteTone
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminOfferWrite")


@_attrs_define
class AdminOfferWrite:
    """Authoring or editing an offer. Every field is optional on `PATCH`; `key`, `title`, `cta_label` and `cta_url` are
    required on `POST`.

        Attributes:
            key (str | Unset):
            is_active (bool | Unset):
            rank (int | Unset):
            tone (AdminOfferWriteTone | Unset):
            icon (str | Unset):
            title (str | Unset):
            body (str | Unset):
            cta_label (str | Unset):
            cta_url (str | Unset): An in-app path (`/billing`) or an absolute `https://` URL. May contain the token
                `{site_id}`, which is replaced at read time with one of the reader's own sites — an offer whose link needs a
                site the reader does not have is dropped rather than rendered with a broken destination.
            signal (str | Unset):
            audience (AdminOfferWriteAudience | Unset):
            product_line (str | Unset):
    """

    key: str | Unset = UNSET
    is_active: bool | Unset = UNSET
    rank: int | Unset = UNSET
    tone: AdminOfferWriteTone | Unset = UNSET
    icon: str | Unset = UNSET
    title: str | Unset = UNSET
    body: str | Unset = UNSET
    cta_label: str | Unset = UNSET
    cta_url: str | Unset = UNSET
    signal: str | Unset = UNSET
    audience: AdminOfferWriteAudience | Unset = UNSET
    product_line: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        is_active = self.is_active

        rank = self.rank

        tone: str | Unset = UNSET
        if not isinstance(self.tone, Unset):
            tone = self.tone.value

        icon = self.icon

        title = self.title

        body = self.body

        cta_label = self.cta_label

        cta_url = self.cta_url

        signal = self.signal

        audience: str | Unset = UNSET
        if not isinstance(self.audience, Unset):
            audience = self.audience.value

        product_line = self.product_line

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if key is not UNSET:
            field_dict["key"] = key
        if is_active is not UNSET:
            field_dict["is_active"] = is_active
        if rank is not UNSET:
            field_dict["rank"] = rank
        if tone is not UNSET:
            field_dict["tone"] = tone
        if icon is not UNSET:
            field_dict["icon"] = icon
        if title is not UNSET:
            field_dict["title"] = title
        if body is not UNSET:
            field_dict["body"] = body
        if cta_label is not UNSET:
            field_dict["cta_label"] = cta_label
        if cta_url is not UNSET:
            field_dict["cta_url"] = cta_url
        if signal is not UNSET:
            field_dict["signal"] = signal
        if audience is not UNSET:
            field_dict["audience"] = audience
        if product_line is not UNSET:
            field_dict["product_line"] = product_line

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key", UNSET)

        is_active = d.pop("is_active", UNSET)

        rank = d.pop("rank", UNSET)

        _tone = d.pop("tone", UNSET)
        tone: AdminOfferWriteTone | Unset
        if isinstance(_tone, Unset):
            tone = UNSET
        else:
            tone = AdminOfferWriteTone(_tone)

        icon = d.pop("icon", UNSET)

        title = d.pop("title", UNSET)

        body = d.pop("body", UNSET)

        cta_label = d.pop("cta_label", UNSET)

        cta_url = d.pop("cta_url", UNSET)

        signal = d.pop("signal", UNSET)

        _audience = d.pop("audience", UNSET)
        audience: AdminOfferWriteAudience | Unset
        if isinstance(_audience, Unset):
            audience = UNSET
        else:
            audience = AdminOfferWriteAudience(_audience)

        product_line = d.pop("product_line", UNSET)

        admin_offer_write = cls(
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
        )

        return admin_offer_write
