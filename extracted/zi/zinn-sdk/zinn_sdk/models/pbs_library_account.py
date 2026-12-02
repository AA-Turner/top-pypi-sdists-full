from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.pbs_library_account_licence_state import PbsLibraryAccountLicenceState
from ..models.pbs_library_account_plan import PbsLibraryAccountPlan
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.pbs_library_account_session import PbsLibraryAccountSession


T = TypeVar("T", bound="PbsLibraryAccount")


@_attrs_define
class PbsLibraryAccount:
    """
    Attributes:
        plan (PbsLibraryAccountPlan):
        can_save (bool):
        quota_bytes (int):
        used_bytes (int):
        item_count (int):
        max_items (int):
        max_item_bytes (int):
        max_image_bytes (int):
        max_image_edge (int):
        image_types (list[str]):
        teams_allowed (bool):
        licence_state (PbsLibraryAccountLicenceState | Unset):
        session (PbsLibraryAccountSession | Unset):
    """

    plan: PbsLibraryAccountPlan
    can_save: bool
    quota_bytes: int
    used_bytes: int
    item_count: int
    max_items: int
    max_item_bytes: int
    max_image_bytes: int
    max_image_edge: int
    image_types: list[str]
    teams_allowed: bool
    licence_state: PbsLibraryAccountLicenceState | Unset = UNSET
    session: PbsLibraryAccountSession | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan.value

        can_save = self.can_save

        quota_bytes = self.quota_bytes

        used_bytes = self.used_bytes

        item_count = self.item_count

        max_items = self.max_items

        max_item_bytes = self.max_item_bytes

        max_image_bytes = self.max_image_bytes

        max_image_edge = self.max_image_edge

        image_types = self.image_types

        teams_allowed = self.teams_allowed

        licence_state: str | Unset = UNSET
        if not isinstance(self.licence_state, Unset):
            licence_state = self.licence_state.value

        session: dict[str, Any] | Unset = UNSET
        if not isinstance(self.session, Unset):
            session = self.session.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan": plan,
                "can_save": can_save,
                "quota_bytes": quota_bytes,
                "used_bytes": used_bytes,
                "item_count": item_count,
                "max_items": max_items,
                "max_item_bytes": max_item_bytes,
                "max_image_bytes": max_image_bytes,
                "max_image_edge": max_image_edge,
                "image_types": image_types,
                "teams_allowed": teams_allowed,
            }
        )
        if licence_state is not UNSET:
            field_dict["licence_state"] = licence_state
        if session is not UNSET:
            field_dict["session"] = session

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.pbs_library_account_session import PbsLibraryAccountSession  # noqa: PLC0415

        d = dict(src_dict)
        plan = PbsLibraryAccountPlan(d.pop("plan"))

        can_save = d.pop("can_save")

        quota_bytes = d.pop("quota_bytes")

        used_bytes = d.pop("used_bytes")

        item_count = d.pop("item_count")

        max_items = d.pop("max_items")

        max_item_bytes = d.pop("max_item_bytes")

        max_image_bytes = d.pop("max_image_bytes")

        max_image_edge = d.pop("max_image_edge")

        image_types = cast(list[str], d.pop("image_types"))

        teams_allowed = d.pop("teams_allowed")

        _licence_state = d.pop("licence_state", UNSET)
        licence_state: PbsLibraryAccountLicenceState | Unset
        if isinstance(_licence_state, Unset):
            licence_state = UNSET
        else:
            licence_state = PbsLibraryAccountLicenceState(_licence_state)

        _session = d.pop("session", UNSET)
        session: PbsLibraryAccountSession | Unset
        if isinstance(_session, Unset):
            session = UNSET
        else:
            session = PbsLibraryAccountSession.from_dict(_session)

        pbs_library_account = cls(
            plan=plan,
            can_save=can_save,
            quota_bytes=quota_bytes,
            used_bytes=used_bytes,
            item_count=item_count,
            max_items=max_items,
            max_item_bytes=max_item_bytes,
            max_image_bytes=max_image_bytes,
            max_image_edge=max_image_edge,
            image_types=image_types,
            teams_allowed=teams_allowed,
            licence_state=licence_state,
            session=session,
        )

        pbs_library_account.additional_properties = d
        return pbs_library_account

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
