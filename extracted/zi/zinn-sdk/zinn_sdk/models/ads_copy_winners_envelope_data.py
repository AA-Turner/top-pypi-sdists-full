from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_copy_winners_envelope_data_mode import AdsCopyWinnersEnvelopeDataMode

if TYPE_CHECKING:
    from ..models.ads_copy_winners_envelope_data_settings import AdsCopyWinnersEnvelopeDataSettings
    from ..models.ads_copy_winners_run import AdsCopyWinnersRun


T = TypeVar("T", bound="AdsCopyWinnersEnvelopeData")


@_attrs_define
class AdsCopyWinnersEnvelopeData:
    """
    Attributes:
        on (bool):
        mode (AdsCopyWinnersEnvelopeDataMode):
        settings (AdsCopyWinnersEnvelopeDataSettings):
        last_run (AdsCopyWinnersRun | None):
        pending (int): This account's copies waiting for approval, in any of the org's accounts.
    """

    on: bool
    mode: AdsCopyWinnersEnvelopeDataMode
    settings: AdsCopyWinnersEnvelopeDataSettings
    last_run: AdsCopyWinnersRun | None
    pending: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_copy_winners_run import AdsCopyWinnersRun  # noqa: PLC0415

        on = self.on

        mode = self.mode.value

        settings = self.settings.to_dict()

        last_run: dict[str, Any] | None
        if isinstance(self.last_run, AdsCopyWinnersRun):
            last_run = self.last_run.to_dict()
        else:
            last_run = self.last_run

        pending = self.pending

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "on": on,
                "mode": mode,
                "settings": settings,
                "last_run": last_run,
                "pending": pending,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_copy_winners_envelope_data_settings import AdsCopyWinnersEnvelopeDataSettings  # noqa: PLC0415
        from ..models.ads_copy_winners_run import AdsCopyWinnersRun  # noqa: PLC0415

        d = dict(src_dict)
        on = d.pop("on")

        mode = AdsCopyWinnersEnvelopeDataMode(d.pop("mode"))

        settings = AdsCopyWinnersEnvelopeDataSettings.from_dict(d.pop("settings"))

        def _parse_last_run(data: object) -> AdsCopyWinnersRun | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_run_type_0 = AdsCopyWinnersRun.from_dict(data)

                return last_run_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsCopyWinnersRun | None, data)

        last_run = _parse_last_run(d.pop("last_run"))

        pending = d.pop("pending")

        ads_copy_winners_envelope_data = cls(
            on=on,
            mode=mode,
            settings=settings,
            last_run=last_run,
            pending=pending,
        )

        ads_copy_winners_envelope_data.additional_properties = d
        return ads_copy_winners_envelope_data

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
