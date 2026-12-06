from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_lite_speed_tuning_refusal_type_1 import ComputeServerLiteSpeedTuningRefusalType1
from ..models.compute_server_lite_speed_tuning_refusal_type_2_type_1 import (
    ComputeServerLiteSpeedTuningRefusalType2Type1,
)
from ..models.compute_server_lite_speed_tuning_refusal_type_3_type_1 import (
    ComputeServerLiteSpeedTuningRefusalType3Type1,
)

if TYPE_CHECKING:
    from ..models.compute_server_lite_speed_settings import ComputeServerLiteSpeedSettings
    from ..models.compute_server_lite_speed_tuning_bounds import ComputeServerLiteSpeedTuningBounds
    from ..models.compute_server_lite_speed_tuning_last_command_type_0 import (
        ComputeServerLiteSpeedTuningLastCommandType0,
    )


T = TypeVar("T", bound="ComputeServerLiteSpeedTuning")


@_attrs_define
class ComputeServerLiteSpeedTuning:
    """The LiteSpeed Enterprise tuning card of one server (CP-LSWS r10).

    Attributes:
        available (bool): True when the server runs LiteSpeed Enterprise and the card may change it.
        refusal (ComputeServerLiteSpeedTuningRefusalType1 | ComputeServerLiteSpeedTuningRefusalType2Type1 |
            ComputeServerLiteSpeedTuningRefusalType3Type1 | None): Why the card cannot change the server (a
            `refusal.compute.*` key); null when it can.
        settings (ComputeServerLiteSpeedSettings): The four LiteSpeed Enterprise settings the tuning card sets (CP-LSWS
            r10).
        saved (bool): True when `settings` are the customer's saved values; false = LiteSpeed's defaults.
        bounds (ComputeServerLiteSpeedTuningBounds):
        last_command (ComputeServerLiteSpeedTuningLastCommandType0 | None): The latest apply or rollback on the server;
            null when there has been none.
    """

    available: bool
    refusal: (
        ComputeServerLiteSpeedTuningRefusalType1
        | ComputeServerLiteSpeedTuningRefusalType2Type1
        | ComputeServerLiteSpeedTuningRefusalType3Type1
        | None
    )
    settings: ComputeServerLiteSpeedSettings
    saved: bool
    bounds: ComputeServerLiteSpeedTuningBounds
    last_command: ComputeServerLiteSpeedTuningLastCommandType0 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_server_lite_speed_tuning_last_command_type_0 import (
            ComputeServerLiteSpeedTuningLastCommandType0,  # noqa: PLC0415
        )

        available = self.available

        refusal: None | str
        if isinstance(self.refusal, ComputeServerLiteSpeedTuningRefusalType1):
            refusal = self.refusal.value
        elif isinstance(self.refusal, ComputeServerLiteSpeedTuningRefusalType2Type1):
            refusal = self.refusal.value
        elif isinstance(self.refusal, ComputeServerLiteSpeedTuningRefusalType3Type1):
            refusal = self.refusal.value
        else:
            refusal = self.refusal

        settings = self.settings.to_dict()

        saved = self.saved

        bounds = self.bounds.to_dict()

        last_command: dict[str, Any] | None
        if isinstance(self.last_command, ComputeServerLiteSpeedTuningLastCommandType0):
            last_command = self.last_command.to_dict()
        else:
            last_command = self.last_command

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "refusal": refusal,
                "settings": settings,
                "saved": saved,
                "bounds": bounds,
                "last_command": last_command,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_server_lite_speed_settings import ComputeServerLiteSpeedSettings  # noqa: PLC0415
        from ..models.compute_server_lite_speed_tuning_bounds import ComputeServerLiteSpeedTuningBounds  # noqa: PLC0415
        from ..models.compute_server_lite_speed_tuning_last_command_type_0 import (
            ComputeServerLiteSpeedTuningLastCommandType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_refusal(
            data: object,
        ) -> (
            ComputeServerLiteSpeedTuningRefusalType1
            | ComputeServerLiteSpeedTuningRefusalType2Type1
            | ComputeServerLiteSpeedTuningRefusalType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_1 = ComputeServerLiteSpeedTuningRefusalType1(data)

                return refusal_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_2_type_1 = ComputeServerLiteSpeedTuningRefusalType2Type1(data)

                return refusal_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                refusal_type_3_type_1 = ComputeServerLiteSpeedTuningRefusalType3Type1(data)

                return refusal_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeServerLiteSpeedTuningRefusalType1
                | ComputeServerLiteSpeedTuningRefusalType2Type1
                | ComputeServerLiteSpeedTuningRefusalType3Type1
                | None,
                data,
            )

        refusal = _parse_refusal(d.pop("refusal"))

        settings = ComputeServerLiteSpeedSettings.from_dict(d.pop("settings"))

        saved = d.pop("saved")

        bounds = ComputeServerLiteSpeedTuningBounds.from_dict(d.pop("bounds"))

        def _parse_last_command(data: object) -> ComputeServerLiteSpeedTuningLastCommandType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                last_command_type_0 = ComputeServerLiteSpeedTuningLastCommandType0.from_dict(data)

                return last_command_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputeServerLiteSpeedTuningLastCommandType0 | None, data)

        last_command = _parse_last_command(d.pop("last_command"))

        compute_server_lite_speed_tuning = cls(
            available=available,
            refusal=refusal,
            settings=settings,
            saved=saved,
            bounds=bounds,
            last_command=last_command,
        )

        compute_server_lite_speed_tuning.additional_properties = d
        return compute_server_lite_speed_tuning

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
