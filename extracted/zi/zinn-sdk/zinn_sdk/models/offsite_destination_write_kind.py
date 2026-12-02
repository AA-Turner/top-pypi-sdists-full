from enum import StrEnum


class OffsiteDestinationWriteKind(StrEnum):
    S3 = "s3"
    SFTP = "sftp"

    def __str__(self) -> str:
        return str(self.value)
