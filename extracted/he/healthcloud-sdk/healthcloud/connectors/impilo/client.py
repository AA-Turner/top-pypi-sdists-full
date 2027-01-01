from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    ImpiloAssociateDeviceRequest,
    ImpiloCreateItemRequest,
    ImpiloCreateOrderRequest,
    ImpiloCreatePatientRequest,
    ImpiloCreateProcurementRequest,
    ImpiloDisableReadingsRequest,
    ImpiloDisassociateDeviceRequest,
    ImpiloEnableReadingsRequest,
    ImpiloFetchProcurementDocumentRequest,
    ImpiloGetBloodGlucoseReadingRequest,
    ImpiloGetBloodOxygenReadingRequest,
    ImpiloGetBloodPressureReadingRequest,
    ImpiloGetClinicalNoteRequest,
    ImpiloGetDeviceRequest,
    ImpiloGetGlobalAlertConfigRequest,
    ImpiloGetHeartRateReadingRequest,
    ImpiloGetItemRequest,
    ImpiloGetKitRequest,
    ImpiloGetOrderRequest,
    ImpiloGetOrderSummaryRequest,
    ImpiloGetPatientAlertConfigRequest,
    ImpiloGetPatientRequest,
    ImpiloGetSiteAlertConfigRequest,
    ImpiloGetTemperatureReadingRequest,
    ImpiloGetWeightReadingRequest,
    ImpiloLinkKitToPatientRequest,
    ImpiloListBloodGlucoseReadingsRequest,
    ImpiloListBloodOxygenReadingsRequest,
    ImpiloListBloodPressureReadingsRequest,
    ImpiloListClinicalNotesRequest,
    ImpiloListDevicesRequest,
    ImpiloListHeartRateReadingsRequest,
    ImpiloListItemsRequest,
    ImpiloListKitInventoryRequest,
    ImpiloListKitsRequest,
    ImpiloListOrdersRequest,
    ImpiloListPatientsRequest,
    ImpiloListProcurementsRequest,
    ImpiloListSiteInventoryRequest,
    ImpiloListSpirometryReadingsRequest,
    ImpiloListTemperatureReadingsRequest,
    ImpiloListWeightReadingsRequest,
    ImpiloRecordBloodGlucoseReadingRequest,
    ImpiloRecordBloodOxygenReadingRequest,
    ImpiloRecordBloodPressureReadingRequest,
    ImpiloRecordHeartRateReadingRequest,
    ImpiloRecordTemperatureReadingRequest,
    ImpiloRecordWeightReadingRequest,
    ImpiloRegisterWebhooksRequest,
    ImpiloSetGlobalAlertConfigRequest,
    ImpiloSetPatientAlertConfigRequest,
    ImpiloSetSiteAlertConfigRequest,
    ImpiloUnlinkKitFromPatientRequest,
    ImpiloUpdatePatientRequest,
    ImpiloValidateDeviceRequest,
)
from .models import (
    ImpiloAssociateDeviceResponse,
    ImpiloCreateItemResponse,
    ImpiloCreateOrderResponse,
    ImpiloCreatePatientResponse,
    ImpiloCreateProcurementResponse,
    ImpiloDisableReadingsResponse,
    ImpiloDisassociateDeviceResponse,
    ImpiloEnableReadingsResponse,
    ImpiloFetchProcurementDocumentResponse,
    ImpiloGetBloodGlucoseReadingResponse,
    ImpiloGetBloodOxygenReadingResponse,
    ImpiloGetBloodPressureReadingResponse,
    ImpiloGetClinicalNoteResponse,
    ImpiloGetDeviceResponse,
    ImpiloGetGlobalAlertConfigResponse,
    ImpiloGetHeartRateReadingResponse,
    ImpiloGetItemResponse,
    ImpiloGetKitResponse,
    ImpiloGetOrderResponse,
    ImpiloGetOrderSummaryResponse,
    ImpiloGetPatientAlertConfigResponse,
    ImpiloGetPatientResponse,
    ImpiloGetSiteAlertConfigResponse,
    ImpiloGetTemperatureReadingResponse,
    ImpiloGetWeightReadingResponse,
    ImpiloLinkKitToPatientResponse,
    ImpiloListBloodGlucoseReadingsResponse,
    ImpiloListBloodOxygenReadingsResponse,
    ImpiloListBloodPressureReadingsResponse,
    ImpiloListClinicalNotesResponse,
    ImpiloListDevicesResponse,
    ImpiloListHeartRateReadingsResponse,
    ImpiloListItemsResponse,
    ImpiloListKitInventoryResponse,
    ImpiloListKitsResponse,
    ImpiloListOrdersResponse,
    ImpiloListPatientsResponse,
    ImpiloListProcurementsResponse,
    ImpiloListSiteInventoryResponse,
    ImpiloListSpirometryReadingsResponse,
    ImpiloListTemperatureReadingsResponse,
    ImpiloListWeightReadingsResponse,
    ImpiloRecordBloodGlucoseReadingResponse,
    ImpiloRecordBloodOxygenReadingResponse,
    ImpiloRecordBloodPressureReadingResponse,
    ImpiloRecordHeartRateReadingResponse,
    ImpiloRecordTemperatureReadingResponse,
    ImpiloRecordWeightReadingResponse,
    ImpiloRegisterWebhooksResponse,
    ImpiloSetGlobalAlertConfigResponse,
    ImpiloSetPatientAlertConfigResponse,
    ImpiloSetSiteAlertConfigResponse,
    ImpiloUnlinkKitFromPatientResponse,
    ImpiloUpdatePatientResponse,
    ImpiloValidateDeviceResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "impilo"


class ImpiloClient(ConnectorClient):
    """SDK client for the Impilo connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("impilo", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def create_patient(self, request: ImpiloCreatePatientRequest) -> ImpiloCreatePatientResponse:
        first_name = request.first_name
        last_name = request.last_name
        date_of_birth = request.date_of_birth
        email = request.email
        phone_number = request.phone_number
        external_identifier = request.external_identifier
        address = request.address
        sex = request.sex
        archived = request.archived
        enrolled = request.enrolled
        site = request.site
        body = self._merge(
            self._creds,
            {
                "first_name": first_name,
                "last_name": last_name,
                "date_of_birth": date_of_birth,
                "email": email,
                "phone_number": phone_number,
                "external_identifier": external_identifier,
                "address": address,
                "sex": sex,
                "archived": archived,
                "enrolled": enrolled,
                "site": site,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-patient"), body)
        return ImpiloCreatePatientResponse.from_dict(raw)

    def get_patient(self, request: ImpiloGetPatientRequest) -> ImpiloGetPatientResponse:
        patient_id = request.patient_id
        body = self._merge(self._creds, {"patient_id": patient_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient"), body)
        return ImpiloGetPatientResponse.from_dict(raw)

    def list_patients(self, request: ImpiloListPatientsRequest) -> ImpiloListPatientsResponse:
        page = request.page
        size = request.size
        sort = request.sort
        sort_descending = request.sort_descending
        patient_id = request.patient_id
        site_id = request.site_id
        external_identifier = request.external_identifier
        email = request.email
        name = request.name
        archived = request.archived
        enrolled = request.enrolled
        date_of_birth_min = request.date_of_birth_min
        date_of_birth_max = request.date_of_birth_max
        postal_code = request.postal_code
        country = request.country
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "sort": sort,
                "sort_descending": sort_descending,
                "patient_id": patient_id,
                "site_id": site_id,
                "external_identifier": external_identifier,
                "email": email,
                "name": name,
                "archived": archived,
                "enrolled": enrolled,
                "date_of_birth_min": date_of_birth_min,
                "date_of_birth_max": date_of_birth_max,
                "postal_code": postal_code,
                "country": country,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-patients"), body)
        return ImpiloListPatientsResponse.from_dict(raw)

    def update_patient(self, request: ImpiloUpdatePatientRequest) -> ImpiloUpdatePatientResponse:
        patient_id = request.patient_id
        first_name = request.first_name
        last_name = request.last_name
        date_of_birth = request.date_of_birth
        email = request.email
        phone_number = request.phone_number
        external_identifier = request.external_identifier
        address = request.address
        sex = request.sex
        archived = request.archived
        enrolled = request.enrolled
        site = request.site
        body = self._merge(
            self._creds,
            {
                "patient_id": patient_id,
                "first_name": first_name,
                "last_name": last_name,
                "date_of_birth": date_of_birth,
                "email": email,
                "phone_number": phone_number,
                "external_identifier": external_identifier,
                "address": address,
                "sex": sex,
                "archived": archived,
                "enrolled": enrolled,
                "site": site,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-patient"), body)
        return ImpiloUpdatePatientResponse.from_dict(raw)

    def get_device(self, request: ImpiloGetDeviceRequest) -> ImpiloGetDeviceResponse:
        device_id = request.device_id
        body = self._merge(self._creds, {"device_id": device_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-device"), body)
        return ImpiloGetDeviceResponse.from_dict(raw)

    def list_devices(self, request: ImpiloListDevicesRequest) -> ImpiloListDevicesResponse:
        page = request.page
        size = request.size
        sort = request.sort
        sort_descending = request.sort_descending
        device_id = request.device_id
        external_identifier = request.external_identifier
        identifier_type = request.identifier_type
        identifier = request.identifier
        status = request.status
        item_id = request.item_id
        item_name = request.item_name
        item_model = request.item_model
        item_sku = request.item_sku
        manufacturer_id = request.manufacturer_id
        item_size = request.item_size
        item_class = request.item_class
        reading_type = request.reading_type
        site_id = request.site_id
        patient_id = request.patient_id
        patient_external_identifier = request.patient_external_identifier
        patient_email = request.patient_email
        patient_name = request.patient_name
        patient_site_id = request.patient_site_id
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "sort": sort,
                "sort_descending": sort_descending,
                "device_id": device_id,
                "external_identifier": external_identifier,
                "identifier_type": identifier_type,
                "identifier": identifier,
                "status": status,
                "item_id": item_id,
                "item_name": item_name,
                "item_model": item_model,
                "item_sku": item_sku,
                "manufacturer_id": manufacturer_id,
                "item_size": item_size,
                "item_class": item_class,
                "reading_type": reading_type,
                "site_id": site_id,
                "patient_id": patient_id,
                "patient_external_identifier": patient_external_identifier,
                "patient_email": patient_email,
                "patient_name": patient_name,
                "patient_site_id": patient_site_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-devices"), body)
        return ImpiloListDevicesResponse.from_dict(raw)

    def associate_device(self, request: ImpiloAssociateDeviceRequest) -> ImpiloAssociateDeviceResponse:
        device_id = request.device_id
        device_identifier = request.device_identifier
        patient_external_identifier = request.patient_external_identifier
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "device_id": device_id,
                "device_identifier": device_identifier,
                "patient_external_identifier": patient_external_identifier,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "associate-device"), body)
        return ImpiloAssociateDeviceResponse.from_dict(raw)

    def disassociate_device(self, request: ImpiloDisassociateDeviceRequest) -> ImpiloDisassociateDeviceResponse:
        device_id = request.device_id
        device_identifier = request.device_identifier
        patient_external_identifier = request.patient_external_identifier
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "device_id": device_id,
                "device_identifier": device_identifier,
                "patient_external_identifier": patient_external_identifier,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "disassociate-device"), body)
        return ImpiloDisassociateDeviceResponse.from_dict(raw)

    def enable_readings(self, request: ImpiloEnableReadingsRequest) -> ImpiloEnableReadingsResponse:
        device_id = request.device_id
        device_identifier = request.device_identifier
        body = self._merge(self._creds, {"device_id": device_id, "device_identifier": device_identifier})
        raw = self._post_raw(self._make_path(_SLUG, "enable-readings"), body)
        return ImpiloEnableReadingsResponse.from_dict(raw)

    def disable_readings(self, request: ImpiloDisableReadingsRequest) -> ImpiloDisableReadingsResponse:
        device_id = request.device_id
        device_identifier = request.device_identifier
        body = self._merge(self._creds, {"device_id": device_id, "device_identifier": device_identifier})
        raw = self._post_raw(self._make_path(_SLUG, "disable-readings"), body)
        return ImpiloDisableReadingsResponse.from_dict(raw)

    def validate_device(self, request: ImpiloValidateDeviceRequest) -> ImpiloValidateDeviceResponse:
        device_identifier = request.device_identifier
        body = self._merge(self._creds, {"device_identifier": device_identifier})
        raw = self._post_raw(self._make_path(_SLUG, "validate-device"), body)
        return ImpiloValidateDeviceResponse.from_dict(raw)

    def get_kit(self, request: ImpiloGetKitRequest) -> ImpiloGetKitResponse:
        kit_id = request.kit_id
        body = self._merge(self._creds, {"kit_id": kit_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-kit"), body)
        return ImpiloGetKitResponse.from_dict(raw)

    def list_kits(self, request: ImpiloListKitsRequest) -> ImpiloListKitsResponse:
        page = request.page
        size = request.size
        item_id = request.item_id
        archived = request.archived
        body = self._merge(self._creds, {"page": page, "size": size, "item_id": item_id, "archived": archived})
        raw = self._post_raw(self._make_path(_SLUG, "list-kits"), body)
        return ImpiloListKitsResponse.from_dict(raw)

    def link_kit_to_patient(self, request: ImpiloLinkKitToPatientRequest) -> ImpiloLinkKitToPatientResponse:
        packed_kit_id = request.packed_kit_id
        patient_external_identifier = request.patient_external_identifier
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "packed_kit_id": packed_kit_id,
                "patient_external_identifier": patient_external_identifier,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "link-kit-to-patient"), body)
        return ImpiloLinkKitToPatientResponse.from_dict(raw)

    def unlink_kit_from_patient(self, request: ImpiloUnlinkKitFromPatientRequest) -> ImpiloUnlinkKitFromPatientResponse:
        packed_kit_id = request.packed_kit_id
        patient_external_identifier = request.patient_external_identifier
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "packed_kit_id": packed_kit_id,
                "patient_external_identifier": patient_external_identifier,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "unlink-kit-from-patient"), body)
        return ImpiloUnlinkKitFromPatientResponse.from_dict(raw)

    def create_order(self, request: ImpiloCreateOrderRequest) -> ImpiloCreateOrderResponse:
        patient = request.patient
        order_items = request.order_items
        order_kits = request.order_kits
        order_notes = request.order_notes
        shipping_option = request.shipping_option
        current_status = request.current_status
        email_label = request.email_label
        external_order_ids = request.external_order_ids
        return_devices = request.return_devices
        return_items = request.return_items
        return_packed_kits = request.return_packed_kits
        site = request.site
        body = self._merge(
            self._creds,
            {
                "patient": patient,
                "order_items": order_items,
                "order_kits": order_kits,
                "order_notes": order_notes,
                "shipping_option": shipping_option,
                "current_status": current_status,
                "email_label": email_label,
                "external_order_ids": external_order_ids,
                "return_devices": return_devices,
                "return_items": return_items,
                "return_packed_kits": return_packed_kits,
                "site": site,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-order"), body)
        return ImpiloCreateOrderResponse.from_dict(raw)

    def get_order(self, request: ImpiloGetOrderRequest) -> ImpiloGetOrderResponse:
        order_id = request.order_id
        body = self._merge(self._creds, {"order_id": order_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-order"), body)
        return ImpiloGetOrderResponse.from_dict(raw)

    def list_orders(self, request: ImpiloListOrdersRequest) -> ImpiloListOrdersResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_order_id = request.external_order_id
        external_patient_id = request.external_patient_id
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_order_id": external_order_id,
                "external_patient_id": external_patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-orders"), body)
        return ImpiloListOrdersResponse.from_dict(raw)

    def get_order_summary(self, request: ImpiloGetOrderSummaryRequest) -> ImpiloGetOrderSummaryResponse:
        order_id = request.order_id
        body = self._merge(self._creds, {"order_id": order_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-order-summary"), body)
        return ImpiloGetOrderSummaryResponse.from_dict(raw)

    def record_blood_pressure_reading(
        self, request: ImpiloRecordBloodPressureReadingRequest
    ) -> ImpiloRecordBloodPressureReadingResponse:
        reading_timestamp = request.reading_timestamp
        systolic = request.systolic
        diastolic = request.diastolic
        device_id = request.device_id
        device_identifier = request.device_identifier
        device_time_zone_offset = request.device_time_zone_offset
        heart_rate = request.heart_rate
        manual = request.manual
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "reading_timestamp": reading_timestamp,
                "systolic": systolic,
                "diastolic": diastolic,
                "device_id": device_id,
                "device_identifier": device_identifier,
                "device_time_zone_offset": device_time_zone_offset,
                "heart_rate": heart_rate,
                "manual": manual,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "record-blood-pressure-reading"), body)
        return ImpiloRecordBloodPressureReadingResponse.from_dict(raw)

    def get_blood_pressure_reading(
        self, request: ImpiloGetBloodPressureReadingRequest
    ) -> ImpiloGetBloodPressureReadingResponse:
        reading_id = request.reading_id
        body = self._merge(self._creds, {"reading_id": reading_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-blood-pressure-reading"), body)
        return ImpiloGetBloodPressureReadingResponse.from_dict(raw)

    def list_blood_pressure_readings(
        self, request: ImpiloListBloodPressureReadingsRequest
    ) -> ImpiloListBloodPressureReadingsResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_identifier = request.external_identifier
        start_timestamp = request.start_timestamp
        end_timestamp = request.end_timestamp
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_identifier": external_identifier,
                "start_timestamp": start_timestamp,
                "end_timestamp": end_timestamp,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-blood-pressure-readings"), body)
        return ImpiloListBloodPressureReadingsResponse.from_dict(raw)

    def record_blood_glucose_reading(
        self, request: ImpiloRecordBloodGlucoseReadingRequest
    ) -> ImpiloRecordBloodGlucoseReadingResponse:
        reading_timestamp = request.reading_timestamp
        glucose = request.glucose
        after_meal = request.after_meal
        before_meal = request.before_meal
        device_id = request.device_id
        device_identifier = request.device_identifier
        device_time_zone_offset = request.device_time_zone_offset
        manual = request.manual
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "reading_timestamp": reading_timestamp,
                "glucose": glucose,
                "after_meal": after_meal,
                "before_meal": before_meal,
                "device_id": device_id,
                "device_identifier": device_identifier,
                "device_time_zone_offset": device_time_zone_offset,
                "manual": manual,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "record-blood-glucose-reading"), body)
        return ImpiloRecordBloodGlucoseReadingResponse.from_dict(raw)

    def get_blood_glucose_reading(
        self, request: ImpiloGetBloodGlucoseReadingRequest
    ) -> ImpiloGetBloodGlucoseReadingResponse:
        reading_id = request.reading_id
        body = self._merge(self._creds, {"reading_id": reading_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-blood-glucose-reading"), body)
        return ImpiloGetBloodGlucoseReadingResponse.from_dict(raw)

    def list_blood_glucose_readings(
        self, request: ImpiloListBloodGlucoseReadingsRequest
    ) -> ImpiloListBloodGlucoseReadingsResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_identifier = request.external_identifier
        start_timestamp = request.start_timestamp
        end_timestamp = request.end_timestamp
        meal_consumed = request.meal_consumed
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_identifier": external_identifier,
                "start_timestamp": start_timestamp,
                "end_timestamp": end_timestamp,
                "meal_consumed": meal_consumed,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-blood-glucose-readings"), body)
        return ImpiloListBloodGlucoseReadingsResponse.from_dict(raw)

    def record_blood_oxygen_reading(
        self, request: ImpiloRecordBloodOxygenReadingRequest
    ) -> ImpiloRecordBloodOxygenReadingResponse:
        reading_timestamp = request.reading_timestamp
        blood_oxygen = request.blood_oxygen
        device_id = request.device_id
        device_identifier = request.device_identifier
        device_time_zone_offset = request.device_time_zone_offset
        heart_rate = request.heart_rate
        manual = request.manual
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "reading_timestamp": reading_timestamp,
                "blood_oxygen": blood_oxygen,
                "device_id": device_id,
                "device_identifier": device_identifier,
                "device_time_zone_offset": device_time_zone_offset,
                "heart_rate": heart_rate,
                "manual": manual,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "record-blood-oxygen-reading"), body)
        return ImpiloRecordBloodOxygenReadingResponse.from_dict(raw)

    def get_blood_oxygen_reading(
        self, request: ImpiloGetBloodOxygenReadingRequest
    ) -> ImpiloGetBloodOxygenReadingResponse:
        reading_id = request.reading_id
        body = self._merge(self._creds, {"reading_id": reading_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-blood-oxygen-reading"), body)
        return ImpiloGetBloodOxygenReadingResponse.from_dict(raw)

    def list_blood_oxygen_readings(
        self, request: ImpiloListBloodOxygenReadingsRequest
    ) -> ImpiloListBloodOxygenReadingsResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_identifier = request.external_identifier
        start_timestamp = request.start_timestamp
        end_timestamp = request.end_timestamp
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_identifier": external_identifier,
                "start_timestamp": start_timestamp,
                "end_timestamp": end_timestamp,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-blood-oxygen-readings"), body)
        return ImpiloListBloodOxygenReadingsResponse.from_dict(raw)

    def record_weight_reading(self, request: ImpiloRecordWeightReadingRequest) -> ImpiloRecordWeightReadingResponse:
        reading_timestamp = request.reading_timestamp
        weight = request.weight
        device_id = request.device_id
        device_identifier = request.device_identifier
        device_time_zone_offset = request.device_time_zone_offset
        manual = request.manual
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "reading_timestamp": reading_timestamp,
                "weight": weight,
                "device_id": device_id,
                "device_identifier": device_identifier,
                "device_time_zone_offset": device_time_zone_offset,
                "manual": manual,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "record-weight-reading"), body)
        return ImpiloRecordWeightReadingResponse.from_dict(raw)

    def get_weight_reading(self, request: ImpiloGetWeightReadingRequest) -> ImpiloGetWeightReadingResponse:
        reading_id = request.reading_id
        body = self._merge(self._creds, {"reading_id": reading_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-weight-reading"), body)
        return ImpiloGetWeightReadingResponse.from_dict(raw)

    def list_weight_readings(self, request: ImpiloListWeightReadingsRequest) -> ImpiloListWeightReadingsResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_identifier = request.external_identifier
        start_timestamp = request.start_timestamp
        end_timestamp = request.end_timestamp
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_identifier": external_identifier,
                "start_timestamp": start_timestamp,
                "end_timestamp": end_timestamp,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-weight-readings"), body)
        return ImpiloListWeightReadingsResponse.from_dict(raw)

    def record_temperature_reading(
        self, request: ImpiloRecordTemperatureReadingRequest
    ) -> ImpiloRecordTemperatureReadingResponse:
        reading_timestamp = request.reading_timestamp
        temperature = request.temperature
        temperature_unit = request.temperature_unit
        device_id = request.device_id
        device_identifier = request.device_identifier
        device_time_zone_offset = request.device_time_zone_offset
        manual = request.manual
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "reading_timestamp": reading_timestamp,
                "temperature": temperature,
                "temperature_unit": temperature_unit,
                "device_id": device_id,
                "device_identifier": device_identifier,
                "device_time_zone_offset": device_time_zone_offset,
                "manual": manual,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "record-temperature-reading"), body)
        return ImpiloRecordTemperatureReadingResponse.from_dict(raw)

    def get_temperature_reading(
        self, request: ImpiloGetTemperatureReadingRequest
    ) -> ImpiloGetTemperatureReadingResponse:
        reading_id = request.reading_id
        body = self._merge(self._creds, {"reading_id": reading_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-temperature-reading"), body)
        return ImpiloGetTemperatureReadingResponse.from_dict(raw)

    def list_temperature_readings(
        self, request: ImpiloListTemperatureReadingsRequest
    ) -> ImpiloListTemperatureReadingsResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_identifier = request.external_identifier
        start_timestamp = request.start_timestamp
        end_timestamp = request.end_timestamp
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_identifier": external_identifier,
                "start_timestamp": start_timestamp,
                "end_timestamp": end_timestamp,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-temperature-readings"), body)
        return ImpiloListTemperatureReadingsResponse.from_dict(raw)

    def record_heart_rate_reading(
        self, request: ImpiloRecordHeartRateReadingRequest
    ) -> ImpiloRecordHeartRateReadingResponse:
        reading_timestamp = request.reading_timestamp
        heart_rate = request.heart_rate
        device_id = request.device_id
        device_identifier = request.device_identifier
        device_time_zone_offset = request.device_time_zone_offset
        manual = request.manual
        patient_id = request.patient_id
        body = self._merge(
            self._creds,
            {
                "reading_timestamp": reading_timestamp,
                "heart_rate": heart_rate,
                "device_id": device_id,
                "device_identifier": device_identifier,
                "device_time_zone_offset": device_time_zone_offset,
                "manual": manual,
                "patient_id": patient_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "record-heart-rate-reading"), body)
        return ImpiloRecordHeartRateReadingResponse.from_dict(raw)

    def get_heart_rate_reading(self, request: ImpiloGetHeartRateReadingRequest) -> ImpiloGetHeartRateReadingResponse:
        reading_id = request.reading_id
        body = self._merge(self._creds, {"reading_id": reading_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-heart-rate-reading"), body)
        return ImpiloGetHeartRateReadingResponse.from_dict(raw)

    def list_heart_rate_readings(
        self, request: ImpiloListHeartRateReadingsRequest
    ) -> ImpiloListHeartRateReadingsResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_identifier = request.external_identifier
        start_timestamp = request.start_timestamp
        end_timestamp = request.end_timestamp
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_identifier": external_identifier,
                "start_timestamp": start_timestamp,
                "end_timestamp": end_timestamp,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-heart-rate-readings"), body)
        return ImpiloListHeartRateReadingsResponse.from_dict(raw)

    def list_spirometry_readings(
        self, request: ImpiloListSpirometryReadingsRequest
    ) -> ImpiloListSpirometryReadingsResponse:
        page = request.page
        size = request.size
        patient_id = request.patient_id
        external_identifier = request.external_identifier
        start_timestamp = request.start_timestamp
        end_timestamp = request.end_timestamp
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "patient_id": patient_id,
                "external_identifier": external_identifier,
                "start_timestamp": start_timestamp,
                "end_timestamp": end_timestamp,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-spirometry-readings"), body)
        return ImpiloListSpirometryReadingsResponse.from_dict(raw)

    def get_clinical_note(self, request: ImpiloGetClinicalNoteRequest) -> ImpiloGetClinicalNoteResponse:
        clinical_note_id = request.clinical_note_id
        body = self._merge(self._creds, {"clinical_note_id": clinical_note_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-clinical-note"), body)
        return ImpiloGetClinicalNoteResponse.from_dict(raw)

    def list_clinical_notes(self, request: ImpiloListClinicalNotesRequest) -> ImpiloListClinicalNotesResponse:
        page = request.page
        size = request.size
        sort = request.sort
        sort_descending = request.sort_descending
        note_id = request.note_id
        open = request.open
        description = request.description
        note_type = request.note_type
        cpt_code_value = request.cpt_code_value
        assignee_id = request.assignee_id
        assignee_name = request.assignee_name
        assignee_email = request.assignee_email
        created_by_id = request.created_by_id
        created_by_name = request.created_by_name
        created_by_email = request.created_by_email
        patient_id = request.patient_id
        patient_site_id = request.patient_site_id
        patient_external_identifier = request.patient_external_identifier
        patient_email = request.patient_email
        patient_name = request.patient_name
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "sort": sort,
                "sort_descending": sort_descending,
                "note_id": note_id,
                "open": open,
                "description": description,
                "note_type": note_type,
                "cpt_code_value": cpt_code_value,
                "assignee_id": assignee_id,
                "assignee_name": assignee_name,
                "assignee_email": assignee_email,
                "created_by_id": created_by_id,
                "created_by_name": created_by_name,
                "created_by_email": created_by_email,
                "patient_id": patient_id,
                "patient_site_id": patient_site_id,
                "patient_external_identifier": patient_external_identifier,
                "patient_email": patient_email,
                "patient_name": patient_name,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-clinical-notes"), body)
        return ImpiloListClinicalNotesResponse.from_dict(raw)

    def list_site_inventory(self, request: ImpiloListSiteInventoryRequest) -> ImpiloListSiteInventoryResponse:
        item_id = request.item_id
        site_id = request.site_id
        page = request.page
        size = request.size
        body = self._merge(self._creds, {"item_id": item_id, "site_id": site_id, "page": page, "size": size})
        raw = self._post_raw(self._make_path(_SLUG, "list-site-inventory"), body)
        return ImpiloListSiteInventoryResponse.from_dict(raw)

    def list_kit_inventory(self, request: ImpiloListKitInventoryRequest) -> ImpiloListKitInventoryResponse:
        kit_id = request.kit_id
        page = request.page
        size = request.size
        body = self._merge(self._creds, {"kit_id": kit_id, "page": page, "size": size})
        raw = self._post_raw(self._make_path(_SLUG, "list-kit-inventory"), body)
        return ImpiloListKitInventoryResponse.from_dict(raw)

    def get_patient_alert_config(
        self, request: ImpiloGetPatientAlertConfigRequest
    ) -> ImpiloGetPatientAlertConfigResponse:
        patient_id = request.patient_id
        config_type = request.config_type
        body = self._merge(self._creds, {"patient_id": patient_id, "config_type": config_type})
        raw = self._post_raw(self._make_path(_SLUG, "get-patient-alert-config"), body)
        return ImpiloGetPatientAlertConfigResponse.from_dict(raw)

    def set_patient_alert_config(
        self, request: ImpiloSetPatientAlertConfigRequest
    ) -> ImpiloSetPatientAlertConfigResponse:
        patient_id = request.patient_id
        configuration = request.configuration
        body = self._merge(self._creds, {"patient_id": patient_id, "configuration": configuration})
        raw = self._post_raw(self._make_path(_SLUG, "set-patient-alert-config"), body)
        return ImpiloSetPatientAlertConfigResponse.from_dict(raw)

    def get_site_alert_config(self, request: ImpiloGetSiteAlertConfigRequest) -> ImpiloGetSiteAlertConfigResponse:
        site_id = request.site_id
        config_type = request.config_type
        body = self._merge(self._creds, {"site_id": site_id, "config_type": config_type})
        raw = self._post_raw(self._make_path(_SLUG, "get-site-alert-config"), body)
        return ImpiloGetSiteAlertConfigResponse.from_dict(raw)

    def set_site_alert_config(self, request: ImpiloSetSiteAlertConfigRequest) -> ImpiloSetSiteAlertConfigResponse:
        site_id = request.site_id
        configuration = request.configuration
        body = self._merge(self._creds, {"site_id": site_id, "configuration": configuration})
        raw = self._post_raw(self._make_path(_SLUG, "set-site-alert-config"), body)
        return ImpiloSetSiteAlertConfigResponse.from_dict(raw)

    def get_global_alert_config(self, request: ImpiloGetGlobalAlertConfigRequest) -> ImpiloGetGlobalAlertConfigResponse:
        config_type = request.config_type
        body = self._merge(self._creds, {"config_type": config_type})
        raw = self._post_raw(self._make_path(_SLUG, "get-global-alert-config"), body)
        return ImpiloGetGlobalAlertConfigResponse.from_dict(raw)

    def set_global_alert_config(self, request: ImpiloSetGlobalAlertConfigRequest) -> ImpiloSetGlobalAlertConfigResponse:
        configuration = request.configuration
        body = self._merge(self._creds, {"configuration": configuration})
        raw = self._post_raw(self._make_path(_SLUG, "set-global-alert-config"), body)
        return ImpiloSetGlobalAlertConfigResponse.from_dict(raw)

    def create_procurement(self, request: ImpiloCreateProcurementRequest) -> ImpiloCreateProcurementResponse:
        current_status = request.current_status
        procurement_events = request.procurement_events
        procurement_items = request.procurement_items
        procurement_type = request.procurement_type
        tracking_numbers = request.tracking_numbers
        body = self._merge(
            self._creds,
            {
                "current_status": current_status,
                "procurement_events": procurement_events,
                "procurement_items": procurement_items,
                "procurement_type": procurement_type,
                "tracking_numbers": tracking_numbers,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-procurement"), body)
        return ImpiloCreateProcurementResponse.from_dict(raw)

    def list_procurements(self, request: ImpiloListProcurementsRequest) -> ImpiloListProcurementsResponse:
        page = request.page
        size = request.size
        sort_descending = request.sort_descending
        procurement_id = request.procurement_id
        body = self._merge(
            self._creds,
            {"page": page, "size": size, "sort_descending": sort_descending, "procurement_id": procurement_id},
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-procurements"), body)
        return ImpiloListProcurementsResponse.from_dict(raw)

    def fetch_procurement_document(
        self, request: ImpiloFetchProcurementDocumentRequest
    ) -> ImpiloFetchProcurementDocumentResponse:
        procurement_id = request.procurement_id
        body = self._merge(self._creds, {"procurement_id": procurement_id})
        raw = self._post_raw(self._make_path(_SLUG, "fetch-procurement-document"), body)
        return ImpiloFetchProcurementDocumentResponse.from_dict(raw)

    def create_item(self, request: ImpiloCreateItemRequest) -> ImpiloCreateItemResponse:
        name = request.name
        model = request.model
        device_identifier_type = request.device_identifier_type
        dimensions = request.dimensions
        item_certifications = request.item_certifications
        item_class = request.item_class
        item_class_type = request.item_class_type
        reading_type = request.reading_type
        size = request.size
        body = self._merge(
            self._creds,
            {
                "name": name,
                "model": model,
                "device_identifier_type": device_identifier_type,
                "dimensions": dimensions,
                "item_certifications": item_certifications,
                "item_class": item_class,
                "item_class_type": item_class_type,
                "reading_type": reading_type,
                "size": size,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-item"), body)
        return ImpiloCreateItemResponse.from_dict(raw)

    def get_item(self, request: ImpiloGetItemRequest) -> ImpiloGetItemResponse:
        item_id = request.item_id
        body = self._merge(self._creds, {"item_id": item_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-item"), body)
        return ImpiloGetItemResponse.from_dict(raw)

    def list_items(self, request: ImpiloListItemsRequest) -> ImpiloListItemsResponse:
        page = request.page
        size = request.size
        sort = request.sort
        sort_descending = request.sort_descending
        item_id = request.item_id
        name = request.name
        model = request.model
        sku = request.sku
        item_size = request.item_size
        item_class = request.item_class
        reading_type = request.reading_type
        manufacturer_id = request.manufacturer_id
        body = self._merge(
            self._creds,
            {
                "page": page,
                "size": size,
                "sort": sort,
                "sort_descending": sort_descending,
                "item_id": item_id,
                "name": name,
                "model": model,
                "sku": sku,
                "item_size": item_size,
                "item_class": item_class,
                "reading_type": reading_type,
                "manufacturer_id": manufacturer_id,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "list-items"), body)
        return ImpiloListItemsResponse.from_dict(raw)

    def register_webhooks(self, request: ImpiloRegisterWebhooksRequest) -> ImpiloRegisterWebhooksResponse:
        base_url = request.base_url
        body = self._merge(self._creds, {"base_url": base_url})
        raw = self._post_raw(self._make_path(_SLUG, "register-webhooks"), body)
        return ImpiloRegisterWebhooksResponse.from_dict(raw)
