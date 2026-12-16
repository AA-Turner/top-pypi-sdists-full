import datetime
import io
import json
import time
import uuid
from datetime import date
from typing import Any, Optional, Literal
from urllib.parse import quote

import requests

import pandas as pd


class ValidationError(ValueError):
    pass


class OperationsAPIError(requests.HTTPError):
    """A refused ops API call, with the API's reason.

    ``status_code`` is the HTTP status: 403 not allowed, 404 no such asset or org, 409 something changed since
    you read it, 422 a value or rule failed. ``detail`` is what the API said: a message, or for a 409 the current
    values, or for a settings 422 the issues.
    """

    def __init__(self, response: requests.Response):
        self.status_code = response.status_code
        try:
            self.detail = response.json().get("detail")
        except ValueError:
            self.detail = response.text
        super().__init__(f"{self.status_code}: {self.detail}", response=response)


def _checked(response: requests.Response) -> Any:
    if not response.ok:
        raise OperationsAPIError(response)
    return response.json()


def _asset_path(asset: str | int) -> str:
    """``asset`` (a name or an id) as a path segment: a name can hold spaces and other characters a URL can't."""
    return quote(str(asset), safe="")


class Operations(object):
    def __init__(self, client):
        self.client = client

    def get(self, route, params=None):
        response = self.client.get(f"operations/{route}", params=params)
        response.raise_for_status()
        return response.text


    def post(self, route, json):
        return self.client.post(f"operations/{route}", json=json)

    def request_da_rerun(
        self,
        asset_name: str,
        operating_day: date,
        idempotency_key: Optional[str] = None,
    ) -> dict[str, Any]:
        """Request a DA solve with current effective overrides.

        This operation requires an internal Tyba account. Retain the idempotency
        key across HTTP retries. The worker retains the original forecast vintage.
        The API rejects requests at or after the DA market close.
        ERCOT and CAISO submit the new active bid. MISO activates without submission.
        """
        response = self.post("internal_api/da/reruns", json={
            "asset_name": asset_name,
            "operating_day": operating_day.isoformat(),
            "idempotency_key": idempotency_key or str(uuid.uuid4()),
        })
        response.raise_for_status()
        return response.json()

    def get_da_rerun(self, asset_name: str, request_id: int) -> dict[str, Any]:
        """Read a DA rerun request and its result bid ID.

        ERCOT and CAISO success confirms submission to the market scheduler, not vendor acceptance.
        MISO success confirms activation only, with submission_status="not_supported".
        """
        return json.loads(self.get(
            f"internal_api/da/reruns/{request_id}", params={"asset_name": asset_name}
        ))

    def wait_for_da_rerun(
        self,
        asset_name: str,
        request_id: int,
        timeout_seconds: float = 900,
        poll_interval_seconds: float = 5,
    ) -> dict[str, Any]:
        """Wait for a terminal request status: succeeded, failed, or expired.

        A TimeoutError stops the wait. It does not cancel execution.
        """
        if timeout_seconds <= 0 or poll_interval_seconds <= 0:
            raise ValueError("Timeout and poll interval must be positive")
        deadline = time.monotonic() + timeout_seconds
        while True:
            result = self.get_da_rerun(asset_name, request_id)
            if result["status"] in {"succeeded", "failed", "expired"}:
                return result
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"DA rerun {request_id} did not finish before the wait timeout")
            time.sleep(min(poll_interval_seconds, remaining))

    def performance_report(
            self,
            start_date: date,
            end_date: date,
            asset_name: str | None,
            display_name: str | None = None,
            intervals_per_hour: int | Literal["dispatch"] = "dispatch"
    ):
        """
        intervals_per_hour: Output granularity for the whole report (operating plan,
        telemetry, prices, and revenue). Defaults to "dispatch" — the asset's own
        dispatch interval (1 hour for CAISO, 15 minutes for ERCOT) — matching this
        client's behavior from before the API's own default changed to the finer
        5-minute clearing interval. Pass 12 to request that clearing-interval
        granularity instead, or an explicit int to pin a specific value.
        """
        if not (asset_name or display_name):
            raise ValidationError("Must provide either 'asset_name' or 'display_name'.")

        params: dict[str, Any] = {
            "start_date": start_date,
            "end_date": end_date,
            "intervals_per_hour": intervals_per_hour,
        }

        if asset_name:
            params["asset_name"] = asset_name
        else:
            params["asset_display_name"] = display_name

        return self.get("internal_api/performance_report", params=params)

    def da_snapshot(
            self,
            start_date: date,
            end_date: date,
            asset_name: str | None,
            display_name: str | None = None
    ):
        if not (asset_name or display_name):
            raise ValidationError("Must provide either 'asset_name' or 'display_name'.")
        params: dict[str, Any] = {
            "start_date": start_date,
            "end_date": end_date,
        }
        if asset_name:
            params["asset_name"] = asset_name
        else:
            params["asset_display_name"] = display_name


        return self.get(
            "internal_api/da_snapshot",
            params=params,
        )

    def telemetry(
            self,
            start_date: date,
            end_date: date,
            asset_name: str | None,
            interval_mins: int,
            metrics: list[str],
            solar_asset_telemetry: bool = False,
            display_name: str | None = None
    ):
        if not (asset_name or display_name):
            raise ValidationError("Must provide either 'asset_name' or 'display_name'.")
        params: dict[str, Any] = {
                "start_date": start_date,
                "end_date": end_date,
                "interval_mins": interval_mins,
                "metrics": metrics,
                "solar_asset_telemetry": solar_asset_telemetry,
            }
        if asset_name:
            params["asset_name"] = asset_name
        else:
            params["asset_display_name"] = display_name

        return self.get(
                "internal_api/telemetry",
                params=params,
            )

    def asset_details(
            self,
            asset_name: str | None,
            date: Optional[datetime.date] = None,
            display_name: str | None = None
    ):
        if not (asset_name or display_name):
            raise ValidationError("Must provide either 'asset_name' or 'display_name'.")
        params: dict[str, Any] = {}
        if asset_name:
            params["asset_name"] = asset_name
        else:
            params["asset_display_name"] = display_name

        if date is not None:
            params["date"] = date
        return self.get("internal_api/asset_details", params=params)

    def assets(
            self,
            org_id: Optional[str] = None,
            include_disabled: bool = False,
    ):
        params: dict[str, Any] = {"include_disabled": str(include_disabled).lower()}
        # Sent as organization_id: the webapp sets org_id to the caller's own org on every request.
        if org_id:
            params["organization_id"] = org_id
        return self.get("internal_api/assets", params=params)

    def asset(self, asset: str | int) -> dict[str, Any]:
        """One asset's document: every field, keyed as ``edit_asset`` takes them. Requires a Tyba-internal token.

        ``asset`` is the asset's name or its id. The document has ``asset_id``, ``name``, ``display_name``,
        ``org_id``, ``iso`` and more at the top level, and nested sections such as ``battery``, ``operations``,
        ``warranty``, ``pv``, ``qse`` and ``ancillary`` (each market's ``offer_cap_mw`` and ``offer_cap_share``).
        Fields the API adds later appear here without a client release.
        """
        return _checked(self.client.get(f"operations/internal_api/assets/{_asset_path(asset)}"))

    def asset_documents(
            self,
            asset_names: list[str] | None = None,
            asset_ids: list[int] | None = None,
            organization_id: str | None = None,
            include_disabled: bool = False,
            limit: int | None = None,
            offset: int = 0,
    ) -> list[dict[str, Any]]:
        """Many assets' documents, by id. Requires a Tyba-internal token.

        ``asset_names`` or ``asset_ids`` pick exact assets, disabled ones included; give one or neither. Without
        them: every asset, of ``organization_id`` if given, and disabled ones only with ``include_disabled``.
        ``limit`` and ``offset`` page through the list.
        """
        if asset_names is not None and asset_ids is not None:
            raise ValidationError("Provide 'asset_names' or 'asset_ids', not both.")
        params: dict[str, Any] = {"include_disabled": str(include_disabled).lower(), "offset": offset}
        if asset_names is not None:
            params["asset_names"] = ",".join(asset_names)
        if asset_ids is not None:
            params["asset_ids"] = ",".join(str(asset_id) for asset_id in asset_ids)
        if organization_id is not None:
            params["organization_id"] = organization_id
        if limit is not None:
            params["limit"] = limit
        return _checked(self.client.get("operations/internal_api/assets", params=params))

    def edit_asset(
            self,
            asset: str | int,
            changes: dict[str, Any],
            expected: dict[str, Any],
            reason: str,
            dry_run: bool = False,
    ) -> dict[str, Any]:
        """Change some of one asset's fields, all or none. Requires a Tyba-internal token that isn't read-only.

        ``changes`` and ``expected`` are partial documents, as ``asset`` returns them: the new values, and the
        values you read for the same fields. A field that changed since you read it refuses the whole edit with a
        409, whose ``detail["current"]`` has the documents as they are now. ``reason`` is required and is recorded
        with your email in the asset's change history. With ``dry_run``, every check runs and nothing is saved.

        Returns ``diffs`` (each field's ``before`` and ``after``) and ``dry_run``. Raises ``OperationsAPIError``.

        Example::

            ops.edit_asset(
                "Alvin (Defunct)",
                changes={"ancillary": {"reserves": {"offer_cap_mw": 40}}},
                expected={"ancillary": {"reserves": {"offer_cap_mw": 50}}},
                reason="Registration changed",
                dry_run=True,
            )
        """
        body = {"changes": changes, "expected": expected, "reason": reason, "dry_run": dry_run}
        return _checked(self.client.post(f"operations/internal_api/assets/{_asset_path(asset)}", json=body))

    def edit_assets(
            self,
            edits: list[dict[str, Any]],
            reason: str,
            dry_run: bool = False,
            confirm_many_assets: bool = False,
    ) -> dict[str, Any]:
        """Edit many assets under one reason, all or none. Requires a Tyba-internal token that isn't read-only.

        Each edit is ``{"asset": <name or id>, "changes": {...}, "expected": {...}}``, as for ``edit_asset``. Run it
        with ``dry_run`` first: the result's ``needs_confirm`` says whether the edit touches enough assets (over 50)
        to need ``confirm_many_assets`` when you save it.
        """
        body = {"edits": edits, "reason": reason, "dry_run": dry_run, "confirm_many_assets": confirm_many_assets}
        return _checked(self.client.post("operations/internal_api/assets/batch", json=body))

    def create_unit(self, unit: dict[str, Any], reason: str, dry_run: bool = False) -> dict[str, Any]:
        """Create a shadow unit and its 1 or 2 assets, all or none. Requires a Tyba-internal token that isn't
        read-only.

        ``unit`` has ``org_id``, ``unit_name`` (optional for one asset), ``cluster_tier`` (``silver`` by default) and
        ``members``. Each member has ``name``, ``display_name``, ``type`` (``BESS`` or ``PV``), ``iso``,
        ``node_name``, ``ancillary_node_name``, and its sections (``battery``, ``pv``, ``warranty``, ``qse``,
        ``ancillary``) with the same keys an edit takes. ``reason`` is recorded with your email in the history.
        Run with ``dry_run`` first: it runs every check and the whole setup, then rolls it back.

        Returns ``dry_run``, ``unit_id``, ``unit_name`` and ``members``. Raises ``OperationsAPIError``.

        Example::

            ops.create_unit(
                {
                    "org_id": "<org uuid>",
                    "members": [{
                        "name": "TYBA_demo_bess",
                        "display_name": "Demo BESS",
                        "type": "BESS",
                        "iso": "ERCOT",
                        "node_name": "HB_HOUSTON",
                        "ancillary_node_name": "ERCOT",
                        "battery": {"energy_mwh": 200, "charge_power_mw": 100, "discharge_power_mw": 100,
                                    "charge_efficiency": 0.92, "discharge_efficiency": 0.92},
                    }],
                },
                reason="Shadow for a new customer",
                dry_run=True,
            )
        """
        body = {**unit, "reason": reason, "dry_run": dry_run}
        return _checked(self.client.post("operations/internal_api/assets", json=body))

    def asset_settings(self, asset: str | int) -> list[dict[str, Any]]:
        """Each setting's effective value for an asset. Requires a Tyba-internal token.

        Each setting has ``key`` (like ``alerts.email_recipients``), ``value``, ``source`` (where the value comes
        from: default, dotenv, org, asset or env), and the stored ``asset_value`` and ``org_value``, each with the
        ``version`` that ``edit_asset_settings`` expects.
        """
        return _checked(self.client.get(f"operations/internal_api/assets/{_asset_path(asset)}/settings"))

    def org_settings(self, org_id: str) -> list[dict[str, Any]]:
        """Each org-level setting's effective value for an org, and ``asset_overrides``: the assets that set their
        own. Requires a Tyba-internal token."""
        return _checked(self.client.get(f"operations/internal_api/orgs/{quote(org_id, safe='')}/settings"))

    def edit_asset_settings(
            self,
            asset: str | int,
            changes: list[dict[str, Any]],
            reason: str,
            dry_run: bool = False,
            acknowledge_warnings: bool = False,
    ) -> dict[str, Any]:
        """Set or revert an asset's own settings, all or none. Requires a Tyba-internal token that isn't read-only.

        Each change is ``{"key": ..., "value": ..., "expected_version": ...}`` to set a value, or
        ``{"key": ..., "clear": True, "expected_version": ...}`` to revert to the inherited value.
        ``expected_version`` is the stored value's ``version`` from ``asset_settings``, or None when none was
        stored. A dry run returns the ``issues`` a save would hit. Warnings block a save unless
        ``acknowledge_warnings``.
        """
        return self._edit_settings(
            f"operations/internal_api/assets/{_asset_path(asset)}/settings",
            changes, reason, dry_run, acknowledge_warnings,
        )

    def edit_org_settings(
            self,
            org_id: str,
            changes: list[dict[str, Any]],
            reason: str,
            dry_run: bool = False,
            acknowledge_warnings: bool = False,
    ) -> dict[str, Any]:
        """``edit_asset_settings`` for an org's settings, which its assets inherit unless they set their own."""
        return self._edit_settings(
            f"operations/internal_api/orgs/{quote(org_id, safe='')}/settings",
            changes, reason, dry_run, acknowledge_warnings,
        )

    def _edit_settings(
            self, route: str, changes: list[dict[str, Any]], reason: str, dry_run: bool, acknowledge_warnings: bool
    ) -> dict[str, Any]:
        body = {
            "changes": changes,
            "reason": reason,
            "dry_run": dry_run,
            "acknowledge_warnings": acknowledge_warnings,
        }
        return _checked(self.client.post(route, json=body))

    def history(
            self,
            asset: str | int | None = None,
            table: str | None = None,
            field: str | None = None,
            include_services: bool = False,
            before: int | None = None,
            limit: int = 100,
    ) -> dict[str, Any]:
        """Changes to asset fields and settings, newest first, with who made each and why. Requires a
        Tyba-internal token.

        Every asset's changes, or one ``asset``'s (its name or id), including its org's settings. Changes made by
        services are left out unless ``include_services``. Returns ``changes`` and ``next_before``: pass
        ``next_before`` back as ``before`` for the next, older page; it's None on the last page. Each change's
        ``key`` is the field it changed, like ``ancillary.reserves.offer_cap_mw``.
        """
        params: dict[str, Any] = {"include_services": str(include_services).lower(), "limit": limit}
        if table is not None:
            params["table"] = table
        if field is not None:
            params["field"] = field
        if before is not None:
            params["before"] = before
        route = "internal_api/history" if asset is None else f"internal_api/assets/{_asset_path(asset)}/history"
        return _checked(self.client.get(f"operations/{route}", params=params))

    def add_iso_node(self, node: dict[str, Any], reason: str, dry_run: bool = False) -> dict[str, Any]:
        """Add a node to the ISO node registry. Requires a Tyba-internal token that isn't read-only.

        ``node`` is a node as ``registry.json`` spells it, with no ``id`` and no row ``version``: ``iso``, ``name``
        and ``history``. ``reason`` is recorded with your email. With ``dry_run``, every check runs and nothing is
        saved. Returns the node and the history rows written. Raises ``OperationsAPIError``.
        """
        body = {"node": node, "reason": reason, "dry_run": dry_run}
        return _checked(self.client.post("operations/internal_api/iso_nodes", json=body))

    def deprecate_iso_node(
            self, iso: str, name: str, deprecated_at: datetime.datetime, reason: str, dry_run: bool = False
    ) -> dict[str, Any]:
        """Deprecate a node in the ISO node registry from ``deprecated_at``: the first time its ISO has no prices for
        it. ``deprecated_at`` must have a timezone. Requires a Tyba-internal token that isn't read-only.

        ``reason`` is recorded with your email. With ``dry_run``, every check runs and nothing is saved. Returns the
        history row written. Raises ``OperationsAPIError``.
        """
        if deprecated_at.tzinfo is None:
            raise ValidationError("deprecated_at needs a timezone")
        body = {
            "iso": iso,
            "name": name,
            "deprecated_at": deprecated_at.isoformat(),
            "reason": reason,
            "dry_run": dry_run,
        }
        return _checked(self.client.post("operations/internal_api/iso_nodes/deprecations", json=body))

    def orgs(
            self,
            include_disabled: bool = False,
    ):
        """
        List all Tyba organizations. Requires a Tyba-internal (admin org) token.

        include_disabled: also return organizations whose accounts are disabled.
        Each entry has org_id, name, active, and operations_enabled.
        """
        # Sent lowercase because requests serializes Python bools as "True"/"False",
        # which the endpoint's boolean coercion rejects.
        params = {"include_disabled": str(include_disabled).lower()}
        return json.loads(self.get("internal_api/orgs", params=params))

    def pq_override_history(
            self,
            start_date: date,
            end_date: date,
            asset_name: str | None = None,
            display_name: str | None = None,
    ) -> pd.DataFrame:
        """
        Every PQ override revision entered for an ERCOT asset on operating days
        ``[start_date, end_date)``, RT and DA. Requires a Tyba-internal (admin org) token.

        One row per (revision, interval, product). Columns: ``asset_name``, ``market``
        (``ERCOT_RT`` / ``ERCOT_DA``), ``operating_day``, ``interval_start_utc``,
        ``interval_end_utc``, ``instrument`` (``energy``, ``reg_down``, ``online_reserves``),
        ``product`` (``energy``, ``reg_down``, ``reg_up``, ``reserves``, ``ecrs``,
        ``non_spin_reserves``), ``submitted_at_utc``, ``submitter``, ``is_clear``,
        ``changed_from_previous``, ``curve`` (list of ``{"quantity_mw", "price"}``), and
        ``interval_start_cpt`` / ``submitted_at_cpt`` in US/Central.

        Editors resubmit unchanged curves (the RT editor resubmits every product of an
        edited interval; a DA revision restates the whole day), so filter on
        ``changed_from_previous`` to see actual edits. A clear has an empty ``product``
        and curve; a DA clear covers the whole day and has an empty ``instrument``.
        """
        if not (asset_name or display_name):
            raise ValidationError("Must provide either 'asset_name' or 'display_name'.")
        if start_date >= end_date:
            raise ValidationError("'start_date' must be before 'end_date'.")
        params: dict[str, Any] = {"start_date": start_date, "end_date": end_date}
        if asset_name:
            params["asset_name"] = asset_name
        else:
            params["asset_display_name"] = display_name

        df = pd.read_csv(
            io.StringIO(self.get("internal_api/pq_overrides/history", params=params)),
            keep_default_na=False,
            dtype={
                "instrument": str,
                "product": str,
                "submitter": str,
                "is_clear": bool,
                "changed_from_previous": bool,
            },
        )
        df["operating_day"] = pd.to_datetime(df["operating_day"]).dt.date
        for column in ("interval_start_utc", "interval_end_utc", "submitted_at_utc"):
            df[column] = pd.to_datetime(df[column], utc=True, format="ISO8601")
        df["interval_start_cpt"] = df["interval_start_utc"].dt.tz_convert("US/Central")
        df["submitted_at_cpt"] = df["submitted_at_utc"].dt.tz_convert("US/Central")
        df["curve"] = df["curve"].map(json.loads)
        return df

    def outages(
            self,
            start: datetime.datetime,
            end: datetime.datetime,
            asset_name: str | None = None,
            display_name: str | None = None,
            asset_id: int | None = None,
            as_of: datetime.datetime | None = None,
            include_history: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Scheduled derates (ISO outages and ones entered in the Tyba app) overlapping
        ``[start, end)`` for one asset. Requires a Tyba-internal (admin org) token.

        Identify the asset by exactly one of ``asset_name``, ``display_name`` or
        ``asset_id``. ``start``, ``end`` and ``as_of`` must be timezone-aware.

        By default this returns the current version of each enabled derate. ``as_of``
        returns the versions that were current at that instant instead;
        ``include_history`` returns every version, including disabled, withdrawn and
        superseded ones, where ``superseded_by_id`` names the version that replaced
        each one. The two cannot be combined.

        Each derate is a dict with, among others: ``id``, ``begin``, ``end``,
        ``esr_status`` (``ON``/``OUT``/``ONTEST``), ``mnos``/``mxos`` (SOE limits, MWh),
        ``mxcp``/``mxdp`` (charge and discharge limits, MW), ``source`` (``external``
        for an ISO outage feed, ``user_generated`` for one entered in the app),
        ``external_identifier``, ``external_status``, ``reason``, ``enabled``,
        ``disabled_at``, ``first_seen_at``, ``last_seen_at``, ``superseded_at`` and
        ``superseded_by_id``. The rows are returned as the API sends them, so fields
        the API adds later appear here without a client release.
        """
        if sum(v is not None for v in (asset_name, display_name, asset_id)) != 1:
            raise ValidationError("Provide exactly one of 'asset_name', 'display_name' or 'asset_id'.")
        if as_of is not None and include_history:
            raise ValidationError("'as_of' and 'include_history' cannot be combined.")
        for label, value in (("start", start), ("end", end), ("as_of", as_of)):
            if value is not None and value.utcoffset() is None:
                raise ValidationError(f"'{label}' must be timezone-aware.")
        if start >= end:
            raise ValidationError("'start' must be before 'end'.")

        params: dict[str, Any] = {"start": start.isoformat(), "end": end.isoformat()}
        if asset_id is not None:
            params["asset_id"] = asset_id
        elif asset_name is not None:
            params["asset_name"] = asset_name
        else:
            params["asset_display_name"] = display_name
        if as_of is not None:
            params["as_of"] = as_of.isoformat()
        if include_history:
            params["include_history"] = "true"
        return json.loads(self.get("internal_api/outages/", params=params))

    def set_asset_overrides(
            self,
            asset_names: list[str],
            field: str,
            aggregation: Literal["global", "unset", "single_day", "single_day_hourly", "single_day_15_min", "12x24", "12x96"],
            values,
            service: Optional[str] = None,
            date: Optional[datetime.date] = None,
    ):
        assumption: dict[str, Any] = {
          "field": field,
          "data": {"aggregation": aggregation}
        }
        match aggregation:
            case "12x24" | "12x96":
                assumption["data"] |= values
            case "single_day_hourly" | "single_day_15_min":
                assumption["data"] |= {"date": date, "values": values}
            case "single_day":
                assumption["data"] |= {"date": date, "value": values}
            case "global":
                assumption["data"] |= {"value": values}
            case "unset":
                if date is not None:
                    assumption["data"] |= {"date": date}
        if service:
            assumption["service"] = service
        request_data = {"asset_names": asset_names, "assumption": assumption}

        res = self.post("internal_api/assets/override/", json=request_data)
        if res.status_code != 200:
            return {
                "status_code": res.status_code,
                "reason": res.reason,
                "message": res.text
            }
        else:
            return json.loads(res.text)



    def overrides_schema(
            self,
    ):

        return json.loads(self.get("internal_api/overrides_schema"))
