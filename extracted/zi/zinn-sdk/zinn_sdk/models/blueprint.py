from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.blueprint_status import BlueprintStatus
from ..models.runtime import Runtime
from ..models.stack_type import StackType
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.blueprint_spec import BlueprintSpec


T = TypeVar("T", bound="Blueprint")


@_attrs_define
class Blueprint:
    """One **version** of a stack template. `(key, version)` is unique, and a published version is immutable — an edit
    publishes the next version instead (#1959).

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            key (str):
            version (int):
            product_line (str):
            name (str):
            stack_type (StackType): The application stack a site runs (docs/04 §1).

                `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only** (docs/139, docs/564): we install
                them ourselves from each project's own distribution, and the tuning that makes them work — PHP extensions
                through CloudLinux's selector, a per-account ini, LVE caps, a crontab, a Redis ACL user — has no equivalent on a
                resold package. A site on one of those stacks whose placement is not our fleet is refused rather than
                provisioned as an empty account.

                `php_app` and `one_click` are the two halves of "application hosting" and are not interchangeable. `one_click`
                installs from a resold platform's own catalogue and can only be built on a resold deploy target; `php_app`
                installs from the application project's own release onto the Zinn® fleet, tuned per application, and can only be
                built there. The applications each offers are read from different endpoints — `/v1/hosting/applications` for the
                first, `/v1/hosting/fleet-applications` for the second.
            runtime (Runtime): The runtime the web server serves the site with. `node`, `python` and `ruby` are long-lived
                application processes the web server itself runs (docs/715); `dotnet` is one the platform supervises and the web
                server proxies to (docs/681 §6b).
            status (BlueprintStatus):
            spec (BlueprintSpec): The declarative provisioning spec. `plugins.must_use` is the list the deploy layer
                installs; `resources`, `disk_mb` and `admin_user` are read by the driver.
            web_server (str | Unset):
            created_at (datetime.datetime | Unset):
            updated_at (datetime.datetime | Unset):
    """

    id: UUID
    key: str
    version: int
    product_line: str
    name: str
    stack_type: StackType
    runtime: Runtime
    status: BlueprintStatus
    spec: BlueprintSpec
    web_server: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        key = self.key

        version = self.version

        product_line = self.product_line

        name = self.name

        stack_type = self.stack_type.value

        runtime = self.runtime.value

        status = self.status.value

        spec = self.spec.to_dict()

        web_server = self.web_server

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "key": key,
                "version": version,
                "product_line": product_line,
                "name": name,
                "stack_type": stack_type,
                "runtime": runtime,
                "status": status,
                "spec": spec,
            }
        )
        if web_server is not UNSET:
            field_dict["web_server"] = web_server
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.blueprint_spec import BlueprintSpec  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        key = d.pop("key")

        version = d.pop("version")

        product_line = d.pop("product_line")

        name = d.pop("name")

        stack_type = StackType(d.pop("stack_type"))

        runtime = Runtime(d.pop("runtime"))

        status = BlueprintStatus(d.pop("status"))

        spec = BlueprintSpec.from_dict(d.pop("spec"))

        web_server = d.pop("web_server", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        blueprint = cls(
            id=id,
            key=key,
            version=version,
            product_line=product_line,
            name=name,
            stack_type=stack_type,
            runtime=runtime,
            status=status,
            spec=spec,
            web_server=web_server,
            created_at=created_at,
            updated_at=updated_at,
        )

        blueprint.additional_properties = d
        return blueprint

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
