"""
S3 Multipart Upload for Audio Recording
Handles chunked uploads of raw audio data to S3 storage
"""

from dataclasses import dataclass, field
from typing import List, Optional

import aiobotocore.session
from loguru import logger


@dataclass
class S3Credentials:
    """Container for S3 credentials fetched from API"""
    access_key: str
    secret_key: str
    session_token: str
    bucket: str
    key: str
    region: str
    expires_at: Optional[str] = None


@dataclass
class MultipartUploadState:
    """Tracks state of an AWS S3 multipart upload."""
    upload_id: str
    key: str
    bucket: str
    parts: List[dict] = field(default_factory=list)
    part_number: int = 1


class S3MultipartUploader:
    """Manages S3 multipart upload for raw audio chunks."""

    def __init__(self, credentials: S3Credentials):
        self.credentials = credentials
        self.session = None
        self.client = None
        self.upload_state: Optional[MultipartUploadState] = None

    async def initialize(self):
        """Initialize S3 client and start multipart upload."""
        # Create aiobotocore session
        self.session = aiobotocore.session.AioSession()

        # Create S3 client
        self.client = await self.session.create_client(
            's3',
            aws_access_key_id=self.credentials.access_key,
            aws_secret_access_key=self.credentials.secret_key,
            aws_session_token=self.credentials.session_token,
            region_name=self.credentials.region
        ).__aenter__()

        # Start multipart upload
        response = await self.client.create_multipart_upload(
            Bucket=self.credentials.bucket,
            Key=self.credentials.key,
            ContentType="audio/raw"  # Raw PCM data, backend will process
        )

        self.upload_state = MultipartUploadState(
            upload_id=response['UploadId'],
            key=self.credentials.key,
            bucket=self.credentials.bucket
        )

        logger.debug(f"S3 multipart upload started: {self.upload_state.upload_id}")
        return self.upload_state

    async def upload_chunk(self, audio_data: bytes):
        """Upload a single audio chunk as a part."""
        if not self.client:
            return False  # Silently skip if client was cleaned up (e.g. abort)
        if not self.upload_state:
            logger.error("S3 uploader not initialized")
            return False

        current_part = self.upload_state.part_number
        self.upload_state.part_number += 1

        try:
            response = await self.client.upload_part(
                Bucket=self.upload_state.bucket,
                Key=self.upload_state.key,
                PartNumber=current_part,
                UploadId=self.upload_state.upload_id,
                Body=audio_data
            )

            self.upload_state.parts.append({
                "ETag": response["ETag"],
                "PartNumber": current_part
            })

            logger.debug(f"Uploaded part {current_part} ({len(audio_data)} bytes)")
            return True

        except Exception as e:
            logger.error(f"Failed to upload audio part: {e}")
            return False

    async def complete(self):
        """Complete the multipart upload."""
        if not self.upload_state or not self.client:
            logger.error("S3 uploader not initialized")
            return False

        if not self.upload_state.parts:
            logger.warning("No audio parts to upload")
            await self.abort()
            return False

        try:
            # Sort parts by part number
            sorted_parts = sorted(self.upload_state.parts, key=lambda x: x["PartNumber"])

            await self.client.complete_multipart_upload(
                Bucket=self.upload_state.bucket,
                Key=self.upload_state.key,
                UploadId=self.upload_state.upload_id,
                MultipartUpload={"Parts": sorted_parts}
            )

            logger.debug(f"S3 upload completed: {len(sorted_parts)} parts")
            return True

        except Exception as e:
            logger.error(f"Failed to complete S3 upload: {e}")
            return False

    async def abort(self):
        """Abort the active multipart upload, if one exists."""
        if not self.upload_state or not self.client:
            return

        try:
            await self.client.abort_multipart_upload(
                Bucket=self.upload_state.bucket,
                Key=self.upload_state.key,
                UploadId=self.upload_state.upload_id,
            )
            logger.debug(f"S3 multipart upload aborted: {self.upload_state.upload_id}")
        except Exception as e:
            logger.warning(f"Failed to abort S3 multipart upload: {e}")
        finally:
            self.upload_state = None

    async def cleanup(self):
        """Close S3 client."""
        if self.client:
            await self.client.__aexit__(None, None, None)
            self.client = None
        self.session = None
