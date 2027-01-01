"""The `ovok.patient_billing` namespace: patients' insurance, plans, billing accounts and invoices."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ovok_sdk.http.client import HttpClient
from ovok_sdk.http.request import HttpRequest, RequestOptions
from ovok_sdk.http.url import path_segment, to_search_query
from ovok_sdk.paging import Page, cursor_pages

JsonObject = Mapping[str, Any]
PATIENT_BILLING_PATH = "v1/patient-billing"


def _patient_path(patient_id: str, collection: str) -> str:
    return f"patients/{path_segment(patient_id)}/{collection}"


def _coverage_path(coverage_id: str) -> str:
    return f"coverages/{path_segment(coverage_id)}"


class PatientBillingInsurersResource:
    """Insurers a coverage may name; access it as `ovok.patient_billing.insurers`.

    Args:
        billing: The HTTP client scoped to the patient billing routes.
    """

    def __init__(self, billing: HttpClient) -> None:
        self._billing = billing

    def list(self, params: JsonObject | None = None, *, options: RequestOptions | None = None) -> list[Any]:
        """Find insurers.

        Args:
            params: Optional `country` (`DE`), `kind` (`statutory` or `private`) and `query` text.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The insurers.
        """
        return self._billing.get(f"insurers{to_search_query(params or {})}", options=options)["items"]


class PatientBillingCoveragesResource:
    """Patients' health insurance; access it as `ovok.patient_billing.coverages`.

    Args:
        billing: The HTTP client scoped to the patient billing routes.
    """

    def __init__(self, billing: HttpClient) -> None:
        self._billing = billing

    def list(self, patient_id: str, *, options: RequestOptions | None = None) -> list[Any]:
        """List a patient's coverages.

        Args:
            patient_id: The Patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The coverages, in their `order`.
        """
        return self._billing.get(_patient_path(patient_id, "coverages"), options=options)["items"]

    def create(self, patient_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Add a coverage to a patient.

        Args:
            patient_id: The Patient's ID.
            body: The coverage: its `kind` (`statutory`, `private` or `self-pay`) and the insurer
                and member number that kind needs.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The coverage.
        """
        return self._billing.post(_patient_path(patient_id, "coverages"), body, options=options)

    def update(
        self,
        coverage_id: str,
        changes: JsonObject,
        *,
        if_version: str | None = None,
        options: RequestOptions | None = None,
    ) -> Any:
        """Change a coverage.

        Args:
            coverage_id: The coverage ID.
            changes: The fields to change.
            if_version: The `version` you read; a coverage changed since is refused with `OvokConflictError`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The coverage after the change.
        """
        condition = {} if if_version is None else {"If-Match": f'W/"{if_version}"'}
        request = HttpRequest("PATCH", _coverage_path(coverage_id), changes, condition)
        return self._billing.send(request, options=options)

    def remove(self, coverage_id: str, *, options: RequestOptions | None = None) -> None:
        """Remove a coverage.

        Args:
            coverage_id: The coverage ID.
            options: Per-request options; `timeout` overrides the client's.
        """
        self._billing.delete(_coverage_path(coverage_id), options=options)


class PatientBillingPlansResource:
    """The plan each patient pays for; access it as `ovok.patient_billing.plans`.

    Args:
        billing: The HTTP client scoped to the patient billing routes.
    """

    def __init__(self, billing: HttpClient) -> None:
        self._billing = billing

    def retrieve(self, patient_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read a patient's plan.

        Args:
            patient_id: The Patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The plan.
        """
        return self._billing.get(_patient_path(patient_id, "plan"), options=options)

    def set(self, patient_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any | None:
        """Set or end a patient's plan.

        Args:
            patient_id: The Patient's ID.
            body: `plan` (a coding, or None to end it) and an optional `period`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The plan, or None when `plan` was None.
        """
        return self._billing.put(_patient_path(patient_id, "plan"), body, options=options)


class PatientBillingAccountsResource:
    """Patients' billing accounts; access it as `ovok.patient_billing.accounts`.

    Args:
        billing: The HTTP client scoped to the patient billing routes.
    """

    def __init__(self, billing: HttpClient) -> None:
        self._billing = billing

    def list(self, patient_id: str, *, options: RequestOptions | None = None) -> list[Any]:
        """List a patient's billing accounts.

        Args:
            patient_id: The Patient's ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The accounts.
        """
        return self._billing.get(_patient_path(patient_id, "accounts"), options=options)["items"]

    def retrieve(self, account_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one billing account.

        Args:
            account_id: The account ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The account.
        """
        return self._billing.get(f"accounts/{path_segment(account_id)}", options=options)


class PatientBillingInvoicesResource:
    """Patients' invoices; access it as `ovok.patient_billing.invoices`.

    Args:
        billing: The HTTP client scoped to the patient billing routes.
    """

    def __init__(self, billing: HttpClient) -> None:
        self._billing = billing

    def list(
        self,
        patient_id: str,
        params: JsonObject | None = None,
        *,
        options: RequestOptions | None = None,
    ) -> Page[Any]:
        """List a patient's invoices.

        Args:
            patient_id: The Patient's ID.
            params: Optional `limit` per page.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            A page of invoices that loads later pages on demand.
        """
        path = _patient_path(patient_id, "invoices")
        query = dict(params or {})
        return cursor_pages(
            lambda cursor: self._billing.get(f"{path}{to_search_query({**query, 'cursor': cursor})}", options=options)
        )

    def retrieve(self, invoice_id: str, *, options: RequestOptions | None = None) -> Any:
        """Read one invoice.

        Args:
            invoice_id: The invoice ID.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The invoice.
        """
        return self._billing.get(f"invoices/{path_segment(invoice_id)}", options=options)

    def record(self, patient_id: str, body: JsonObject, *, options: RequestOptions | None = None) -> Any:
        """Record an invoice issued elsewhere; the same `identifier` again answers the same invoice.

        Args:
            patient_id: The Patient's ID.
            body: `identifier`, `status`, `issuedAt`, `lines` and optional `total` and `cancelledReason`.
            options: Per-request options; `timeout` overrides the client's.

        Returns:
            The invoice.
        """
        path = _patient_path(patient_id, "invoices")
        return self._billing.send(HttpRequest("POST", path, body, idempotent=True), options=options)


class PatientBillingResource:
    """Patients' health insurance, plans, billing accounts and invoices.

    Created by `Ovok`; access it as `ovok.patient_billing`.
    """

    def __init__(self, http: HttpClient) -> None:
        billing = http.under(PATIENT_BILLING_PATH)
        self.insurers = PatientBillingInsurersResource(billing)
        self.coverages = PatientBillingCoveragesResource(billing)
        self.plans = PatientBillingPlansResource(billing)
        self.accounts = PatientBillingAccountsResource(billing)
        self.invoices = PatientBillingInvoicesResource(billing)
