import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..models.list_audit_logs_response_200_item_action_kind import ListAuditLogsResponse200ItemActionKind
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_audit_logs_response_200_item_parameters import ListAuditLogsResponse200ItemParameters


T = TypeVar("T", bound="ListAuditLogsResponse200Item")


@_attrs_define
class ListAuditLogsResponse200Item:
    """
    Attributes:
        workspace_id (str):
        id (int):
        timestamp (datetime.datetime):
        username (str):
        operation (str): what was done, as `<domain>.<action>` (e.g. `jobs.run.script`, `jobs.suspend_resume`)
        action_kind (ListAuditLogsResponse200ItemActionKind):
        resource (Union[Unset, str]):
        parameters (Union[Unset, ListAuditLogsResponse200ItemParameters]):
        span (Union[Unset, str]):
        token_label (Union[Unset, str]): Label of the token whose prefix is in span, while that token still exists
        token_owner (Union[Unset, str]): Workspace username of that token's owner, while the token and the user still
            exist
        client_ip (Union[Unset, str]): Address of the client that made the request. Forwarding headers are believed only
            from the proxies listed in the TRUSTED_PROXIES environment variable, or, when it is unset, from loopback and the
            private ranges, where a reverse proxy usually sits. Any host that reaches the server directly from a private
            address can then name any address here; peer_ip and forwarded_for tell such an entry apart. Absent on entries no
            request stands behind.
        user_agent (Union[Unset, str]): User-Agent header of the request.
        peer_ip (Union[Unset, str]): Address the connection itself came from, when it is not client_ip (the proxy that
            forwarded the request).
        forwarded_for (Union[Unset, str]): The forwarding header as the request carried it (CLIENT_IP_HEADER when set,
            else X-Forwarded-For), whether or not its sender was trusted.
    """

    workspace_id: str
    id: int
    timestamp: datetime.datetime
    username: str
    operation: str
    action_kind: ListAuditLogsResponse200ItemActionKind
    resource: Union[Unset, str] = UNSET
    parameters: Union[Unset, "ListAuditLogsResponse200ItemParameters"] = UNSET
    span: Union[Unset, str] = UNSET
    token_label: Union[Unset, str] = UNSET
    token_owner: Union[Unset, str] = UNSET
    client_ip: Union[Unset, str] = UNSET
    user_agent: Union[Unset, str] = UNSET
    peer_ip: Union[Unset, str] = UNSET
    forwarded_for: Union[Unset, str] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        workspace_id = self.workspace_id
        id = self.id
        timestamp = self.timestamp.isoformat()

        username = self.username
        operation = self.operation
        action_kind = self.action_kind.value

        resource = self.resource
        parameters: Union[Unset, Dict[str, Any]] = UNSET
        if not isinstance(self.parameters, Unset):
            parameters = self.parameters.to_dict()

        span = self.span
        token_label = self.token_label
        token_owner = self.token_owner
        client_ip = self.client_ip
        user_agent = self.user_agent
        peer_ip = self.peer_ip
        forwarded_for = self.forwarded_for

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workspace_id": workspace_id,
                "id": id,
                "timestamp": timestamp,
                "username": username,
                "operation": operation,
                "action_kind": action_kind,
            }
        )
        if resource is not UNSET:
            field_dict["resource"] = resource
        if parameters is not UNSET:
            field_dict["parameters"] = parameters
        if span is not UNSET:
            field_dict["span"] = span
        if token_label is not UNSET:
            field_dict["token_label"] = token_label
        if token_owner is not UNSET:
            field_dict["token_owner"] = token_owner
        if client_ip is not UNSET:
            field_dict["client_ip"] = client_ip
        if user_agent is not UNSET:
            field_dict["user_agent"] = user_agent
        if peer_ip is not UNSET:
            field_dict["peer_ip"] = peer_ip
        if forwarded_for is not UNSET:
            field_dict["forwarded_for"] = forwarded_for

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_audit_logs_response_200_item_parameters import ListAuditLogsResponse200ItemParameters

        d = src_dict.copy()
        workspace_id = d.pop("workspace_id")

        id = d.pop("id")

        timestamp = isoparse(d.pop("timestamp"))

        username = d.pop("username")

        operation = d.pop("operation")

        action_kind = ListAuditLogsResponse200ItemActionKind(d.pop("action_kind"))

        resource = d.pop("resource", UNSET)

        _parameters = d.pop("parameters", UNSET)
        parameters: Union[Unset, ListAuditLogsResponse200ItemParameters]
        if isinstance(_parameters, Unset):
            parameters = UNSET
        else:
            parameters = ListAuditLogsResponse200ItemParameters.from_dict(_parameters)

        span = d.pop("span", UNSET)

        token_label = d.pop("token_label", UNSET)

        token_owner = d.pop("token_owner", UNSET)

        client_ip = d.pop("client_ip", UNSET)

        user_agent = d.pop("user_agent", UNSET)

        peer_ip = d.pop("peer_ip", UNSET)

        forwarded_for = d.pop("forwarded_for", UNSET)

        list_audit_logs_response_200_item = cls(
            workspace_id=workspace_id,
            id=id,
            timestamp=timestamp,
            username=username,
            operation=operation,
            action_kind=action_kind,
            resource=resource,
            parameters=parameters,
            span=span,
            token_label=token_label,
            token_owner=token_owner,
            client_ip=client_ip,
            user_agent=user_agent,
            peer_ip=peer_ip,
            forwarded_for=forwarded_for,
        )

        list_audit_logs_response_200_item.additional_properties = d
        return list_audit_logs_response_200_item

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
