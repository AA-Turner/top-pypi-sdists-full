from uuid import uuid4

import pytest

from arraylake.client import AsyncClient
from arraylake.credentials import _is_r2_bucket, _use_delegated_credentials
from arraylake.types import BucketResponse, S3CompatibleWebIdentityAuth


@pytest.fixture
def s3_bucket_config() -> BucketResponse:
    """Fixture for a standard S3 bucket configuration."""
    return BucketResponse(
        id=uuid4(),
        name="s3-bucket",
        nickname="s3-bucket",
        platform="s3",
        extra_config={"endpoint_url": "https://s3.amazonaws.com"},
        is_default=False,
    )


@pytest.fixture
def r2_bucket_config() -> BucketResponse:
    """Fixture for a Cloudflare R2 bucket configuration."""
    return BucketResponse(
        id=uuid4(),
        name="r2-bucket",
        nickname="r2-bucket",
        platform="s3-compatible",
        extra_config={"endpoint_url": "https://123456.r2.cloudflarestorage.com"},
        is_default=False,
    )


def test_is_r2_bucket(s3_bucket_config: BucketResponse, r2_bucket_config: BucketResponse):
    """Test the _is_r2_bucket function."""
    assert not _is_r2_bucket(s3_bucket_config)
    assert _is_r2_bucket(r2_bucket_config)

    # Test with a bucket that has no endpoint_url
    no_endpoint_bucket = BucketResponse(
        id=uuid4(),
        name="no-endpoint-bucket",
        nickname="no-endpoint-bucket",
        platform="s3-compatible",
        extra_config={},
        is_default=False,
    )
    assert not _is_r2_bucket(no_endpoint_bucket)


@pytest.fixture
def web_identity_bucket_config() -> BucketResponse:
    return BucketResponse(
        id=uuid4(),
        name="silo-bucket",
        nickname="silo-bucket",
        platform="s3-compatible",
        extra_config={"endpoint_url": "https://silo.example.com"},
        auth_config=S3CompatibleWebIdentityAuth(method="s3_compatible_web_identity", audience="arl-aud-123"),
        is_default=False,
    )


def test_web_identity_bucket_uses_delegated_s3_credentials(web_identity_bucket_config: BucketResponse):
    assert _use_delegated_credentials(web_identity_bucket_config)
    assert AsyncClient.__new__(AsyncClient)._delegated_credential_platform(web_identity_bucket_config) == "s3"


def test_make_bucket_config_accepts_web_identity_method():
    result = AsyncClient.__new__(AsyncClient)._make_bucket_config(
        nickname="silo",
        uri="s3://bucket",
        endpoint_url="https://silo.example.com",
        auth_config={"method": "s3_compatible_web_identity", "audience": "arl-aud-123"},
    )
    assert result["auth_config"]["method"] == "s3_compatible_web_identity"
    assert result["platform"] == "s3-compatible"


class TestUnknownAuthMethod:
    """A bucket with an auth method from a newer server parses, but must never be opened with no credentials."""

    @pytest.fixture
    def unknown_auth_bucket(self) -> BucketResponse:
        return BucketResponse.model_validate(
            {
                "id": str(uuid4()),
                "nickname": "new-method-bucket",
                "platform": "s3",
                "name": "bucket",
                "extra_config": {"region_name": "us-east-1"},
                "auth_config": {"method": "brand_new_method"},
                "is_default": False,
                "updated": "2026-01-01T00:00:00Z",
            }
        )

    @pytest.mark.asyncio
    async def test_credentials_for_the_bucket_are_refused(self, unknown_auth_bucket: BucketResponse):
        client = AsyncClient("https://api.example.test")
        with pytest.raises(ValueError, match="brand_new_method.*Upgrade arraylake"):
            await client._maybe_get_credentials_for_icechunk(bucket=unknown_auth_bucket, org="my-org", repo_name="my-repo")

    def test_a_credential_refresh_function_for_the_bucket_is_refused(self, unknown_auth_bucket: BucketResponse):
        client = AsyncClient("https://api.example.test")
        with pytest.raises(ValueError, match="brand_new_method.*Upgrade arraylake"):
            client._maybe_get_credential_refresh_func_for_icechunk(
                unknown_auth_bucket, client._metastore_config("my-org", anonymous=False), "my-repo"
            )

    @pytest.mark.asyncio
    async def test_known_methods_are_unaffected(self, s3_bucket_config: BucketResponse):
        client = AsyncClient("https://api.example.test")
        assert await client._maybe_get_credentials_for_icechunk(bucket=s3_bucket_config, org="my-org", repo_name=None) is None
