import datetime
from typing import TYPE_CHECKING, Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field
from dateutil.parser import isoparse

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_variable_response_200_item_extra_perms import ListVariableResponse200ItemExtraPerms


T = TypeVar("T", bound="ListVariableResponse200Item")


@_attrs_define
class ListVariableResponse200Item:
    """
    Attributes:
        workspace_id (str):
        path (str):
        is_secret (bool):
        extra_perms (ListVariableResponse200ItemExtraPerms):
        value (Union[Unset, str]):
        description (Union[Unset, str]):
        account (Union[Unset, int]):
        is_oauth (Union[Unset, bool]):
        is_expired (Union[Unset, bool]):
        refresh_error (Union[Unset, str]):
        is_linked (Union[Unset, bool]): A resource owns this variable, at the variable's own path or as one of its
            `<resource path>_<field>` secrets
        linked_resource (Union[Unset, str]): Path of the resource that owns this variable, when is_linked
        is_refreshed (Union[Unset, bool]):
        expires_at (Union[Unset, datetime.datetime]):
        value_valid_until (Union[Unset, None, datetime.datetime]):
        labels (Union[Unset, List[str]]):
        inherited_labels (Union[Unset, List[str]]): Labels inherited from the parent folder, computed at read time.
            Read-only — edit them on the folder.
        ws_specific (Union[Unset, bool]):
        edited_at (Union[Unset, datetime.datetime]):
        edited_by (Union[Unset, str]):
        draft_only (Union[Unset, bool]): True when this row is a per-user draft with no deployed
            variable at the same path. Frontend renders a "Draft" badge.
        is_draft (Union[Unset, bool]): True when the authed user has a per-user draft at this path
            (over a deployed row or a synthesized draft-only row).
            Frontend appends a `*` to the displayed name.
    """

    workspace_id: str
    path: str
    is_secret: bool
    extra_perms: "ListVariableResponse200ItemExtraPerms"
    value: Union[Unset, str] = UNSET
    description: Union[Unset, str] = UNSET
    account: Union[Unset, int] = UNSET
    is_oauth: Union[Unset, bool] = UNSET
    is_expired: Union[Unset, bool] = UNSET
    refresh_error: Union[Unset, str] = UNSET
    is_linked: Union[Unset, bool] = UNSET
    linked_resource: Union[Unset, str] = UNSET
    is_refreshed: Union[Unset, bool] = UNSET
    expires_at: Union[Unset, datetime.datetime] = UNSET
    value_valid_until: Union[Unset, None, datetime.datetime] = UNSET
    labels: Union[Unset, List[str]] = UNSET
    inherited_labels: Union[Unset, List[str]] = UNSET
    ws_specific: Union[Unset, bool] = UNSET
    edited_at: Union[Unset, datetime.datetime] = UNSET
    edited_by: Union[Unset, str] = UNSET
    draft_only: Union[Unset, bool] = UNSET
    is_draft: Union[Unset, bool] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        workspace_id = self.workspace_id
        path = self.path
        is_secret = self.is_secret
        extra_perms = self.extra_perms.to_dict()

        value = self.value
        description = self.description
        account = self.account
        is_oauth = self.is_oauth
        is_expired = self.is_expired
        refresh_error = self.refresh_error
        is_linked = self.is_linked
        linked_resource = self.linked_resource
        is_refreshed = self.is_refreshed
        expires_at: Union[Unset, str] = UNSET
        if not isinstance(self.expires_at, Unset):
            expires_at = self.expires_at.isoformat()

        value_valid_until: Union[Unset, None, str] = UNSET
        if not isinstance(self.value_valid_until, Unset):
            value_valid_until = self.value_valid_until.isoformat() if self.value_valid_until else None

        labels: Union[Unset, List[str]] = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels

        inherited_labels: Union[Unset, List[str]] = UNSET
        if not isinstance(self.inherited_labels, Unset):
            inherited_labels = self.inherited_labels

        ws_specific = self.ws_specific
        edited_at: Union[Unset, str] = UNSET
        if not isinstance(self.edited_at, Unset):
            edited_at = self.edited_at.isoformat()

        edited_by = self.edited_by
        draft_only = self.draft_only
        is_draft = self.is_draft

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workspace_id": workspace_id,
                "path": path,
                "is_secret": is_secret,
                "extra_perms": extra_perms,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value
        if description is not UNSET:
            field_dict["description"] = description
        if account is not UNSET:
            field_dict["account"] = account
        if is_oauth is not UNSET:
            field_dict["is_oauth"] = is_oauth
        if is_expired is not UNSET:
            field_dict["is_expired"] = is_expired
        if refresh_error is not UNSET:
            field_dict["refresh_error"] = refresh_error
        if is_linked is not UNSET:
            field_dict["is_linked"] = is_linked
        if linked_resource is not UNSET:
            field_dict["linked_resource"] = linked_resource
        if is_refreshed is not UNSET:
            field_dict["is_refreshed"] = is_refreshed
        if expires_at is not UNSET:
            field_dict["expires_at"] = expires_at
        if value_valid_until is not UNSET:
            field_dict["value_valid_until"] = value_valid_until
        if labels is not UNSET:
            field_dict["labels"] = labels
        if inherited_labels is not UNSET:
            field_dict["inherited_labels"] = inherited_labels
        if ws_specific is not UNSET:
            field_dict["ws_specific"] = ws_specific
        if edited_at is not UNSET:
            field_dict["edited_at"] = edited_at
        if edited_by is not UNSET:
            field_dict["edited_by"] = edited_by
        if draft_only is not UNSET:
            field_dict["draft_only"] = draft_only
        if is_draft is not UNSET:
            field_dict["is_draft"] = is_draft

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        from ..models.list_variable_response_200_item_extra_perms import ListVariableResponse200ItemExtraPerms

        d = src_dict.copy()
        workspace_id = d.pop("workspace_id")

        path = d.pop("path")

        is_secret = d.pop("is_secret")

        extra_perms = ListVariableResponse200ItemExtraPerms.from_dict(d.pop("extra_perms"))

        value = d.pop("value", UNSET)

        description = d.pop("description", UNSET)

        account = d.pop("account", UNSET)

        is_oauth = d.pop("is_oauth", UNSET)

        is_expired = d.pop("is_expired", UNSET)

        refresh_error = d.pop("refresh_error", UNSET)

        is_linked = d.pop("is_linked", UNSET)

        linked_resource = d.pop("linked_resource", UNSET)

        is_refreshed = d.pop("is_refreshed", UNSET)

        _expires_at = d.pop("expires_at", UNSET)
        expires_at: Union[Unset, datetime.datetime]
        if isinstance(_expires_at, Unset):
            expires_at = UNSET
        else:
            expires_at = isoparse(_expires_at)

        _value_valid_until = d.pop("value_valid_until", UNSET)
        value_valid_until: Union[Unset, None, datetime.datetime]
        if _value_valid_until is None:
            value_valid_until = None
        elif isinstance(_value_valid_until, Unset):
            value_valid_until = UNSET
        else:
            value_valid_until = isoparse(_value_valid_until)

        labels = cast(List[str], d.pop("labels", UNSET))

        inherited_labels = cast(List[str], d.pop("inherited_labels", UNSET))

        ws_specific = d.pop("ws_specific", UNSET)

        _edited_at = d.pop("edited_at", UNSET)
        edited_at: Union[Unset, datetime.datetime]
        if isinstance(_edited_at, Unset):
            edited_at = UNSET
        else:
            edited_at = isoparse(_edited_at)

        edited_by = d.pop("edited_by", UNSET)

        draft_only = d.pop("draft_only", UNSET)

        is_draft = d.pop("is_draft", UNSET)

        list_variable_response_200_item = cls(
            workspace_id=workspace_id,
            path=path,
            is_secret=is_secret,
            extra_perms=extra_perms,
            value=value,
            description=description,
            account=account,
            is_oauth=is_oauth,
            is_expired=is_expired,
            refresh_error=refresh_error,
            is_linked=is_linked,
            linked_resource=linked_resource,
            is_refreshed=is_refreshed,
            expires_at=expires_at,
            value_valid_until=value_valid_until,
            labels=labels,
            inherited_labels=inherited_labels,
            ws_specific=ws_specific,
            edited_at=edited_at,
            edited_by=edited_by,
            draft_only=draft_only,
            is_draft=is_draft,
        )

        list_variable_response_200_item.additional_properties = d
        return list_variable_response_200_item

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
