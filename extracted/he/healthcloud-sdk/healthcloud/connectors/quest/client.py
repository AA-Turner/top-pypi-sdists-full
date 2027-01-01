from __future__ import annotations

from typing import Literal

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    QuestAcknowledgeCompendiumRequest,
    QuestAcknowledgeHl7ResultsRequest,
    QuestAcknowledgeObservationResultsRequest,
    QuestAcknowledgePrintableResultsRequest,
    QuestBuildResultsAckRequest,
    QuestCreateOrderRequest,
    QuestEvaluateAbnRequest,
    QuestEvaluateAoeRequest,
    QuestGetHl7ResultsRequest,
    QuestGetObservationResultsRequest,
    QuestGetOrderDocumentsRequest,
    QuestGetPrintableResultsRequest,
    QuestGetRequisitionRequest,
    QuestGetResultsRequest,
    QuestListTestCatalogRequest,
    QuestProcessPushedResultRequest,
    QuestRequestCompendiumsOnDemandRequest,
    QuestRetrieveAndExtractCompendiumRequest,
    QuestRetrieveCompendiumRequest,
    QuestSubmitFullOrderRequest,
    QuestSubmitOrderRequest,
)
from .models import (
    QuestAcknowledgeCompendiumResponse,
    QuestAcknowledgeHl7ResultsResponse,
    QuestAcknowledgeObservationResultsResponse,
    QuestAcknowledgePrintableResultsResponse,
    QuestBuildResultsAckResponse,
    QuestClearTokenCacheResponse,
    QuestCreateOrderResponse,
    QuestEvaluateAbnResponse,
    QuestEvaluateAoeResponse,
    QuestGetAccessTokenResponse,
    QuestGetHl7ResultsResponse,
    QuestGetObservationResultsResponse,
    QuestGetOrderDocumentsResponse,
    QuestGetPrintableResultsResponse,
    QuestGetRequisitionResponse,
    QuestGetResultsResponse,
    QuestListTestCatalogResponse,
    QuestProcessPushedResultResponse,
    QuestRequestCompendiumsOnDemandResponse,
    QuestRequestCompendiumsResponse,
    QuestRetrieveAndExtractCompendiumResponse,
    QuestRetrieveCompendiumResponse,
    QuestSubmitFullOrderResponse,
    QuestSubmitOrderResponse,
    QuestSyncCompendiumsResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "quest"


class QuestClient(ConnectorClient):
    """SDK client for the Quest connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        client_id: str,
        client_secret: str,
        mode: Literal["sandbox", "live"] = "sandbox",
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("quest", client_id=client_id, client_secret=client_secret)
        self._validate_mode(mode)
        self._creds: dict[str, JsonValue] = {"client_id": client_id, "client_secret": client_secret, "mode": mode}

    def get_access_token(self) -> QuestGetAccessTokenResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-access-token"), body)
        return QuestGetAccessTokenResponse.from_dict(raw)

    def clear_token_cache(self) -> QuestClearTokenCacheResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "clear-token-cache"), body)
        return QuestClearTokenCacheResponse.from_dict(raw)

    def submit_order(self, request: QuestSubmitOrderRequest) -> QuestSubmitOrderResponse:
        hl7_order_message = request.hl7_order_message
        body = self._merge(self._creds, {"hl7_order_message": hl7_order_message})
        raw = self._post_raw(self._make_path(_SLUG, "submit-order"), body)
        return QuestSubmitOrderResponse.from_dict(raw)

    def get_order_documents(self, request: QuestGetOrderDocumentsRequest) -> QuestGetOrderDocumentsResponse:
        hl7_order_message = request.hl7_order_message
        request_types = request.request_types
        body = self._merge(self._creds, {"hl7_order_message": hl7_order_message, "request_types": request_types})
        raw = self._post_raw(self._make_path(_SLUG, "get-order-documents"), body)
        return QuestGetOrderDocumentsResponse.from_dict(raw)

    def evaluate_abn(self, request: QuestEvaluateAbnRequest) -> QuestEvaluateAbnResponse:
        hl7_order_message = request.hl7_order_message
        body = self._merge(self._creds, {"hl7_order_message": hl7_order_message})
        raw = self._post_raw(self._make_path(_SLUG, "evaluate-abn"), body)
        return QuestEvaluateAbnResponse.from_dict(raw)

    def get_requisition(self, request: QuestGetRequisitionRequest) -> QuestGetRequisitionResponse:
        hl7_order_message = request.hl7_order_message
        body = self._merge(self._creds, {"hl7_order_message": hl7_order_message})
        raw = self._post_raw(self._make_path(_SLUG, "get-requisition"), body)
        return QuestGetRequisitionResponse.from_dict(raw)

    def evaluate_aoe(self, request: QuestEvaluateAoeRequest) -> QuestEvaluateAoeResponse:
        hl7_order_message = request.hl7_order_message
        body = self._merge(self._creds, {"hl7_order_message": hl7_order_message})
        raw = self._post_raw(self._make_path(_SLUG, "evaluate-aoe"), body)
        return QuestEvaluateAoeResponse.from_dict(raw)

    def submit_full_order(self, request: QuestSubmitFullOrderRequest) -> QuestSubmitFullOrderResponse:
        hl7_order_message = request.hl7_order_message
        body = self._merge(self._creds, {"hl7_order_message": hl7_order_message})
        raw = self._post_raw(self._make_path(_SLUG, "submit-full-order"), body)
        return QuestSubmitFullOrderResponse.from_dict(raw)

    def get_hl7_results(self, request: QuestGetHl7ResultsRequest) -> QuestGetHl7ResultsResponse:
        max_messages = request.max_messages
        body = self._merge(self._creds, {"max_messages": max_messages})
        raw = self._post_raw(self._make_path(_SLUG, "get-hl7-results"), body)
        return QuestGetHl7ResultsResponse.from_dict(raw)

    def get_printable_results(self, request: QuestGetPrintableResultsRequest) -> QuestGetPrintableResultsResponse:
        max_messages = request.max_messages
        body = self._merge(self._creds, {"max_messages": max_messages})
        raw = self._post_raw(self._make_path(_SLUG, "get-printable-results"), body)
        return QuestGetPrintableResultsResponse.from_dict(raw)

    def get_observation_results(self, request: QuestGetObservationResultsRequest) -> QuestGetObservationResultsResponse:
        max_messages = request.max_messages
        body = self._merge(self._creds, {"max_messages": max_messages})
        raw = self._post_raw(self._make_path(_SLUG, "get-observation-results"), body)
        return QuestGetObservationResultsResponse.from_dict(raw)

    def acknowledge_hl7_results(self, request: QuestAcknowledgeHl7ResultsRequest) -> QuestAcknowledgeHl7ResultsResponse:
        request_id = request.request_id
        ack_messages = request.ack_messages
        body = self._merge(self._creds, {"request_id": request_id, "ack_messages": ack_messages})
        raw = self._post_raw(self._make_path(_SLUG, "acknowledge-hl7-results"), body)
        return QuestAcknowledgeHl7ResultsResponse.from_dict(raw)

    def acknowledge_printable_results(
        self, request: QuestAcknowledgePrintableResultsRequest
    ) -> QuestAcknowledgePrintableResultsResponse:
        request_id = request.request_id
        message_control_id = request.message_control_id
        provider_acct_id = request.provider_acct_id
        body = self._merge(
            self._creds,
            {"request_id": request_id, "message_control_id": message_control_id, "provider_acct_id": provider_acct_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "acknowledge-printable-results"), body)
        return QuestAcknowledgePrintableResultsResponse.from_dict(raw)

    def acknowledge_observation_results(
        self, request: QuestAcknowledgeObservationResultsRequest
    ) -> QuestAcknowledgeObservationResultsResponse:
        request_id = request.request_id
        ack_messages = request.ack_messages
        body = self._merge(self._creds, {"request_id": request_id, "ack_messages": ack_messages})
        raw = self._post_raw(self._make_path(_SLUG, "acknowledge-observation-results"), body)
        return QuestAcknowledgeObservationResultsResponse.from_dict(raw)

    def build_results_ack(self, request: QuestBuildResultsAckRequest) -> QuestBuildResultsAckResponse:
        original_message_control_id = request.original_message_control_id
        sending_facility = request.sending_facility
        receiving_facility = request.receiving_facility
        ack_code = request.ack_code
        text_message = request.text_message
        body = self._merge(
            self._creds,
            {
                "original_message_control_id": original_message_control_id,
                "sending_facility": sending_facility,
                "receiving_facility": receiving_facility,
                "ack_code": ack_code,
                "text_message": text_message,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "build-results-ack"), body)
        return QuestBuildResultsAckResponse.from_dict(raw)

    def process_pushed_result(self, request: QuestProcessPushedResultRequest) -> QuestProcessPushedResultResponse:
        hl7_message = request.hl7_message
        body = self._merge(self._creds, {"hl7_message": hl7_message})
        raw = self._post_raw(self._make_path(_SLUG, "process-pushed-result"), body)
        return QuestProcessPushedResultResponse.from_dict(raw)

    def request_compendiums(self) -> QuestRequestCompendiumsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "request-compendiums"), body)
        return QuestRequestCompendiumsResponse.from_dict(raw)

    def request_compendiums_on_demand(
        self, request: QuestRequestCompendiumsOnDemandRequest
    ) -> QuestRequestCompendiumsOnDemandResponse:
        compendium_type = request.compendium_type
        business_unit = request.business_unit
        body = self._merge(self._creds, {"compendium_type": compendium_type, "business_unit": business_unit})
        raw = self._post_raw(self._make_path(_SLUG, "request-compendiums-on-demand"), body)
        return QuestRequestCompendiumsOnDemandResponse.from_dict(raw)

    def retrieve_compendium(self, request: QuestRetrieveCompendiumRequest) -> QuestRetrieveCompendiumResponse:
        transaction_id = request.transaction_id
        file_name = request.file_name
        body = self._merge(self._creds, {"transaction_id": transaction_id, "file_name": file_name})
        raw = self._post_raw(self._make_path(_SLUG, "retrieve-compendium"), body)
        return QuestRetrieveCompendiumResponse.from_dict(raw)

    def retrieve_and_extract_compendium(
        self, request: QuestRetrieveAndExtractCompendiumRequest
    ) -> QuestRetrieveAndExtractCompendiumResponse:
        transaction_id = request.transaction_id
        file_name = request.file_name
        body = self._merge(self._creds, {"transaction_id": transaction_id, "file_name": file_name})
        raw = self._post_raw(self._make_path(_SLUG, "retrieve-and-extract-compendium"), body)
        return QuestRetrieveAndExtractCompendiumResponse.from_dict(raw)

    def acknowledge_compendium(self, request: QuestAcknowledgeCompendiumRequest) -> QuestAcknowledgeCompendiumResponse:
        transaction_id = request.transaction_id
        file_name = request.file_name
        body = self._merge(self._creds, {"transaction_id": transaction_id, "file_name": file_name})
        raw = self._post_raw(self._make_path(_SLUG, "acknowledge-compendium"), body)
        return QuestAcknowledgeCompendiumResponse.from_dict(raw)

    def sync_compendiums(self) -> QuestSyncCompendiumsResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "sync-compendiums"), body)
        return QuestSyncCompendiumsResponse.from_dict(raw)

    # ── REST-style order / results / catalog operations (merged from the
    #    former quest_diagnostics connector) ─────────────────────────────

    def create_order(self, request: QuestCreateOrderRequest) -> QuestCreateOrderResponse:
        patient = request.patient
        tests = request.tests
        ordering_physician = request.ordering_physician
        collection_site = request.collection_site
        body = self._merge(
            self._creds,
            {
                "patient": patient,
                "tests": tests,
                "ordering_physician": ordering_physician,
                "collection_site": collection_site,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-order"), body)
        return QuestCreateOrderResponse.from_dict(raw)

    def get_results(self, request: QuestGetResultsRequest) -> QuestGetResultsResponse:
        order_id = request.order_id
        body = self._merge(self._creds, {"order_id": order_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-results"), body)
        return QuestGetResultsResponse.from_dict(raw)

    def list_test_catalog(self, request: QuestListTestCatalogRequest) -> QuestListTestCatalogResponse:
        search = request.search
        category = request.category
        body = self._merge(self._creds, {"search": search, "category": category})
        raw = self._post_raw(self._make_path(_SLUG, "list-tests"), body)
        return QuestListTestCatalogResponse.from_dict(raw)
