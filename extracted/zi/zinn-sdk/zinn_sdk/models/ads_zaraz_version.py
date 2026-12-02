from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_zaraz_version_source import AdsZarazVersionSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_zaraz_drift_item import AdsZarazDriftItem


T = TypeVar("T", bound="AdsZarazVersion")


@_attrs_define
class AdsZarazVersion:
    """
    Attributes:
        id (UUID):
        source (AdsZarazVersionSource):
        created_at (datetime.datetime):
        undoable (bool): Inside the 30-day undo window.
        before_install (bool | Unset): The zone as it stood before the first install: a version read from Cloudflare
            that is older than the oldest install version still held (none once every install was pruned). Shown as Before
            install, never as a Cloudflare edit.
        actor (str | Unset):
        hub_version (int | Unset):
        tools (list[str] | Unset):
        summary (list[AdsZarazDriftItem] | Unset):
    """

    id: UUID
    source: AdsZarazVersionSource
    created_at: datetime.datetime
    undoable: bool
    before_install: bool | Unset = UNSET
    actor: str | Unset = UNSET
    hub_version: int | Unset = UNSET
    tools: list[str] | Unset = UNSET
    summary: list[AdsZarazDriftItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        source = self.source.value

        created_at = self.created_at.isoformat()

        undoable = self.undoable

        before_install = self.before_install

        actor = self.actor

        hub_version = self.hub_version

        tools: list[str] | Unset = UNSET
        if not isinstance(self.tools, Unset):
            tools = self.tools

        summary: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.summary, Unset):
            summary = []
            for summary_item_data in self.summary:
                summary_item = summary_item_data.to_dict()
                summary.append(summary_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "source": source,
                "created_at": created_at,
                "undoable": undoable,
            }
        )
        if before_install is not UNSET:
            field_dict["before_install"] = before_install
        if actor is not UNSET:
            field_dict["actor"] = actor
        if hub_version is not UNSET:
            field_dict["hub_version"] = hub_version
        if tools is not UNSET:
            field_dict["tools"] = tools
        if summary is not UNSET:
            field_dict["summary"] = summary

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_zaraz_drift_item import AdsZarazDriftItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        source = AdsZarazVersionSource(d.pop("source"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        undoable = d.pop("undoable")

        before_install = d.pop("before_install", UNSET)

        actor = d.pop("actor", UNSET)

        hub_version = d.pop("hub_version", UNSET)

        tools = cast(list[str], d.pop("tools", UNSET))

        _summary = d.pop("summary", UNSET)
        summary: list[AdsZarazDriftItem] | Unset = UNSET
        if _summary is not UNSET:
            summary = []
            for summary_item_data in _summary:
                summary_item = AdsZarazDriftItem.from_dict(summary_item_data)

                summary.append(summary_item)

        ads_zaraz_version = cls(
            id=id,
            source=source,
            created_at=created_at,
            undoable=undoable,
            before_install=before_install,
            actor=actor,
            hub_version=hub_version,
            tools=tools,
            summary=summary,
        )

        ads_zaraz_version.additional_properties = d
        return ads_zaraz_version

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
