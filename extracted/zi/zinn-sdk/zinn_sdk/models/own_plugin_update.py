from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.own_plugin_update_mode import OwnPluginUpdateMode
from ..models.own_plugin_update_ring import OwnPluginUpdateRing
from ..models.own_plugin_update_state import OwnPluginUpdateState

if TYPE_CHECKING:
    from ..models.own_plugin_update_finding import OwnPluginUpdateFinding
    from ..models.own_plugin_update_plugin import OwnPluginUpdatePlugin


T = TypeVar("T", bound="OwnPluginUpdate")


@_attrs_define
class OwnPluginUpdate:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str):
        ring (OwnPluginUpdateRing):
        mode (OwnPluginUpdateMode): `full` = the browser before/after check (staff canaries and the stratified sample);
            `quick` = the browser-less health check (home page 200 without a fatal, no new PHP error, the updated plugin's
            assets still load).
        state (OwnPluginUpdateState):
        plugins (list[OwnPluginUpdatePlugin]):
        batch_id (None | UUID): The batch this single-plugin retry belongs to, if any.
        findings (list[OwnPluginUpdateFinding]):
        error (str):
        notified_at (datetime.datetime | None):
        started_at (datetime.datetime):
        finished_at (datetime.datetime | None):
    """

    id: UUID
    site_id: UUID
    fqdn: str
    ring: OwnPluginUpdateRing
    mode: OwnPluginUpdateMode
    state: OwnPluginUpdateState
    plugins: list[OwnPluginUpdatePlugin]
    batch_id: None | UUID
    findings: list[OwnPluginUpdateFinding]
    error: str
    notified_at: datetime.datetime | None
    started_at: datetime.datetime
    finished_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        fqdn = self.fqdn

        ring = self.ring.value

        mode = self.mode.value

        state = self.state.value

        plugins = []
        for plugins_item_data in self.plugins:
            plugins_item = plugins_item_data.to_dict()
            plugins.append(plugins_item)

        batch_id: None | str
        if isinstance(self.batch_id, UUID):
            batch_id = str(self.batch_id)
        else:
            batch_id = self.batch_id

        findings = []
        for findings_item_data in self.findings:
            findings_item = findings_item_data.to_dict()
            findings.append(findings_item)

        error = self.error

        notified_at: None | str
        if isinstance(self.notified_at, datetime.datetime):
            notified_at = self.notified_at.isoformat()
        else:
            notified_at = self.notified_at

        started_at = self.started_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "fqdn": fqdn,
                "ring": ring,
                "mode": mode,
                "state": state,
                "plugins": plugins,
                "batch_id": batch_id,
                "findings": findings,
                "error": error,
                "notified_at": notified_at,
                "started_at": started_at,
                "finished_at": finished_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.own_plugin_update_finding import OwnPluginUpdateFinding  # noqa: PLC0415
        from ..models.own_plugin_update_plugin import OwnPluginUpdatePlugin  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        fqdn = d.pop("fqdn")

        ring = OwnPluginUpdateRing(d.pop("ring"))

        mode = OwnPluginUpdateMode(d.pop("mode"))

        state = OwnPluginUpdateState(d.pop("state"))

        plugins = []
        _plugins = d.pop("plugins")
        for plugins_item_data in _plugins:
            plugins_item = OwnPluginUpdatePlugin.from_dict(plugins_item_data)

            plugins.append(plugins_item)

        def _parse_batch_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                batch_id_type_0 = UUID(data)

                return batch_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        batch_id = _parse_batch_id(d.pop("batch_id"))

        findings = []
        _findings = d.pop("findings")
        for findings_item_data in _findings:
            findings_item = OwnPluginUpdateFinding.from_dict(findings_item_data)

            findings.append(findings_item)

        error = d.pop("error")

        def _parse_notified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                notified_at_type_0 = datetime.datetime.fromisoformat(data)

                return notified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        notified_at = _parse_notified_at(d.pop("notified_at"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        own_plugin_update = cls(
            id=id,
            site_id=site_id,
            fqdn=fqdn,
            ring=ring,
            mode=mode,
            state=state,
            plugins=plugins,
            batch_id=batch_id,
            findings=findings,
            error=error,
            notified_at=notified_at,
            started_at=started_at,
            finished_at=finished_at,
        )

        own_plugin_update.additional_properties = d
        return own_plugin_update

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
