from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_autopilot_access_platform_identity_kind import SeoAutopilotAccessPlatformIdentityKind
from ..models.seo_autopilot_access_platform_platform import SeoAutopilotAccessPlatformPlatform
from ..models.seo_autopilot_access_platform_role import SeoAutopilotAccessPlatformRole
from ..models.seo_autopilot_access_platform_state import SeoAutopilotAccessPlatformState

T = TypeVar("T", bound="SeoAutopilotAccessPlatform")


@_attrs_define
class SeoAutopilotAccessPlatform:
    """One platform the customer can hand to our team.

    Attributes:
        platform (SeoAutopilotAccessPlatformPlatform):
        role (SeoAutopilotAccessPlatformRole):
        identity_kind (SeoAutopilotAccessPlatformIdentityKind):
        identity (str): The address, Business portfolio ID or profile the customer adds.
        invite_url (str):
        state (SeoAutopilotAccessPlatformState):
        item_id (None | UUID):
    """

    platform: SeoAutopilotAccessPlatformPlatform
    role: SeoAutopilotAccessPlatformRole
    identity_kind: SeoAutopilotAccessPlatformIdentityKind
    identity: str
    invite_url: str
    state: SeoAutopilotAccessPlatformState
    item_id: None | UUID
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        platform = self.platform.value

        role = self.role.value

        identity_kind = self.identity_kind.value

        identity = self.identity

        invite_url = self.invite_url

        state = self.state.value

        item_id: None | str
        if isinstance(self.item_id, UUID):
            item_id = str(self.item_id)
        else:
            item_id = self.item_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "platform": platform,
                "role": role,
                "identity_kind": identity_kind,
                "identity": identity,
                "invite_url": invite_url,
                "state": state,
                "item_id": item_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        platform = SeoAutopilotAccessPlatformPlatform(d.pop("platform"))

        role = SeoAutopilotAccessPlatformRole(d.pop("role"))

        identity_kind = SeoAutopilotAccessPlatformIdentityKind(d.pop("identity_kind"))

        identity = d.pop("identity")

        invite_url = d.pop("invite_url")

        state = SeoAutopilotAccessPlatformState(d.pop("state"))

        def _parse_item_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                item_id_type_0 = UUID(data)

                return item_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        item_id = _parse_item_id(d.pop("item_id"))

        seo_autopilot_access_platform = cls(
            platform=platform,
            role=role,
            identity_kind=identity_kind,
            identity=identity,
            invite_url=invite_url,
            state=state,
            item_id=item_id,
        )

        seo_autopilot_access_platform.additional_properties = d
        return seo_autopilot_access_platform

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
