from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_board import AgencyBoard
    from ..models.agency_board_page_create_blocked_type_0 import AgencyBoardPageCreateBlockedType0
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="AgencyBoardPage")


@_attrs_define
class AgencyBoardPage:
    """
    Attributes:
        data (list[AgencyBoard]):
        page (PageMeta):
        create_blocked (AgencyBoardPageCreateBlockedType0 | None | Unset): Why this caller cannot create a board here,
            as a MACHINE CODE the client renders in the customer's own language — or `null` when they can.

            ⛔⛔ It exists because the list deliberately does **not** refuse an un-entitled caller, and must not: an
            organisation invited to somebody else's board is not entitled to boards of its own and still has to be able to
            open this page. So the list succeeds, the create refuses, and without this field the screen between them offers
            a button that can only fail. Measured on production 2026-09-03: `GET` returned `200 {"data": []}` and `POST`
            returned `422 FEATURE_NOT_INCLUDED` for the same organisation.

            ⛔ A CODE, not a sentence, and it carried the entitlement layer's English prose until W39-A measured what that
            meant: this console ships in 57 locales and was rendering the sentence verbatim, so an agency reading the
            product in German got an English refusal on the one screen where they are already blocked (§2.7).

            ⭐ It is also where a QUOTA refusal belongs — a plan that includes boards but has run out of them is a different
            refusal with the same consequence for the button, and one field beats two concepts a console must combine.
    """

    data: list[AgencyBoard]
    page: PageMeta
    create_blocked: AgencyBoardPageCreateBlockedType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_board_page_create_blocked_type_0 import AgencyBoardPageCreateBlockedType0  # noqa: PLC0415

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        create_blocked: dict[str, Any] | None | Unset
        if isinstance(self.create_blocked, Unset):
            create_blocked = UNSET
        elif isinstance(self.create_blocked, AgencyBoardPageCreateBlockedType0):
            create_blocked = self.create_blocked.to_dict()
        else:
            create_blocked = self.create_blocked

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
            }
        )
        if create_blocked is not UNSET:
            field_dict["create_blocked"] = create_blocked

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_board import AgencyBoard  # noqa: PLC0415
        from ..models.agency_board_page_create_blocked_type_0 import AgencyBoardPageCreateBlockedType0  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AgencyBoard.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        def _parse_create_blocked(data: object) -> AgencyBoardPageCreateBlockedType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                create_blocked_type_0 = AgencyBoardPageCreateBlockedType0.from_dict(data)

                return create_blocked_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencyBoardPageCreateBlockedType0 | None | Unset, data)

        create_blocked = _parse_create_blocked(d.pop("create_blocked", UNSET))

        agency_board_page = cls(
            data=data,
            page=page,
            create_blocked=create_blocked,
        )

        agency_board_page.additional_properties = d
        return agency_board_page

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
