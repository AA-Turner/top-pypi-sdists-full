from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.runtime import Runtime
from ..models.site_blueprint_status import SiteBlueprintStatus
from ..models.stack_type import StackType
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBlueprint")


@_attrs_define
class SiteBlueprint:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        name (str):  Example: Standard PBN site.
        notes (str): The customer's own note, so they can tell their templates apart.
        status (SiteBlueprintStatus): Where a capture got to. `ready` means the backup behind the blueprint is
            restorable, not merely that the row was written — a backup that ended "on host only" (no object storage
            configured) cannot be restored onto a *different* site and does not make a blueprint ready. A failed capture is
            kept rather than deleted so the customer can see that it failed and why.
        stack_type (StackType): The application stack a site runs.

            `nextcloud`, `owncloud`, `headless_cms` and `php_app` are **own-fleet only**: we install them ourselves from
            each project's own distribution, and the tuning that makes them work — PHP extensions through CloudLinux's
            selector, a per-account ini, LVE caps, a crontab, a Redis ACL user — has no equivalent on a resold package. A
            site on one of those stacks whose placement is not our fleet is refused rather than provisioned as an empty
            account.

            `php_app` and `one_click` are the two halves of "application hosting" and are not interchangeable. `one_click`
            installs from a resold platform's own catalogue and can only be built on a resold deploy target; `php_app`
            installs from the application project's own release onto the Zinn® fleet, tuned per application, and can only be
            built there. The applications each offers are read from different endpoints — `/v1/hosting/applications` for the
            first, `/v1/hosting/fleet-applications` for the second.
        runtime (Runtime): The runtime the web server serves the site with. `node`, `python` and `ruby` are long-lived
            application processes the web server itself runs; `dotnet` is one the platform supervises and the web server
            proxies to.
        product_line (str): The line the source site was on. **Advisory** — shown so a customer can tell a PBN template
            from a mainstream one — and deliberately NOT part of the compatibility guard: moving a site between your own
            lines is legitimate.
        source_domain (str): The domain of the site this was captured from, kept after that site is gone.
        source_site_id (None | UUID): The site it came from, or null once that site has been deleted.
        has_screenshot (bool): Whether a picture exists. ⛔ Deliberately a boolean and not a URL: minting a presigned URL
            is a round trip to object storage, and doing it per row on a list endpoint would put an external call on the
            busiest read of the feature. Ask `getSiteBlueprintScreenshot` for the tiles you actually render.
        deployable (bool): Whether a site can be built from this **today**. Three conditions, not one: the capture
            finished, a backup is linked, and that backup is still restorable. A `ready` blueprint whose archive has gone is
            not deployable, and offering a button for it would fail an hour into a provisioning run.
        deployment_count (int): How many sites have been built from this blueprint.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        message (str | Unset): Why a capture failed, in human English. Empty otherwise. Rendered to the customer
            verbatim.
        can_start_site (bool | Unset): Whether a **new** site can start from this blueprint. False while it is not
            `deployable`, and for an app that can only go back onto the site it came from. Creating a site from such a
            blueprint answers 422 `app_copy_unavailable`.
    """

    id: UUID
    name: str
    notes: str
    status: SiteBlueprintStatus
    stack_type: StackType
    runtime: Runtime
    product_line: str
    source_domain: str
    source_site_id: None | UUID
    has_screenshot: bool
    deployable: bool
    deployment_count: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    message: str | Unset = UNSET
    can_start_site: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        notes = self.notes

        status = self.status.value

        stack_type = self.stack_type.value

        runtime = self.runtime.value

        product_line = self.product_line

        source_domain = self.source_domain

        source_site_id: None | str
        if isinstance(self.source_site_id, UUID):
            source_site_id = str(self.source_site_id)
        else:
            source_site_id = self.source_site_id

        has_screenshot = self.has_screenshot

        deployable = self.deployable

        deployment_count = self.deployment_count

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        message = self.message

        can_start_site = self.can_start_site

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "notes": notes,
                "status": status,
                "stack_type": stack_type,
                "runtime": runtime,
                "product_line": product_line,
                "source_domain": source_domain,
                "source_site_id": source_site_id,
                "has_screenshot": has_screenshot,
                "deployable": deployable,
                "deployment_count": deployment_count,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if message is not UNSET:
            field_dict["message"] = message
        if can_start_site is not UNSET:
            field_dict["can_start_site"] = can_start_site

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        notes = d.pop("notes")

        status = SiteBlueprintStatus(d.pop("status"))

        stack_type = StackType(d.pop("stack_type"))

        runtime = Runtime(d.pop("runtime"))

        product_line = d.pop("product_line")

        source_domain = d.pop("source_domain")

        def _parse_source_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                source_site_id_type_0 = UUID(data)

                return source_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        source_site_id = _parse_source_site_id(d.pop("source_site_id"))

        has_screenshot = d.pop("has_screenshot")

        deployable = d.pop("deployable")

        deployment_count = d.pop("deployment_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        message = d.pop("message", UNSET)

        can_start_site = d.pop("can_start_site", UNSET)

        site_blueprint = cls(
            id=id,
            name=name,
            notes=notes,
            status=status,
            stack_type=stack_type,
            runtime=runtime,
            product_line=product_line,
            source_domain=source_domain,
            source_site_id=source_site_id,
            has_screenshot=has_screenshot,
            deployable=deployable,
            deployment_count=deployment_count,
            created_at=created_at,
            updated_at=updated_at,
            message=message,
            can_start_site=can_start_site,
        )

        site_blueprint.additional_properties = d
        return site_blueprint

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
