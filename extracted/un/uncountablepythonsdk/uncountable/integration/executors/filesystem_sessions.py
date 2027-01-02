import io
from typing import assert_never

import paramiko

from pkgs.filesystem_utils import (
    FileSystemS3Config,
    FileSystemSFTPConfig,
    S3Session,
    SFTPSession,
)
from uncountable.integration.secret_retrieval import retrieve_secret
from uncountable.types.job_definition_t import (
    GenericUploadDataSource,
    GenericUploadDataSourceS3,
    GenericUploadDataSourceSFTP,
    ProfileMetadata,
    S3CloudProvider,
)


def _s3_cloud_provider_endpoint_url(
    *, cloud_provider: S3CloudProvider, region_name: str | None
) -> str:
    match cloud_provider:
        case S3CloudProvider.AWS:
            return "https://s3.amazonaws.com"
        case S3CloudProvider.OVH:
            assert region_name is not None, (
                "region_name must be specified for cloud_provider OVH"
            )
            return f"https://s3.{region_name}.cloud.ovh.net"
        case _:
            assert_never(cloud_provider)


def construct_filesystem_session(
    *,
    data_source: GenericUploadDataSource,
    profile_metadata: ProfileMetadata,
) -> S3Session | SFTPSession:
    match data_source:
        case GenericUploadDataSourceSFTP():
            if data_source.pem_secret is not None:
                pem_secret = retrieve_secret(
                    data_source.pem_secret,
                    profile_metadata=profile_metadata,
                )
                pem_key = paramiko.RSAKey.from_private_key(io.StringIO(pem_secret))
                sftp_config = FileSystemSFTPConfig(
                    ip=data_source.host,
                    username=data_source.username,
                    pem_path=None,
                    pem_key=pem_key,
                )
            elif data_source.password_secret is not None:
                password_secret = retrieve_secret(
                    data_source.password_secret,
                    profile_metadata=profile_metadata,
                )
                sftp_config = FileSystemSFTPConfig(
                    ip=data_source.host,
                    username=data_source.username,
                    pem_path=None,
                    password=password_secret,
                )
            else:
                raise ValueError(
                    "Either pem_secret or password_secret must be specified for sftp data source"
                )
            return SFTPSession(sftp_config=sftp_config)
        case GenericUploadDataSourceS3():
            if data_source.access_key_secret is not None:
                secret_access_key = retrieve_secret(
                    data_source.access_key_secret,
                    profile_metadata=profile_metadata,
                )
            else:
                secret_access_key = None

            if data_source.endpoint_url is None:
                assert data_source.cloud_provider is not None, (
                    "either cloud_provider or endpoint_url must be specified"
                )
                endpoint_url = _s3_cloud_provider_endpoint_url(
                    cloud_provider=data_source.cloud_provider,
                    region_name=data_source.region_name,
                )
            else:
                endpoint_url = data_source.endpoint_url

            s3_config = FileSystemS3Config(
                endpoint_url=endpoint_url,
                bucket_name=data_source.bucket_name,
                region_name=data_source.region_name,
                access_key_id=data_source.access_key_id,
                secret_access_key=secret_access_key,
                session_token=None,
            )

            return S3Session(s3_config=s3_config)
        case _:
            assert_never(data_source)
