from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

from ..models.bulk_installed_plugins_request_operation import BulkInstalledPluginsRequestOperation
from ..models.bulk_selector import BulkSelector
from ..types import UNSET, Unset

T = TypeVar("T", bound="BulkInstalledPluginsRequest")


@_attrs_define
class BulkInstalledPluginsRequest:
    """Which sites to read. The selector fields are the same three `previewBulkJob` takes, so the survey and the job that
    follows it resolve the identical set.

        Attributes:
            operation (BulkInstalledPluginsRequestOperation): ⛔ Only the operations that act on something already installed.
                Anything else is a `422` — there is nothing to list, and the directory search is the right tool.
            selector (BulkSelector): Which sites a job targets.

                ⛔ There is no `all`. A job belongs to exactly one organization and `all` would span every tenant on the
                platform; the fleet-wide act is a staff operation and stays on `startPluginRollout`. `product_line`, `org` and
                `group` are resolved **server-side**, which is the honest way to say "everything matching" — a client-side
                "select all" can only ever mean the rows it has loaded.

                ⭐ `group` is a customer's own segment of their network (`/v1/site-groups`), and it is the selector a footprint-
                free operator actually thinks in: at PBN scale nobody acts on *a site*, they act on a segment. Resolving it here
                rather than in the client is what makes a group of any size actionable — a caller that had to enumerate the
                membership first is bounded by `listSiteGroupSites`' own page cap, and would silently cover a prefix of a large
                group.

                ⭐ `filter` is *"select all N sites matching this list filter"*: `selector_value` is the `GET /v1/sites` query
                string (`status`, `product_line`, `group`, `server`, `search`, `org_id`; anything else, such as `ordering` or a
                cursor, is dropped). It is resolved server-side by the very function the list uses, so the job acts on the set
                the screen counted. A canonical filter longer than 200 characters is refused, never truncated — a truncated
                search is a different set of sites. Example: sites.
            selector_value (str | Unset): The product line, for `selector: product_line`.
            site_ids (list[UUID] | Unset):
            sample (int | Unset): How many sites to read. A **latency** bound on an interactive read, not a capacity plan:
                the response reports what it did not reach, and the bulk job that follows covers the whole selection. Default:
                25.
    """

    operation: BulkInstalledPluginsRequestOperation
    selector: BulkSelector
    selector_value: str | Unset = UNSET
    site_ids: list[UUID] | Unset = UNSET
    sample: int | Unset = 25

    def to_dict(self) -> dict[str, Any]:
        operation = self.operation.value

        selector = self.selector.value

        selector_value = self.selector_value

        site_ids: list[str] | Unset = UNSET
        if not isinstance(self.site_ids, Unset):
            site_ids = []
            for site_ids_item_data in self.site_ids:
                site_ids_item = str(site_ids_item_data)
                site_ids.append(site_ids_item)

        sample = self.sample

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "operation": operation,
                "selector": selector,
            }
        )
        if selector_value is not UNSET:
            field_dict["selector_value"] = selector_value
        if site_ids is not UNSET:
            field_dict["site_ids"] = site_ids
        if sample is not UNSET:
            field_dict["sample"] = sample

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        operation = BulkInstalledPluginsRequestOperation(d.pop("operation"))

        selector = BulkSelector(d.pop("selector"))

        selector_value = d.pop("selector_value", UNSET)

        _site_ids = d.pop("site_ids", UNSET)
        site_ids: list[UUID] | Unset = UNSET
        if _site_ids is not UNSET:
            site_ids = []
            for site_ids_item_data in _site_ids:
                site_ids_item = UUID(site_ids_item_data)

                site_ids.append(site_ids_item)

        sample = d.pop("sample", UNSET)

        bulk_installed_plugins_request = cls(
            operation=operation,
            selector=selector,
            selector_value=selector_value,
            site_ids=site_ids,
            sample=sample,
        )

        return bulk_installed_plugins_request
