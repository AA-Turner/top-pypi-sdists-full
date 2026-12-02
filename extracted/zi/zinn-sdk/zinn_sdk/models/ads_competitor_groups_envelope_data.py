from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_competitor_groups_envelope_data_settings import AdsCompetitorGroupsEnvelopeDataSettings
    from ..models.ads_competitor_groups_run import AdsCompetitorGroupsRun
    from ..models.ads_found_rival import AdsFoundRival


T = TypeVar("T", bound="AdsCompetitorGroupsEnvelopeData")


@_attrs_define
class AdsCompetitorGroupsEnvelopeData:
    """
    Attributes:
        enabled (bool):
        switch (bool):
        settings (AdsCompetitorGroupsEnvelopeDataSettings):
        last_run (AdsCompetitorGroupsRun | None):
        pending (int): Proposals waiting for approval.
        found_rivals (list[AdsFoundRival] | Unset):
    """

    enabled: bool
    switch: bool
    settings: AdsCompetitorGroupsEnvelopeDataSettings
    last_run: AdsCompetitorGroupsRun | None
    pending: int
    found_rivals: list[AdsFoundRival] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_competitor_groups_run import AdsCompetitorGroupsRun  # noqa: PLC0415

        enabled = self.enabled

        switch = self.switch

        settings = self.settings.to_dict()

        last_run: dict[str, Any] | None
        if isinstance(self.last_run, AdsCompetitorGroupsRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        pending = self.pending

        found_rivals: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.found_rivals, Unset):
            found_rivals = []
            for found_rivals_item_data in self.found_rivals:
                found_rivals_item = found_rivals_item_data.to_dict()
                found_rivals.append(found_rivals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "switch": switch,
                "settings": settings,
                "last_run": last_run,
                "pending": pending,
            }
        )
        if found_rivals is not UNSET:
            field_dict["found_rivals"] = found_rivals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_competitor_groups_envelope_data_settings import AdsCompetitorGroupsEnvelopeDataSettings  # noqa: PLC0415
        from ..models.ads_competitor_groups_run import AdsCompetitorGroupsRun  # noqa: PLC0415
        from ..models.ads_found_rival import AdsFoundRival  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        switch = d.pop("switch")

        settings = AdsCompetitorGroupsEnvelopeDataSettings.from_dict(d.pop("settings"))

        def _parse_last_run(data: object) -> AdsCompetitorGroupsRun | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_0 = AdsCompetitorGroupsRun.from_dict(data)

                return last_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsCompetitorGroupsRun | None, data)

        last_run = _parse_last_run(d.pop("last_run"))

        pending = d.pop("pending")

        _found_rivals = d.pop("found_rivals", UNSET)
        found_rivals: list[AdsFoundRival] | Unset = UNSET
        if _found_rivals is not UNSET:
            found_rivals = []
            for found_rivals_item_data in _found_rivals:
                found_rivals_item = AdsFoundRival.from_dict(found_rivals_item_data)

                found_rivals.append(found_rivals_item)

        ads_competitor_groups_envelope_data = cls(
            enabled=enabled,
            switch=switch,
            settings=settings,
            last_run=last_run,
            pending=pending,
            found_rivals=found_rivals,
        )

        ads_competitor_groups_envelope_data.additional_properties = d
        return ads_competitor_groups_envelope_data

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
