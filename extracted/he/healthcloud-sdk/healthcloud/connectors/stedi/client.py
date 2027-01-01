from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    StediCheckClaimStatusRequest,
    StediCheckCoordinationOfBenefitsRequest,
    StediCheckEligibilityRequest,
    StediDiscoverInsuranceRequest,
    StediGet835EraReportRequest,
    StediGetInsuranceDiscoveryResultsRequest,
    StediSubmitClaimRequest,
    StediSubmitInstitutionalClaimRequest,
    StediSubmitProfessionalClaimRequest,
    StediVerifyProviderRequest,
)
from .models import (
    StediCheckClaimStatusResponse,
    StediCheckCoordinationOfBenefitsResponse,
    StediCheckEligibilityResponse,
    StediDiscoverInsuranceResponse,
    StediGet835EraReportResponse,
    StediGetInsuranceDiscoveryResultsResponse,
    StediSubmitClaimResponse,
    StediSubmitInstitutionalClaimResponse,
    StediSubmitProfessionalClaimResponse,
    StediVerifyProviderResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "stedi"


class StediClient(ConnectorClient):
    """SDK client for the Stedi connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("stedi", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def check_eligibility(self, request: StediCheckEligibilityRequest) -> StediCheckEligibilityResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "check-eligibility"), body)
        return StediCheckEligibilityResponse.from_dict(raw)

    def discover_insurance(self, request: StediDiscoverInsuranceRequest) -> StediDiscoverInsuranceResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "discover-insurance"), body)
        return StediDiscoverInsuranceResponse.from_dict(raw)

    def get_insurance_discovery_results(
        self, request: StediGetInsuranceDiscoveryResultsRequest
    ) -> StediGetInsuranceDiscoveryResultsResponse:
        discovery_id = request.discovery_id
        body = self._merge(self._creds, {"discovery_id": discovery_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-insurance-discovery-results"), body)
        return StediGetInsuranceDiscoveryResultsResponse.from_dict(raw)

    def check_coordination_of_benefits(
        self, request: StediCheckCoordinationOfBenefitsRequest
    ) -> StediCheckCoordinationOfBenefitsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "check-coordination-of-benefits"), body)
        return StediCheckCoordinationOfBenefitsResponse.from_dict(raw)

    def submit_professional_claim(
        self, request: StediSubmitProfessionalClaimRequest
    ) -> StediSubmitProfessionalClaimResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "submit-professional-claim"), body)
        return StediSubmitProfessionalClaimResponse.from_dict(raw)

    def submit_institutional_claim(
        self, request: StediSubmitInstitutionalClaimRequest
    ) -> StediSubmitInstitutionalClaimResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "submit-institutional-claim"), body)
        return StediSubmitInstitutionalClaimResponse.from_dict(raw)

    def get_835_era_report(self, request: StediGet835EraReportRequest) -> StediGet835EraReportResponse:
        transaction_id = request.transaction_id
        body = self._merge(self._creds, {"transaction_id": transaction_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-835-era-report"), body)
        return StediGet835EraReportResponse.from_dict(raw)

    def check_claim_status(self, request: StediCheckClaimStatusRequest) -> StediCheckClaimStatusResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "check-claim-status"), body)
        return StediCheckClaimStatusResponse.from_dict(raw)

    def submit_claim(self, request: StediSubmitClaimRequest) -> StediSubmitClaimResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "submit-claim"), body)
        return StediSubmitClaimResponse.from_dict(raw)

    def verify_provider(self, request: StediVerifyProviderRequest) -> StediVerifyProviderResponse:
        npi = request.npi
        provider_type = request.provider_type
        body = self._merge(self._creds, {"npi": npi, "provider_type": provider_type})
        raw = self._post_raw(self._make_path(_SLUG, "verify-provider"), body)
        return StediVerifyProviderResponse.from_dict(raw)
