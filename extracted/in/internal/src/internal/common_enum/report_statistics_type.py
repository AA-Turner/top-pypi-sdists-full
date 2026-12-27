from enum import Enum


class ReportStatisticsTypeEnum(str, Enum):
    LINE_MESSAGE_RECORD = "line_message_record"
    SERVICE_TICKET = "service_ticket"
    CUSTOMER = "customer"
    CAR_TRANSFER_ORDER = "car_transfer_order"
    DAILY_OVERDUE_SUMMARY = "daily_overdue_summary"