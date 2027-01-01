"""Generated snake_case vendor response models.  Do not edit by hand."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Literal, Optional, Set, Tuple, Union

from ...models.base import ApiModel, JsonValue

@dataclass
class ImpiloAddress(ApiModel):
    line_one: Optional[str] = None
    line_two: Optional[str] = None
    line_three: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    country: Optional[str] = None
    note: Optional[str] = None

@dataclass
class ImpiloSite(ApiModel):
    id: Optional[int] = None
    name: Optional[str] = None
    phone_number: Optional[str] = None
    active: Optional[bool] = None
    address: Optional[ImpiloAddress] = None

@dataclass
class ImpiloManufacturer(ApiModel):
    id: Optional[int] = None
    name: Optional[str] = None

@dataclass
class ImpiloItem(ApiModel):
    id: Optional[int] = None
    manufacturer: Optional[ImpiloManufacturer] = None
    model: Optional[str] = None
    name: Optional[str] = None
    orderable: Optional[bool] = None
    sku: Optional[str] = None

@dataclass
class ImpiloUser(ApiModel):
    id: Optional[int] = None
    email: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

@dataclass
class ImpiloPatient(ApiModel):
    id: Optional[int] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    email: Optional[str] = None
    phone_number: Optional[str] = None
    external_identifier: Optional[str] = None
    address: Optional[ImpiloAddress] = None
    sex: Optional[str] = None
    archived: Optional[bool] = None
    enrolled: Optional[bool] = None
    site: Optional[ImpiloSite] = None

@dataclass
class ImpiloPatientListResponse(ApiModel):
    content: Optional[list[ImpiloPatient]] = None

@dataclass
class ImpiloDeviceEvent(ApiModel):
    event_timestamp: Optional[str] = None
    type: Optional[str] = None

@dataclass
class ImpiloDeviceIdentifier(ApiModel):
    type: Optional[str] = None
    value: Optional[str] = None

@dataclass
class ImpiloDevice(ApiModel):
    id: Optional[int] = None
    current_patient: Optional[ImpiloPatient] = None
    current_status: Optional[str] = None
    device_events: Optional[list[ImpiloDeviceEvent]] = None
    device_identifiers: Optional[list[ImpiloDeviceIdentifier]] = None
    disabled_readings: Optional[bool] = None
    external_identifier: Optional[str] = None
    item: Optional[ImpiloItem] = None
    last_health_check: Optional[str] = None
    site: Optional[ImpiloSite] = None
    used: Optional[bool] = None

@dataclass
class ImpiloDeviceValidationResponse(ApiModel):
    device: Optional[ImpiloDevice] = None
    valid: Optional[bool] = None

@dataclass
class ImpiloDeviceListResponse(ApiModel):
    content: Optional[list[ImpiloDevice]] = None

@dataclass
class ImpiloKitItem(ApiModel):
    count: Optional[int] = None
    item: Optional[ImpiloItem] = None
    drives_external_identifier: Optional[bool] = None

@dataclass
class ImpiloKit(ApiModel):
    id: Optional[int] = None
    name: Optional[str] = None
    archived: Optional[bool] = None
    kit_items: Optional[list[ImpiloKitItem]] = None

@dataclass
class ImpiloKitListResponse(ApiModel):
    content: Optional[list[ImpiloKit]] = None

@dataclass
class ImpiloTrackingNumber(ApiModel):
    carrier: Optional[str] = None
    value: Optional[str] = None

@dataclass
class ImpiloOrderEvent(ApiModel):
    event_timestamp: Optional[str] = None
    name: Optional[str] = None

@dataclass
class ImpiloOrderItem(ApiModel):
    count: Optional[int] = None
    item: Optional[ImpiloItem] = None

@dataclass
class ImpiloOrderKit(ApiModel):
    count: Optional[int] = None
    kit: Optional[ImpiloKit] = None

@dataclass
class ImpiloOrderNote(ApiModel):
    created_at: Optional[str] = None
    created_by: Optional[ImpiloUser] = None
    note: Optional[str] = None

@dataclass
class ImpiloPackedKit(ApiModel):
    id: Optional[int] = None
    devices: Optional[list[ImpiloDevice]] = None
    external_identifier: Optional[str] = None
    kit: Optional[ImpiloKit] = None

@dataclass
class ImpiloOrder(ApiModel):
    id: Optional[int] = None
    current_status: Optional[str] = None
    devices: Optional[list[ImpiloDevice]] = None
    email_label: Optional[bool] = None
    external_order_ids: Optional[list[str]] = None
    order_events: Optional[list[ImpiloOrderEvent]] = None
    order_items: Optional[list[ImpiloOrderItem]] = None
    order_kits: Optional[list[ImpiloOrderKit]] = None
    order_notes: Optional[list[ImpiloOrderNote]] = None
    packed_kits: Optional[list[ImpiloPackedKit]] = None
    patient: Optional[ImpiloPatient] = None
    return_devices: Optional[list] = None
    return_items: Optional[list] = None
    return_packed_kits: Optional[list] = None
    shipping_option: Optional[str] = None
    site: Optional[ImpiloSite] = None
    tracking_numbers: Optional[list[ImpiloTrackingNumber]] = None

@dataclass
class ImpiloOrderListResponse(ApiModel):
    content: Optional[list[ImpiloOrder]] = None

@dataclass
class ImpiloBloodPressureReading(ApiModel):
    diastolic: Optional[int] = None
    diastolic_unit: Optional[str] = None
    heart_rate: Optional[int] = None
    heart_rate_unit: Optional[str] = None
    systolic: Optional[int] = None
    systolic_unit: Optional[str] = None

@dataclass
class ImpiloBloodPressureReadingListResponse(ApiModel):
    content: Optional[list[ImpiloBloodPressureReading]] = None

@dataclass
class ImpiloBloodGlucoseReading(ApiModel):
    after_meal: Optional[bool] = None
    before_meal: Optional[bool] = None
    glucose: Optional[int] = None
    glucose_unit: Optional[str] = None

@dataclass
class ImpiloBloodGlucoseReadingListResponse(ApiModel):
    content: Optional[list[ImpiloBloodGlucoseReading]] = None

@dataclass
class ImpiloBloodOxygenReading(ApiModel):
    blood_oxygen: Optional[int] = None
    blood_oxygen_unit: Optional[str] = None
    heart_rate: Optional[int] = None
    heart_rate_unit: Optional[str] = None

@dataclass
class ImpiloBloodOxygenReadingListResponse(ApiModel):
    content: Optional[list[ImpiloBloodOxygenReading]] = None

@dataclass
class ImpiloWeightReading(ApiModel):
    weight: Optional[float] = None
    weight_unit: Optional[str] = None

@dataclass
class ImpiloWeightReadingListResponse(ApiModel):
    content: Optional[list[ImpiloWeightReading]] = None

@dataclass
class ImpiloTemperatureReading(ApiModel):
    temperature: Optional[float] = None
    temperature_unit: Optional[str] = None

@dataclass
class ImpiloTemperatureReadingListResponse(ApiModel):
    content: Optional[list[ImpiloTemperatureReading]] = None

@dataclass
class ImpiloHeartRateReading(ApiModel):
    heart_rate: Optional[int] = None

@dataclass
class ImpiloHeartRateReadingListResponse(ApiModel):
    content: Optional[list[ImpiloHeartRateReading]] = None

@dataclass
class ImpiloSpirometryReading(ApiModel):
    fev1: Optional[float] = None
    fev1_unit: Optional[str] = None
    fvc: Optional[float] = None
    fvc_unit: Optional[str] = None
    pef: Optional[float] = None
    pef_unit: Optional[str] = None
    fev1_fvc_ratio: Optional[float] = None

@dataclass
class ImpiloSpirometryReadingListResponse(ApiModel):
    content: Optional[list[ImpiloSpirometryReading]] = None

@dataclass
class ImpiloCptCode(ApiModel):
    display_as: Optional[str] = None
    value: Optional[str] = None

@dataclass
class ImpiloClinicalActivity(ApiModel):
    comment: Optional[str] = None
    create_timestamp: Optional[str] = None
    created_by: Optional[ImpiloUser] = None
    minutes_spent: Optional[int] = None

@dataclass
class ImpiloClinicalNote(ApiModel):
    id: Optional[int] = None
    activity: Optional[list[ImpiloClinicalActivity]] = None
    assignee: Optional[ImpiloUser] = None
    cpt_code: Optional[ImpiloCptCode] = None
    create_timestamp: Optional[str] = None
    created_by: Optional[ImpiloUser] = None
    description: Optional[str] = None
    dx_code: Optional[str] = None
    last_update_timestamp: Optional[str] = None
    md_code: Optional[str] = None
    open: Optional[bool] = None
    patient: Optional[ImpiloPatient] = None
    total_time: Optional[int] = None
    type: Optional[str] = None

@dataclass
class ImpiloClinicalNoteListResponse(ApiModel):
    content: Optional[list[ImpiloClinicalNote]] = None

@dataclass
class ImpiloSiteInventory(ApiModel):
    item: Optional[ImpiloItem] = None
    new_count: Optional[int] = None
    site: Optional[ImpiloSite] = None
    used_count: Optional[int] = None

@dataclass
class ImpiloSiteInventoryListResponse(ApiModel):
    content: Optional[list[ImpiloSiteInventory]] = None

@dataclass
class ImpiloKitBasic(ApiModel):
    id: Optional[int] = None
    name: Optional[str] = None

@dataclass
class ImpiloKitInventory(ApiModel):
    available_for_order_count: Optional[int] = None
    buildable_count: Optional[int] = None
    kit: Optional[ImpiloKitBasic] = None
    packed_count: Optional[int] = None
    reserved_count: Optional[int] = None

@dataclass
class ImpiloKitInventoryListResponse(ApiModel):
    content: Optional[list[ImpiloKitInventory]] = None

@dataclass
class ImpiloProcurementEvent(ApiModel):
    event_timestamp: Optional[str] = None
    name: Optional[str] = None

@dataclass
class ImpiloProcurementItemDetail(ApiModel):
    id: Optional[int | str] = None
    manufacturer: Optional[ImpiloManufacturer] = None
    model: Optional[str] = None
    name: Optional[str] = None
    orderable: Optional[bool] = None
    sku: Optional[str] = None

@dataclass
class ImpiloProcurementItem(ApiModel):
    cost_per_item: Optional[float] = None
    item: Optional[ImpiloProcurementItemDetail] = None
    quantity_approved: Optional[int] = None
    quantity_requested: Optional[int] = None
    tracking_numbers: Optional[list[ImpiloTrackingNumber]] = None

@dataclass
class ImpiloProcurement(ApiModel):
    id: Optional[int] = None
    current_status: Optional[str] = None
    procurement_events: Optional[list[ImpiloProcurementEvent]] = None
    procurement_items: Optional[list[ImpiloProcurementItem]] = None
    procurement_type: Optional[str] = None

@dataclass
class ImpiloProcurementListResponse(ApiModel):
    content: Optional[list[ImpiloProcurement]] = None

@dataclass
class ImpiloItemDimensions(ApiModel):
    height: Optional[float] = None
    length: Optional[float] = None
    width: Optional[float] = None
    unit: Optional[str] = None

@dataclass
class ImpiloItemCertification(ApiModel):
    label: Optional[str] = None
    url: Optional[str] = None

@dataclass
class ImpiloItemDetail(ApiModel):
    id: Optional[int] = None
    name: Optional[str] = None
    device_identifier_type: Optional[str] = None
    model: Optional[str] = None
    sku: Optional[str] = None
    orderable: Optional[bool] = None
    manufacturer: Optional[ImpiloManufacturer] = None
    dimensions: Optional[ImpiloItemDimensions] = None
    item_certifications: Optional[list[ImpiloItemCertification]] = None
    item_class: Optional[str] = None
    item_class_type: Optional[str] = None
    reading_type: Optional[str] = None
    size: Optional[str] = None

@dataclass
class ImpiloItemListResponse(ApiModel):
    content: Optional[list[ImpiloItemDetail]] = None

@dataclass
class ImpiloAlertRule(ApiModel):
    field: Optional[str] = None
    operator: Optional[str] = None
    severity: Optional[str] = None
    type: Optional[str] = None
    value: Optional[JsonValue] = None
    direction: Optional[str] = None

@dataclass
class ImpiloAlertConfig(ApiModel):
    rules: Optional[list[ImpiloAlertRule]] = None

@dataclass
class ImpiloAlertConfiguration(ApiModel):
    alert_config_type: Optional[str] = None
    alert_configuration_type: Optional[str] = None
    config: Optional[ImpiloAlertConfig] = None
    enabled: Optional[bool] = None
    notification_emails: Optional[list[str]] = None
    notify_health_coach: Optional[bool] = None
    notify_patient: Optional[bool] = None
