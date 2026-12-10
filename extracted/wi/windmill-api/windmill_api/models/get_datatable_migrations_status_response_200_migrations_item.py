from typing import Any, Dict, List, Type, TypeVar, Union, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.get_datatable_migrations_status_response_200_migrations_item_status import (
    GetDatatableMigrationsStatusResponse200MigrationsItemStatus,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="GetDatatableMigrationsStatusResponse200MigrationsItem")


@_attrs_define
class GetDatatableMigrationsStatusResponse200MigrationsItem:
    """
    Attributes:
        timestamp (int):
        name (str):
        code_up (str):
        status (GetDatatableMigrationsStatusResponse200MigrationsItemStatus):
        modified_since_run (bool): ran, and its up SQL has been rewritten since, so this data table ran an earlier
            version of it
        code_down (Union[Unset, str]):
        schemas (Union[Unset, List[str]]): the schemas its `-- schemas` annotation declares; absent when it applies to
            the whole database
        blocked_by (Union[Unset, int]): when not run, the earliest pending migration that must be applied first; when
            run, the latest applied migration that must be rolled back first
    """

    timestamp: int
    name: str
    code_up: str
    status: GetDatatableMigrationsStatusResponse200MigrationsItemStatus
    modified_since_run: bool
    code_down: Union[Unset, str] = UNSET
    schemas: Union[Unset, List[str]] = UNSET
    blocked_by: Union[Unset, int] = UNSET
    additional_properties: Dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        timestamp = self.timestamp
        name = self.name
        code_up = self.code_up
        status = self.status.value

        modified_since_run = self.modified_since_run
        code_down = self.code_down
        schemas: Union[Unset, List[str]] = UNSET
        if not isinstance(self.schemas, Unset):
            schemas = self.schemas

        blocked_by = self.blocked_by

        field_dict: Dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "timestamp": timestamp,
                "name": name,
                "code_up": code_up,
                "status": status,
                "modified_since_run": modified_since_run,
            }
        )
        if code_down is not UNSET:
            field_dict["code_down"] = code_down
        if schemas is not UNSET:
            field_dict["schemas"] = schemas
        if blocked_by is not UNSET:
            field_dict["blocked_by"] = blocked_by

        return field_dict

    @classmethod
    def from_dict(cls: Type[T], src_dict: Dict[str, Any]) -> T:
        d = src_dict.copy()
        timestamp = d.pop("timestamp")

        name = d.pop("name")

        code_up = d.pop("code_up")

        status = GetDatatableMigrationsStatusResponse200MigrationsItemStatus(d.pop("status"))

        modified_since_run = d.pop("modified_since_run")

        code_down = d.pop("code_down", UNSET)

        schemas = cast(List[str], d.pop("schemas", UNSET))

        blocked_by = d.pop("blocked_by", UNSET)

        get_datatable_migrations_status_response_200_migrations_item = cls(
            timestamp=timestamp,
            name=name,
            code_up=code_up,
            status=status,
            modified_since_run=modified_since_run,
            code_down=code_down,
            schemas=schemas,
            blocked_by=blocked_by,
        )

        get_datatable_migrations_status_response_200_migrations_item.additional_properties = d
        return get_datatable_migrations_status_response_200_migrations_item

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
