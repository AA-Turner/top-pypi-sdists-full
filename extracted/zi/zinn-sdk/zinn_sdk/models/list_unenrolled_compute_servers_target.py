from enum import StrEnum


class ListUnenrolledComputeServersTarget(StrEnum):
    AWS_CLOUD = "aws_cloud"
    GCP_CLOUD = "gcp_cloud"
    OWN_CLOUD = "own_cloud"

    def __str__(self) -> str:
        return str(self.value)
