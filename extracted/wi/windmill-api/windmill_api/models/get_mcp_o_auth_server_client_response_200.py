import datetime
from typing import Any, Dict, List, Type, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

T = TypeVar("T", bound="GetMcpOAuthServerClientResponse200")


@_attrs_define
class GetMcpOAuthServerClientResponse200:
    """
    Attributes:
        client_id (str):
        client_name (str): The name the client chose when it registered, unverified.
        redirect_uris (List[str]):
        created_at (datetime.datetime):
    """

    client_id: str
    client_name: str
    redirect_uris: List[str]
    created_at: datetime.datetime
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        client_id = self.client_id
        client_name = self.client_name
        redirect_uris = self.redirect_uris

        created_at = self.created_at.isoformat()

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "client_id": client_id,
                "client_name": client_name,
                "redirect_uris": redirect_uris,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        client_id = d.pop("client_id")

        client_name = d.pop("client_name")

        redirect_uris = cast(List[str], d.pop("redirect_uris"))

        created_at = isoparse(d.pop("created_at"))

        get_mcp_o_auth_server_client_response_200 = cls(
            client_id=client_id,
            client_name=client_name,
            redirect_uris=redirect_uris,
            created_at=created_at,
        )

        get_mcp_o_auth_server_client_response_200.additional_properties = d
        return get_mcp_o_auth_server_client_response_200

    @property
    def additional_keys(self) -> List[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
