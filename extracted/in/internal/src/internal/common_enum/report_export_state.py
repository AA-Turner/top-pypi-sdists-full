from enum import Enum


class ReportExportStateEnum(str, Enum):
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILURE = "failure"
