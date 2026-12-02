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
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.own_plugin_update_detail_evidence_item import OwnPluginUpdateDetailEvidenceItem
    from ..models.own_plugin_update_detail_noise import OwnPluginUpdateDetailNoise
    from ..models.own_plugin_update_detail_pages_item import OwnPluginUpdateDetailPagesItem
    from ..models.own_plugin_update_detail_rollback import OwnPluginUpdateDetailRollback
    from ..models.own_plugin_update_detail_strata import OwnPluginUpdateDetailStrata
    from ..models.own_plugin_update_finding import OwnPluginUpdateFinding
    from ..models.own_plugin_update_plugin import OwnPluginUpdatePlugin


T = TypeVar("T", bound="OwnPluginUpdateDetail")


@_attrs_define
class OwnPluginUpdateDetail:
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
        pages (list[OwnPluginUpdateDetailPagesItem]): Each page compared, before and after.
        noise (OwnPluginUpdateDetailNoise): Per page, what already differed between two renders BEFORE the update.
        paths (list[str]):
        php_new (list[str]):
        php_baseline_count (int):
        rollback (OwnPluginUpdateDetailRollback): `restored` (version per plugin), `db_restored` (per plugin: whether
            its own options, tables and post meta were put back), `notes`, `home_status`.
        evidence (list[OwnPluginUpdateDetailEvidenceItem]): Before and after screenshots (JPEG data URLs) of the pages
            that differed.
        strata (OwnPluginUpdateDetailStrata | Unset): The site's type per release (`values`) and the sample slots it
            held (`reserved`).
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
    pages: list[OwnPluginUpdateDetailPagesItem]
    noise: OwnPluginUpdateDetailNoise
    paths: list[str]
    php_new: list[str]
    php_baseline_count: int
    rollback: OwnPluginUpdateDetailRollback
    evidence: list[OwnPluginUpdateDetailEvidenceItem]
    strata: OwnPluginUpdateDetailStrata | Unset = UNSET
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

        pages = []
        for pages_item_data in self.pages:
            pages_item = pages_item_data.to_dict()
            pages.append(pages_item)

        noise = self.noise.to_dict()

        paths = self.paths

        php_new = self.php_new

        php_baseline_count = self.php_baseline_count

        rollback = self.rollback.to_dict()

        evidence = []
        for evidence_item_data in self.evidence:
            evidence_item = evidence_item_data.to_dict()
            evidence.append(evidence_item)

        strata: dict[str, Any] | Unset = UNSET
        if not isinstance(self.strata, Unset):
            strata = self.strata.to_dict()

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
                "pages": pages,
                "noise": noise,
                "paths": paths,
                "php_new": php_new,
                "php_baseline_count": php_baseline_count,
                "rollback": rollback,
                "evidence": evidence,
            }
        )
        if strata is not UNSET:
            field_dict["strata"] = strata

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.own_plugin_update_detail_evidence_item import OwnPluginUpdateDetailEvidenceItem  # noqa: PLC0415
        from ..models.own_plugin_update_detail_noise import OwnPluginUpdateDetailNoise  # noqa: PLC0415
        from ..models.own_plugin_update_detail_pages_item import OwnPluginUpdateDetailPagesItem  # noqa: PLC0415
        from ..models.own_plugin_update_detail_rollback import OwnPluginUpdateDetailRollback  # noqa: PLC0415
        from ..models.own_plugin_update_detail_strata import OwnPluginUpdateDetailStrata  # noqa: PLC0415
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

        pages = []
        _pages = d.pop("pages")
        for pages_item_data in _pages:
            pages_item = OwnPluginUpdateDetailPagesItem.from_dict(pages_item_data)

            pages.append(pages_item)

        noise = OwnPluginUpdateDetailNoise.from_dict(d.pop("noise"))

        paths = cast(list[str], d.pop("paths"))

        php_new = cast(list[str], d.pop("php_new"))

        php_baseline_count = d.pop("php_baseline_count")

        rollback = OwnPluginUpdateDetailRollback.from_dict(d.pop("rollback"))

        evidence = []
        _evidence = d.pop("evidence")
        for evidence_item_data in _evidence:
            evidence_item = OwnPluginUpdateDetailEvidenceItem.from_dict(evidence_item_data)

            evidence.append(evidence_item)

        _strata = d.pop("strata", UNSET)
        strata: OwnPluginUpdateDetailStrata | Unset
        if isinstance(_strata, Unset):
            strata = UNSET
        else:
            strata = OwnPluginUpdateDetailStrata.from_dict(_strata)

        own_plugin_update_detail = cls(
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
            pages=pages,
            noise=noise,
            paths=paths,
            php_new=php_new,
            php_baseline_count=php_baseline_count,
            rollback=rollback,
            evidence=evidence,
            strata=strata,
        )

        own_plugin_update_detail.additional_properties = d
        return own_plugin_update_detail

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
