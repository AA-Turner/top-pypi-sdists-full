from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.alert_severity import AlertSeverity

if TYPE_CHECKING:
    from ..models.alert_params import AlertParams


T = TypeVar("T", bound="Alert")


@_attrs_define
class Alert:
    """One open thing this customer should know about. ⛔ Carries a message **key** and parameters, never a rendered
    sentence — the dashboard catalogue owns the copy in 58 languages (§2.19). Six of the seven sources are DERIVED and
    have no row of their own, which is why `key` (not an id) is what read state is recorded against.

        Attributes:
            key (str): Stable across requests for the same open condition. ⛔ Contains no timestamp and no count — one that
                did would silently un-read itself, and the customer would meet the same alert every day.
            severity (AlertSeverity): How urgent an alert is, and what the bell's badge counts. ⚖️ Owner ruling 2026-08-26:
                the badge counts `critical` + `action` only, so a PHP-version announcement can never make the bell look as
                urgent as a failed payment. `info` items are in the list, below a divider, and are not counted.
            i18n_key (str): The **whole** catalogue key — `alerts.item.domainExpiring` for a derived alert,
                `notice.body.upstream_maintenance` for a system notice. ⛔ Whole, not a stem: an earlier version sent the
                notice's bare key and the bell rendered `upstream_maintenance` at the customer, because the dashboard stores
                that copy under the `notice.body.` prefix the banner path adds. Empty for an operator-authored notice, which has
                no key — see `title`/`body_html`.
            params (AlertParams): Interpolation values. A `__list`/`__utc` suffix means the client must format the value for
                the reader's locale (D13240 — an English date welded into a translated sentence was live on every dashboard).
            href (str): In-app path to deep-link to, or empty for an alert with nowhere to go.
            at (datetime.datetime | None):
            notice_id (str): Set only for a notice-backed alert — what `POST /v1/notices/{id}/dismiss` needs. Empty for a
                derived one, which has nothing to dismiss.
            dismissed (bool): The customer closed this notice's banner. ⛔ Reported, never applied: dismissing a banner says
                *stop interrupting me*, not *delete the record*, so the row stays in the panel.
            read (bool): The customer has seen this alert. Clears the badge; changes nothing else.
            title (str): An operator-authored notice's heading, already localised server-side. Empty for a derived alert and
                for a system notice, which carry `i18n_key` instead.
            body_html (str): An operator-authored notice's body — sanitised at WRITE time (`engine/notices/sanitiser.py`),
                so what arrives is already safe to render, the same contract the notice banner uses. Empty for everything else.
    """

    key: str
    severity: AlertSeverity
    i18n_key: str
    params: AlertParams
    href: str
    at: datetime.datetime | None
    notice_id: str
    dismissed: bool
    read: bool
    title: str
    body_html: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        severity = self.severity.value

        i18n_key = self.i18n_key

        params = self.params.to_dict()

        href = self.href

        at: None | str
        if isinstance(self.at, datetime.datetime):
            at = self.at.isoformat()
        else:
            at = self.at

        notice_id = self.notice_id

        dismissed = self.dismissed

        read = self.read

        title = self.title

        body_html = self.body_html

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "severity": severity,
                "i18n_key": i18n_key,
                "params": params,
                "href": href,
                "at": at,
                "notice_id": notice_id,
                "dismissed": dismissed,
                "read": read,
                "title": title,
                "body_html": body_html,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.alert_params import AlertParams  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        severity = AlertSeverity(d.pop("severity"))

        i18n_key = d.pop("i18n_key")

        params = AlertParams.from_dict(d.pop("params"))

        href = d.pop("href")

        def _parse_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                at_type_0 = datetime.datetime.fromisoformat(data)

                return at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        at = _parse_at(d.pop("at"))

        notice_id = d.pop("notice_id")

        dismissed = d.pop("dismissed")

        read = d.pop("read")

        title = d.pop("title")

        body_html = d.pop("body_html")

        alert = cls(
            key=key,
            severity=severity,
            i18n_key=i18n_key,
            params=params,
            href=href,
            at=at,
            notice_id=notice_id,
            dismissed=dismissed,
            read=read,
            title=title,
            body_html=body_html,
        )

        alert.additional_properties = d
        return alert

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
