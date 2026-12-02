from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_event_kind import SiteEventKind
from ..models.site_event_source import SiteEventSource

T = TypeVar("T", bound="SiteEvent")


@_attrs_define
class SiteEvent:
    """One change to a site, plotted on the same time axis as its speed history (docs/85 §6) — so that "plugin X activated
    → LCP +0.4 s" is something you can see rather than something a customer has to remember.

        Attributes:
            id (UUID):
            kind (SiteEventKind): New members are **additive**: a client that meets an unknown kind must render a generic
                marker rather than break the chart.

                `deploy` entries are merged from the deployment history rather than stored as events — one table owns a deploy,
                and a second copy of it would disagree within a month.
            source (SiteEventSource): Who asserted this. `wp_plugin` is the site telling us about itself over a signed
                webhook — a strong claim about that site and about nothing else. `engine` is something we derived, such as a PHP
                version differing from the last one reported.
            occurred_at (datetime.datetime): When it happened **on the site**, not when we received it. The plugin's webhook
                is deliberately non-blocking with a short timeout and no delivery guarantee, so a delivery can be late or
                retried — and an event drawn at receipt time would sit beside the wrong measurement, which is the one job this
                timeline has.
            object_name (str): What changed, as a person recognises it — `Contact Form 7`. Example: Contact Form 7.
            object_slug (str): The machine identity — `contact-form-7`. Both are stored: the slug is stable across renames,
                the name is the one a human can act on.
            from_version (str): Blank where meaningless — an activation has no version change.
            to_version (str):
    """

    id: UUID
    kind: SiteEventKind
    source: SiteEventSource
    occurred_at: datetime.datetime
    object_name: str
    object_slug: str
    from_version: str
    to_version: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        source = self.source.value

        occurred_at = self.occurred_at.isoformat()

        object_name = self.object_name

        object_slug = self.object_slug

        from_version = self.from_version

        to_version = self.to_version

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "source": source,
                "occurred_at": occurred_at,
                "object_name": object_name,
                "object_slug": object_slug,
                "from_version": from_version,
                "to_version": to_version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SiteEventKind(d.pop("kind"))

        source = SiteEventSource(d.pop("source"))

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        object_name = d.pop("object_name")

        object_slug = d.pop("object_slug")

        from_version = d.pop("from_version")

        to_version = d.pop("to_version")

        site_event = cls(
            id=id,
            kind=kind,
            source=source,
            occurred_at=occurred_at,
            object_name=object_name,
            object_slug=object_slug,
            from_version=from_version,
            to_version=to_version,
        )

        site_event.additional_properties = d
        return site_event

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
