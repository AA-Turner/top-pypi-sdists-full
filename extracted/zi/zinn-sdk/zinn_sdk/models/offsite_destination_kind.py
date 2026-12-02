from enum import StrEnum


class OffsiteDestinationKind(StrEnum):
    S3 = "s3"
    SFTP = "sftp"

    def __str__(self) -> str:
        return str(self.value)
