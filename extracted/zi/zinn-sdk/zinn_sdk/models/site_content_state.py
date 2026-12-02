from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.site_content_state_state import SiteContentStateState

T = TypeVar("T", bound="SiteContentState")


@_attrs_define
class SiteContentState:
    """
    Attributes:
        site_id (UUID):
        state (SiteContentStateState): `unknown` means the server could not be asked — never render it as `empty`.
            Example: empty.
    """

    site_id: UUID
    state: SiteContentStateState

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        state = self.state.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "site_id": site_id,
                "state": state,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        state = SiteContentStateState(d.pop("state"))

        site_content_state = cls(
            site_id=site_id,
            state=state,
        )

        return site_content_state
