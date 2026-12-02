from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.compute_panel_message_refusal_params import ComputePanelMessageRefusalParams


T = TypeVar("T", bound="ComputePanelMessageRefusal")


@_attrs_define
class ComputePanelMessageRefusal:
    """The catalogue form of `panel_message`: its `refusal.enrol.*` `key` plus `params`, so the dashboard renders the
    sentence in the reader's language. Null when `panel_message` is blank.

        Attributes:
            key (str):  Example: refusal.enrol.couldNotCheck.
            params (ComputePanelMessageRefusalParams):  Example: {}.
    """

    key: str
    params: ComputePanelMessageRefusalParams

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "key": key,
                "params": params,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.compute_panel_message_refusal_params import ComputePanelMessageRefusalParams  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        params = ComputePanelMessageRefusalParams.from_dict(d.pop("params"))

        compute_panel_message_refusal = cls(
            key=key,
            params=params,
        )

        return compute_panel_message_refusal
