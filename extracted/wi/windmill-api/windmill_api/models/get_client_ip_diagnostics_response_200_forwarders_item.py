import datetime
from typing import Any, Dict, List, Type, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

T = TypeVar("T", bound="GetClientIpDiagnosticsResponse200ForwardersItem")


@_attrs_define
class GetClientIpDiagnosticsResponse200ForwardersItem:
    """
    Attributes:
        peer (str):
        attributed_only (bool): a Cloudflare edge, believed by audit entries and the login rate limit, never by token IP
            allowlists
        last_seen (datetime.datetime):
        requests (int):
    """

    peer: str
    attributed_only: bool
    last_seen: datetime.datetime
    requests: int
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        peer = self.peer
        attributed_only = self.attributed_only
        last_seen = self.last_seen.isoformat()

        requests = self.requests

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "peer": peer,
                "attributed_only": attributed_only,
                "last_seen": last_seen,
                "requests": requests,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        peer = d.pop("peer")

        attributed_only = d.pop("attributed_only")

        last_seen = isoparse(d.pop("last_seen"))

        requests = d.pop("requests")

        get_client_ip_diagnostics_response_200_forwarders_item = cls(
            peer=peer,
            attributed_only=attributed_only,
            last_seen=last_seen,
            requests=requests,
        )

        get_client_ip_diagnostics_response_200_forwarders_item.additional_properties = d
        return get_client_ip_diagnostics_response_200_forwarders_item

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
