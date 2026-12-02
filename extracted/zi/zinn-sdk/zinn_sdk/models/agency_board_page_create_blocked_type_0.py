from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_board_page_create_blocked_type_0_code import AgencyBoardPageCreateBlockedType0Code

T = TypeVar("T", bound="AgencyBoardPageCreateBlockedType0")


@_attrs_define
class AgencyBoardPageCreateBlockedType0:
    """Why this caller cannot create a board here, as a MACHINE CODE the client renders in the customer's own language — or
    `null` when they can.

    ⛔⛔ It exists because the list deliberately does **not** refuse an un-entitled caller, and must not: an organisation
    invited to somebody else's board is not entitled to boards of its own and still has to be able to open this page. So
    the list succeeds, the create refuses, and without this field the screen between them offers a button that can only
    fail. Measured on production 2026-09-03: `GET` returned `200 {"data": []}` and `POST` returned `422
    FEATURE_NOT_INCLUDED` for the same organisation.

    ⛔ A CODE, not a sentence, and it carried the entitlement layer's English prose until W39-A measured what that meant:
    this console ships in 57 locales and was rendering the sentence verbatim, so an agency reading the product in German
    got an English refusal on the one screen where they are already blocked (§2.7).

    ⭐ It is also where a QUOTA refusal belongs — a plan that includes boards but has run out of them is a different
    refusal with the same consequence for the button, and one field beats two concepts a console must combine.

        Attributes:
            code (AgencyBoardPageCreateBlockedType0Code): `boards_not_in_plan` — the organisation has a plan and boards are
                not in it, so the remedy is an upgrade. `no_active_plan` — nothing in the org chain grants anything, so the
                remedy is choosing a plan. The two are kept apart because telling an org with no subscription to "upgrade" sends
                them to compare their current plan against nothing, which is what `require_feature`'s own docstring warns about.
            plan_name (None | str): The plan the organisation is actually on, so the client can name it. Always `null` for
                `no_active_plan` — there is no plan to name.
    """

    code: AgencyBoardPageCreateBlockedType0Code
    plan_name: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        plan_name: None | str
        plan_name = self.plan_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "plan_name": plan_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = AgencyBoardPageCreateBlockedType0Code(d.pop("code"))

        def _parse_plan_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        plan_name = _parse_plan_name(d.pop("plan_name"))

        agency_board_page_create_blocked_type_0 = cls(
            code=code,
            plan_name=plan_name,
        )

        agency_board_page_create_blocked_type_0.additional_properties = d
        return agency_board_page_create_blocked_type_0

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
