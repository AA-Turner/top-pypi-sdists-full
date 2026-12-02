from enum import Enum


class ReportExportTypeEnum(str, Enum):
    LINE_MESSAGE_RECORD = "line_message_record"
    SERVICE_TICKET = "service_ticket"
    CUSTOMER = "customer"
    CAR_TRANSFER_ORDER = "car_transfer_order"
