from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.refusal_action import RefusalAction
    from ..models.refusal_params import RefusalParams


T = TypeVar("T", bound="Refusal")


@_attrs_define
class Refusal:
    """A refusal's message KEY and the values its sentence interpolates, so the surface that has the reader's locale
    renders it.19 ("no hardcoded user-facing strings", "no English-only anything ever ships").

    ⭐ The seam is §57's, reused rather than reinvented: the engine decides a key plus parameters and the client renders
    `t(key, params)` from its own catalogue, exactly as it already does for `VendorFailure.message_key`. The engine does
    not know the reader's locale — a refusal is raised deep in a service, sometimes inside a Temporal activity with no
    request at all — so it must not try to translate.

    ⛔ A key this client does not carry falls back to the envelope's English `message` rather than rendering raw, which
    is why a new engine key can never put `refusal.compute.someNewThing` on a customer's screen.

        Attributes:
            key (str): The catalogue key, `refusal.<area>.<thing>`. The AREA is the product the customer thinks they are
                using, not the Python module the sentence came from. Example: refusal.compute.alreadyThatSize.
            params (RefusalParams): The values the template interpolates, already stringified. ⛔ Strings, never numbers or
                dates: a value a customer must read AS a number or a date belongs in a key the surface formats for their locale,
                not in a parameter Python has already rendered one way for everybody. Example: {'label': 'web-01'}.
            action (RefusalAction | Unset): P1-122: the way forward a limit, quota, allowance or not-on-plan refusal offers,
                present only on such a refusal and never for a reseller's client (whose panel must not show our pages).
                `label_key` is a catalogue key the client renders like `key`; `target` is an in-app dashboard path (always
                starts with `/`) where the limit is lifted. MCP and the CLI may show it as a link into the dashboard. A target
                may name the subject of the refusal (r62: `/sites/<site id>/plan` for a plan on another product line or
                infrastructure, where the site move is offered), always filled in; with no subject known it falls back to a
                general page (`/sites`).
    """

    key: str
    params: RefusalParams
    action: RefusalAction | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        params = self.params.to_dict()

        action: dict[str, Any] | Unset = UNSET
        if not isinstance(self.action, Unset):
            action = self.action.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "params": params,
            }
        )
        if action is not UNSET:
            field_dict["action"] = action

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.refusal_action import RefusalAction  # noqa: PLC0415
        from ..models.refusal_params import RefusalParams  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        params = RefusalParams.from_dict(d.pop("params"))

        _action = d.pop("action", UNSET)
        action: RefusalAction | Unset
        if isinstance(_action, Unset):
            action = UNSET
        else:
            action = RefusalAction.from_dict(_action)

        refusal = cls(
            key=key,
            params=params,
            action=action,
        )

        refusal.additional_properties = d
        return refusal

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
