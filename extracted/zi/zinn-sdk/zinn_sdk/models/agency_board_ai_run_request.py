from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_ai_run_request_function import AgencyBoardAiRunRequestFunction
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board_ai_run_request_options import AgencyBoardAiRunRequestOptions


T = TypeVar("T", bound="AgencyBoardAiRunRequest")


@_attrs_define
class AgencyBoardAiRunRequest:
    """
    Attributes:
        function (AgencyBoardAiRunRequestFunction): Which AI function to run.
        card_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        apply (bool | Unset): Write the result to the board. Defaults to **false**: AI on a board proposes and a person
            commits, so the irreversible half must be asked for explicitly. Default: False.
        force (bool | Unset): Re-run rather than replay. An identical call within 15 minutes is served from the previous
            run with no model call and no charge, so a retried automation cannot bill twice; `force` opts out of that.
            Default: False.
        options (AgencyBoardAiRunRequestOptions | Unset): Per-function input. `draft_card` takes `brief` and optionally
            `source`; `release_notes` takes `column_id`.
    """

    function: AgencyBoardAiRunRequestFunction
    card_id: UUID | Unset = UNSET
    apply: bool | Unset = False
    force: bool | Unset = False
    options: AgencyBoardAiRunRequestOptions | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        function = self.function.value

        card_id: str | Unset = UNSET
        if not isinstance(self.card_id, Unset):
            card_id = str(self.card_id)

        apply = self.apply

        force = self.force

        options: dict[str, Any] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = self.options.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "function": function,
            }
        )
        if card_id is not UNSET:
            field_dict["card_id"] = card_id
        if apply is not UNSET:
            field_dict["apply"] = apply
        if force is not UNSET:
            field_dict["force"] = force
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board_ai_run_request_options import AgencyBoardAiRunRequestOptions  # noqa: PLC0415

        d = dict(src_dict)
        function = AgencyBoardAiRunRequestFunction(d.pop("function"))

        _card_id = d.pop("card_id", UNSET)
        card_id: UUID | Unset
        if isinstance(_card_id, Unset):
            card_id = UNSET
        else:
            card_id = UUID(_card_id)

        apply = d.pop("apply", UNSET)

        force = d.pop("force", UNSET)

        _options = d.pop("options", UNSET)
        options: AgencyBoardAiRunRequestOptions | Unset
        if isinstance(_options, Unset):
            options = UNSET
        else:
            options = AgencyBoardAiRunRequestOptions.from_dict(_options)

        agency_board_ai_run_request = cls(
            function=function,
            card_id=card_id,
            apply=apply,
            force=force,
            options=options,
        )

        agency_board_ai_run_request.additional_properties = d
        return agency_board_ai_run_request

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
