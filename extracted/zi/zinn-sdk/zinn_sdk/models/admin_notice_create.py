from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notice_audience_kind import NoticeAudienceKind
from ..models.notice_surface import NoticeSurface
from ..models.notice_tone import NoticeTone
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminNoticeCreate")


@_attrs_define
class AdminNoticeCreate:
    """
    Attributes:
        key (str): Stable slug. Re-posting the same key updates the notice and replaces its audience rather than
            creating a second one.
        tone (NoticeTone): What kind of thing a notice is. ⛔ A tone, never a colour: the operator says what this **is**
            and the design system decides how it looks in light and in dark, which is the only way the contrast can be
            guaranteed in both. An operator-chosen colour would be picked against whichever theme they were using and be
            unreadable in the other, with no gate able to tell.
        body_html (str): HTML, sanitised on the way in. Must still have content once scripts, styles, event handlers and
            non-`https`/`mailto` links are removed.
        audience_kind (NoticeAudienceKind): `orgs` — exactly the organizations named in the notice's audience; an empty
            audience means **nobody**. `everyone` — every organization, and a value an operator has to choose deliberately.
            There is no "everyone unless targeted" state.
        title (str | Unset):  Default: ''.
        route (str | Unset): `*` everywhere · `/billing` that route exactly · `/billing/*` that route and everything
            beneath it. ⛔ Not a glob: `*` never matches a `/`, so `/billing` cannot silently catch `/billing-history`.
            Default: '*'.
        surface (NoticeSurface | Unset): **Where a notice may put a banner** — a different question from `route`, and
            separating the two is the whole of the owner's ask of 2026-08-26: *"in the app the notifications show on every
            page like the maintenance ones, can we just show them on the overview main page and not on every page in the app
            please."*

            `route` says which screen a notice is **about**; this says how loudly it may interrupt. They were one field
            until 2026-08-26, so a maintenance window — which genuinely IS about every screen — could only be written
            `route: "*"`, and that also meant *put a banner on all of them*. Measured live on `/domains` that morning: three
            maintenance banners and a DNS-drift banner, on a page about none of them.

            · `overview` — banner on the dashboard overview only. The default.
            · `contextual` — banner on the notice's own `route`.
            · `blocking` — banner on every screen. Reserved for the un-missable.

            ⛔ **Every value is listed in the alerts bell (`GET /v1/alerts`) from every screen.** This governs the banner
            only. A notice that is nowhere is not a quieter notice, it is a deleted one. Default: NoticeSurface.OVERVIEW.
        org_ids (list[UUID] | Unset): Required and non-empty when `audience_kind` is `orgs`. From the console an empty
            targeted audience is refused rather than saved as a notice nobody will ever see.
        starts_at (datetime.datetime | None | Unset):
        expires_at (datetime.datetime | None | Unset):
        dismissible (bool | Unset):  Default: True.
        is_active (bool | Unset):  Default: True.
    """

    key: str
    tone: NoticeTone
    body_html: str
    audience_kind: NoticeAudienceKind
    title: str | Unset = ""
    route: str | Unset = "*"
    surface: NoticeSurface | Unset = NoticeSurface.OVERVIEW
    org_ids: list[UUID] | Unset = UNSET
    starts_at: datetime.datetime | None | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    dismissible: bool | Unset = True
    is_active: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        tone = self.tone.value

        body_html = self.body_html

        audience_kind = self.audience_kind.value

        title = self.title

        route = self.route

        surface: str | Unset = UNSET
        if not isinstance(self.surface, Unset):
            surface = self.surface.value

        org_ids: list[str] | Unset = UNSET
        if not isinstance(self.org_ids, Unset):
            org_ids = []
            for org_ids_item_data in self.org_ids:
                org_ids_item = str(org_ids_item_data)
                org_ids.append(org_ids_item)

        starts_at: None | str | Unset
        if isinstance(self.starts_at, Unset):
            starts_at = UNSET
        elif isinstance(self.starts_at, datetime.datetime):
            starts_at = self.starts_at.isoformat()
        else:
            starts_at = self.starts_at

        expires_at: None | str | Unset
        if isinstance(self.expires_at, Unset):
            expires_at = UNSET
        elif isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        dismissible = self.dismissible

        is_active = self.is_active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "tone": tone,
                "body_html": body_html,
                "audience_kind": audience_kind,
            }
        )
        if title is not UNSET:
            field_dict["title"] = title
        if route is not UNSET:
            field_dict["route"] = route
        if surface is not UNSET:
            field_dict["surface"] = surface
        if org_ids is not UNSET:
            field_dict["org_ids"] = org_ids
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if dismissible is not UNSET:
            field_dict["dismissible"] = dismissible
        if is_active is not UNSET:
            field_dict["is_active"] = is_active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        tone = NoticeTone(d.pop("tone"))

        body_html = d.pop("body_html")

        audience_kind = NoticeAudienceKind(d.pop("audience_kind"))

        title = d.pop("title", UNSET)

        route = d.pop("route", UNSET)

        _surface = d.pop("surface", UNSET)
        surface: NoticeSurface | Unset
        if isinstance(_surface, Unset):
            surface = UNSET
        else:
            surface = NoticeSurface(_surface)

        _org_ids = d.pop("org_ids", UNSET)
        org_ids: list[UUID] | Unset = UNSET
        if _org_ids is not UNSET:
            org_ids = []
            for org_ids_item_data in _org_ids:
                org_ids_item = UUID(org_ids_item_data)

                org_ids.append(org_ids_item)

        def _parse_starts_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                starts_at_type_0 = datetime.datetime.fromisoformat(data)

                return starts_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        starts_at = _parse_starts_at(d.pop("starts_at", UNSET))

        def _parse_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        expires_at = _parse_expires_at(d.pop("expires_at", UNSET))

        dismissible = d.pop("dismissible", UNSET)

        is_active = d.pop("is_active", UNSET)

        admin_notice_create = cls(
            key=key,
            tone=tone,
            body_html=body_html,
            audience_kind=audience_kind,
            title=title,
            route=route,
            surface=surface,
            org_ids=org_ids,
            starts_at=starts_at,
            expires_at=expires_at,
            dismissible=dismissible,
            is_active=is_active,
        )

        admin_notice_create.additional_properties = d
        return admin_notice_create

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
