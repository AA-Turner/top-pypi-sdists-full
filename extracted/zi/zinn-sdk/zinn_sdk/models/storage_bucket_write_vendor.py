from enum import StrEnum


class StorageBucketWriteVendor(StrEnum):
    B2 = "b2"
    BUNNY = "bunny"
    GCORE = "gcore"
    MINIO = "minio"
    R2 = "r2"
    S3 = "s3"

    def __str__(self) -> str:
        return str(self.value)
