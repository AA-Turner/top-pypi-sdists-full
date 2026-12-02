from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_notice_state import AdminNoticeState
from ..models.notice_audience_kind import NoticeAudienceKind
from ..models.notice_source import NoticeSource
from ..models.notice_surface import NoticeSurface
from ..models.notice_tone import NoticeTone
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_notice_body_params import AdminNoticeBodyParams


T = TypeVar("T", bound="AdminNotice")


@_attrs_define
class AdminNotice:
    """One notice as staff see it — the authored English, plus the audience.

    Attributes:
        id (UUID):
        key (str):
        tone (NoticeTone): What kind of thing a notice is. ⛔ A tone, never a colour: the operator says what this **is**
            and the design system decides how it looks in light and in dark, which is the only way the contrast can be
            guaranteed in both. An operator-chosen colour would be picked against whichever theme they were using and be
            unreadable in the other, with no gate able to tell.
        source (NoticeSource): `operator` — typed in the admin console, body authored as HTML and translated through the
            content pipeline. `system` — raised by platform code, body carried as a message key the SPA renders from its own
            catalogue.
        title (str):
        body_html (str): The sanitised English source.
        body_i18n_key (str):
        body_params (AdminNoticeBodyParams):
        route (str):
        audience_kind (NoticeAudienceKind): `orgs` — exactly the organizations named in the notice's audience; an empty
            audience means **nobody**. `everyone` — every organization, and a value an operator has to choose deliberately.
            There is no "everyone unless targeted" state.
        org_ids (list[UUID]): The targeted organizations. Empty when `audience_kind` is `everyone`.
        dismissible (bool):
        is_active (bool):
        state (AdminNoticeState): Whether a customer can see this notice RIGHT NOW. `is_active` is only the withdrawn
            flag — a notice that has not started yet, and one whose end date has passed, are both active and neither is on
            anyone's dashboard. Computed server-side beside the visibility query so the two cannot disagree.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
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
            only. A notice that is nowhere is not a quieter notice, it is a deleted one.
        starts_at (datetime.datetime | None | Unset):
        expires_at (datetime.datetime | None | Unset):
        updated_by (str | Unset):
    """

    id: UUID
    key: str
    tone: NoticeTone
    source: NoticeSource
    title: str
    body_html: str
    body_i18n_key: str
    body_params: AdminNoticeBodyParams
    route: str
    audience_kind: NoticeAudienceKind
    org_ids: list[UUID]
    dismissible: bool
    is_active: bool
    state: AdminNoticeState
    created_at: datetime.datetime
    updated_at: datetime.datetime
    surface: NoticeSurface | Unset = UNSET
    starts_at: datetime.datetime | None | Unset = UNSET
    expires_at: datetime.datetime | None | Unset = UNSET
    updated_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        tone = self.tone.value

        source = self.source.value

        title = self.title

        body_html = self.body_html

        body_i18n_key = self.body_i18n_key

        body_params = self.body_params.to_dict()

        route = self.route

        audience_kind = self.audience_kind.value

        org_ids = []
        for org_ids_item_data in self.org_ids:
            org_ids_item = str(org_ids_item_data)
            org_ids.append(org_ids_item)

        dismissible = self.dismissible

        is_active = self.is_active

        state = self.state.value

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        surface: str | Unset = UNSET
        if not isinstance(self.surface, Unset):
            surface = self.surface.value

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

        updated_by = self.updated_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "tone": tone,
                "source": source,
                "title": title,
                "body_html": body_html,
                "body_i18n_key": body_i18n_key,
                "body_params": body_params,
                "route": route,
                "audience_kind": audience_kind,
                "org_ids": org_ids,
                "dismissible": dismissible,
                "is_active": is_active,
                "state": state,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if surface is not UNSET:
            field_dict["surface"] = surface
        if starts_at is not UNSET:
            field_dict["starts_at"] = starts_at
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if updated_by is not UNSET:
            field_dict["updated_by"] = updated_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_notice_body_params import AdminNoticeBodyParams  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        tone = NoticeTone(d.pop("tone"))

        source = NoticeSource(d.pop("source"))

        title = d.pop("title")

        body_html = d.pop("body_html")

        body_i18n_key = d.pop("body_i18n_key")

        body_params = AdminNoticeBodyParams.from_dict(d.pop("body_params"))

        route = d.pop("route")

        audience_kind = NoticeAudienceKind(d.pop("audience_kind"))

        org_ids = []
        _org_ids = d.pop("org_ids")
        for org_ids_item_data in _org_ids:
            org_ids_item = UUID(org_ids_item_data)

            org_ids.append(org_ids_item)

        dismissible = d.pop("dismissible")

        is_active = d.pop("is_active")

        state = AdminNoticeState(d.pop("state"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        _surface = d.pop("surface", UNSET)
        surface: NoticeSurface | Unset
        if isinstance(_surface, Unset):
            surface = UNSET
        else:
            surface = NoticeSurface(_surface)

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

        updated_by = d.pop("updated_by", UNSET)

        admin_notice = cls(
            id=id,
            key=key,
            tone=tone,
            source=source,
            title=title,
            body_html=body_html,
            body_i18n_key=body_i18n_key,
            body_params=body_params,
            route=route,
            audience_kind=audience_kind,
            org_ids=org_ids,
            dismissible=dismissible,
            is_active=is_active,
            state=state,
            created_at=created_at,
            updated_at=updated_at,
            surface=surface,
            starts_at=starts_at,
            expires_at=expires_at,
            updated_by=updated_by,
        )

        admin_notice.additional_properties = d
        return admin_notice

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
