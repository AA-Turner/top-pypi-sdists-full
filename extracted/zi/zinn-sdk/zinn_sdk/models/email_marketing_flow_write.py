from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_marketing_flow_write_trigger import EmailMarketingFlowWriteTrigger
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.email_marketing_flow_step_write import EmailMarketingFlowStepWrite


T = TypeVar("T", bound="EmailMarketingFlowWrite")


@_attrs_define
class EmailMarketingFlowWrite:
    """
    Attributes:
        name (str | Unset):
        list_id (UUID | Unset):
        sender_id (None | Unset | UUID):
        from_name (str | Unset):
        reply_to (str | Unset):
        postal_address (str | Unset):
        trigger (EmailMarketingFlowWriteTrigger | Unset):
        date_field (str | Unset):
        steps (list[EmailMarketingFlowStepWrite] | Unset):
    """

    name: str | Unset = UNSET
    list_id: UUID | Unset = UNSET
    sender_id: None | Unset | UUID = UNSET
    from_name: str | Unset = UNSET
    reply_to: str | Unset = UNSET
    postal_address: str | Unset = UNSET
    trigger: EmailMarketingFlowWriteTrigger | Unset = UNSET
    date_field: str | Unset = UNSET
    steps: list[EmailMarketingFlowStepWrite] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        list_id: str | Unset = UNSET
        if not isinstance(self.list_id, Unset):
            list_id = str(self.list_id)

        sender_id: None | str | Unset
        if isinstance(self.sender_id, Unset):
            sender_id = UNSET
        elif isinstance(self.sender_id, UUID):
            sender_id = str(self.sender_id)
        else:
            sender_id = self.sender_id

        from_name = self.from_name

        reply_to = self.reply_to

        postal_address = self.postal_address

        trigger: str | Unset = UNSET
        if not isinstance(self.trigger, Unset):
            trigger = self.trigger.value

        date_field = self.date_field

        steps: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.steps, Unset):
            steps = []
            for steps_item_data in self.steps:
                steps_item = steps_item_data.to_dict()
                steps.append(steps_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if list_id is not UNSET:
            field_dict["list_id"] = list_id
        if sender_id is not UNSET:
            field_dict["sender_id"] = sender_id
        if from_name is not UNSET:
            field_dict["from_name"] = from_name
        if reply_to is not UNSET:
            field_dict["reply_to"] = reply_to
        if postal_address is not UNSET:
            field_dict["postal_address"] = postal_address
        if trigger is not UNSET:
            field_dict["trigger"] = trigger
        if date_field is not UNSET:
            field_dict["date_field"] = date_field
        if steps is not UNSET:
            field_dict["steps"] = steps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_flow_step_write import EmailMarketingFlowStepWrite  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name", UNSET)

        _list_id = d.pop("list_id", UNSET)
        list_id: UUID | Unset
        if isinstance(_list_id, Unset):
            list_id = UNSET
        else:
            list_id = UUID(_list_id)

        def _parse_sender_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sender_id_type_0 = UUID(data)

                return sender_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        sender_id = _parse_sender_id(d.pop("sender_id", UNSET))

        from_name = d.pop("from_name", UNSET)

        reply_to = d.pop("reply_to", UNSET)

        postal_address = d.pop("postal_address", UNSET)

        _trigger = d.pop("trigger", UNSET)
        trigger: EmailMarketingFlowWriteTrigger | Unset
        if isinstance(_trigger, Unset):
            trigger = UNSET
        else:
            trigger = EmailMarketingFlowWriteTrigger(_trigger)

        date_field = d.pop("date_field", UNSET)

        _steps = d.pop("steps", UNSET)
        steps: list[EmailMarketingFlowStepWrite] | Unset = UNSET
        if _steps is not UNSET:
            steps = []
            for steps_item_data in _steps:
                steps_item = EmailMarketingFlowStepWrite.from_dict(steps_item_data)

                steps.append(steps_item)

        email_marketing_flow_write = cls(
            name=name,
            list_id=list_id,
            sender_id=sender_id,
            from_name=from_name,
            reply_to=reply_to,
            postal_address=postal_address,
            trigger=trigger,
            date_field=date_field,
            steps=steps,
        )

        email_marketing_flow_write.additional_properties = d
        return email_marketing_flow_write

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
