from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_add_panel_status_panel_state import ComputeAddPanelStatusPanelState
from ..models.compute_add_panel_status_reason_type_1 import ComputeAddPanelStatusReasonType1
from ..models.compute_add_panel_status_reason_type_2_type_1 import ComputeAddPanelStatusReasonType2Type1
from ..models.compute_add_panel_status_reason_type_3_type_1 import ComputeAddPanelStatusReasonType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.compute_panel_message_refusal import ComputePanelMessageRefusal


T = TypeVar("T", bound="ComputeAddPanelStatus")


@_attrs_define
class ComputeAddPanelStatus:
    """
    Attributes:
        available (bool):
        reason (ComputeAddPanelStatusReasonType1 | ComputeAddPanelStatusReasonType2Type1 |
            ComputeAddPanelStatusReasonType3Type1 | None):
        panel_state (ComputeAddPanelStatusPanelState):
        panel_message (str): A registered `refusal.enrol.*` sentence, or blank — never a raw error (an SSH error with an
            address reached a customer before PANEL-C r10).
        key_line (str): The Zinn® panel's access key, PUBLIC line only (`ssh-ed25519 AAAA… comment`), for a server we
            did not build with it (bought bare). The customer adds it to `key_path` before pressing Add, because the
            enrolment signs in with that key; without it the enrolment ends `refusal.enrol.keyNotInstalled`. `""` when no
            step is needed (a server built with our key, a panel being added or already on) or the key cannot be read right
            now. Never the private half, never the customer's own key.
        key_path (str): The file `key_line` goes in on the server: the `authorized_keys` of the account the enrolment
            signs in as, the box's own login user (`/home/admin/.ssh/authorized_keys` on a box built with the access model),
            never a fixed `/root` path; `""` exactly when `key_line` is.
        panel_message_refusal (ComputePanelMessageRefusal | None | Unset):
    """

    available: bool
    reason: (
        ComputeAddPanelStatusReasonType1
        | ComputeAddPanelStatusReasonType2Type1
        | ComputeAddPanelStatusReasonType3Type1
        | None
    )
    panel_state: ComputeAddPanelStatusPanelState
    panel_message: str
    key_line: str
    key_path: str
    panel_message_refusal: ComputePanelMessageRefusal | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.compute_panel_message_refusal import ComputePanelMessageRefusal  # noqa: PLC0415

        available = self.available

        reason: None | str
        if isinstance(self.reason, ComputeAddPanelStatusReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeAddPanelStatusReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, ComputeAddPanelStatusReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        panel_state = self.panel_state.value

        panel_message = self.panel_message

        key_line = self.key_line

        key_path = self.key_path

        panel_message_refusal: dict[str, Any] | None | Unset
        if isinstance(self.panel_message_refusal, Unset):
            panel_message_refusal = UNSET
        elif isinstance(self.panel_message_refusal, ComputePanelMessageRefusal):
            panel_message_refusal = self.panel_message_refusal.to_dict()
        else:
            panel_message_refusal = self.panel_message_refusal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "panel_state": panel_state,
                "panel_message": panel_message,
                "key_line": key_line,
                "key_path": key_path,
            }
        )
        if panel_message_refusal is not UNSET:
            field_dict["panel_message_refusal"] = panel_message_refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_panel_message_refusal import ComputePanelMessageRefusal  # noqa: PLC0415

        d = dict(src_dict)
        available = d.pop("available")

        def _parse_reason(
            data: object,
        ) -> (
            ComputeAddPanelStatusReasonType1
            | ComputeAddPanelStatusReasonType2Type1
            | ComputeAddPanelStatusReasonType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_1 = ComputeAddPanelStatusReasonType1(data)

                return reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_2_type_1 = ComputeAddPanelStatusReasonType2Type1(data)

                return reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reason_type_3_type_1 = ComputeAddPanelStatusReasonType3Type1(data)

                return reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                ComputeAddPanelStatusReasonType1
                | ComputeAddPanelStatusReasonType2Type1
                | ComputeAddPanelStatusReasonType3Type1
                | None,
                data,
            )

        reason = _parse_reason(d.pop("reason"))

        panel_state = ComputeAddPanelStatusPanelState(d.pop("panel_state"))

        panel_message = d.pop("panel_message")

        key_line = d.pop("key_line")

        key_path = d.pop("key_path")

        def _parse_panel_message_refusal(data: object) -> ComputePanelMessageRefusal | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                panel_message_refusal_type_0 = ComputePanelMessageRefusal.from_dict(data)

                return panel_message_refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ComputePanelMessageRefusal | None | Unset, data)

        panel_message_refusal = _parse_panel_message_refusal(d.pop("panel_message_refusal", UNSET))

        compute_add_panel_status = cls(
            available=available,
            reason=reason,
            panel_state=panel_state,
            panel_message=panel_message,
            key_line=key_line,
            key_path=key_path,
            panel_message_refusal=panel_message_refusal,
        )

        compute_add_panel_status.additional_properties = d
        return compute_add_panel_status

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
