from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_conversion_setup_server_state import AdsConversionSetupServerState

if TYPE_CHECKING:
    from ..models.ads_conversion_setup_server_actions_item import AdsConversionSetupServerActionsItem
    from ..models.ads_conversion_setup_server_mapped import AdsConversionSetupServerMapped


T = TypeVar("T", bound="AdsConversionSetupServer")


@_attrs_define
class AdsConversionSetupServer:
    """
    Attributes:
        state (AdsConversionSetupServerState):
        actions (list[AdsConversionSetupServerActionsItem]):
        mapped (AdsConversionSetupServerMapped):
        received (int):
        uploaded (int):
        last_outcome_at (datetime.datetime | None):
    """

    state: AdsConversionSetupServerState
    actions: list[AdsConversionSetupServerActionsItem]
    mapped: AdsConversionSetupServerMapped
    received: int
    uploaded: int
    last_outcome_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        actions = []
        for actions_item_data in self.actions:
            actions_item = actions_item_data.to_dict()
            actions.append(actions_item)

        mapped = self.mapped.to_dict()

        received = self.received

        uploaded = self.uploaded

        last_outcome_at: None | str
        if isinstance(self.last_outcome_at, datetime.datetime):
            last_outcome_at = self.last_outcome_at.isoformat()
        else:
            last_outcome_at = self.last_outcome_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "actions": actions,
                "mapped": mapped,
                "received": received,
                "uploaded": uploaded,
                "last_outcome_at": last_outcome_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_conversion_setup_server_actions_item import AdsConversionSetupServerActionsItem  # noqa: PLC0415
        from ..models.ads_conversion_setup_server_mapped import AdsConversionSetupServerMapped  # noqa: PLC0415

        d = dict(src_dict)
        state = AdsConversionSetupServerState(d.pop("state"))

        actions = []
        _actions = d.pop("actions")
        for actions_item_data in _actions:
            actions_item = AdsConversionSetupServerActionsItem.from_dict(actions_item_data)

            actions.append(actions_item)

        mapped = AdsConversionSetupServerMapped.from_dict(d.pop("mapped"))

        received = d.pop("received")

        uploaded = d.pop("uploaded")

        def _parse_last_outcome_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_outcome_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_outcome_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_outcome_at = _parse_last_outcome_at(d.pop("last_outcome_at"))

        ads_conversion_setup_server = cls(
            state=state,
            actions=actions,
            mapped=mapped,
            received=received,
            uploaded=uploaded,
            last_outcome_at=last_outcome_at,
        )

        ads_conversion_setup_server.additional_properties = d
        return ads_conversion_setup_server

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
