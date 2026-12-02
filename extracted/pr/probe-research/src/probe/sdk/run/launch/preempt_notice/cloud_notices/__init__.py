"""Every cloud whose preemption notice Probe reads, in the order a tie is settled (two answering is not
expected)."""

from .aws import AwsNotice
from .azure import AzureNotice
from .gcp import GcpNotice

CLOUD_NOTICES = (AwsNotice, GcpNotice, AzureNotice)

__all__ = ["CLOUD_NOTICES", "AwsNotice", "AzureNotice", "GcpNotice"]
