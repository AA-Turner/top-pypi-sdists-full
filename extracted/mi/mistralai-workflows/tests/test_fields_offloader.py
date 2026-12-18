from unittest.mock import Mock, patch

import pytest
from mistralai.extra.workflows.encoding.config import PayloadEncryptionMode, StorageProvider
from pydantic import BaseModel, SecretStr

from mistralai.workflows.core.config.config import (
    BlobStorageConfig,
    PayloadEncryptionConfig,
    PayloadOffloadingConfig,
)
from mistralai.workflows.core.encoding.fields_offloader import (
    FieldsOffloader,
    FieldsOffloaderException,
    OffloadableField,
    OffloadableModel,
)
from mistralai.workflows.models import EncodedPayloadOptions, EncryptedStrField
from tests.test_helpers import InMemoryBlobStorage

MAIN_KEY = SecretStr("00" * 32)


class FakePydanticModel(BaseModel):
    value: str = "model_value_123456789"


class FakeOffloadableModel(OffloadableModel):
    non_offloaded_field: str = "non_offloaded_field"

    field_str: OffloadableField[str] = OffloadableField[str](value="str_1234567890")
    field_model: OffloadableField[FakePydanticModel] = OffloadableField[FakePydanticModel](value=FakePydanticModel())

    field_list_1: OffloadableField[list[int]] = OffloadableField[list[int]](value=[1, 2, 3])
    field_list_2: OffloadableField[list[FakePydanticModel]] = OffloadableField[list[FakePydanticModel]](
        value=[FakePydanticModel()]
    )

    field_dict_1: OffloadableField[dict[str, str]] = OffloadableField[dict[str, str]](value={"key": "value"})
    field_dict_2: OffloadableField[dict[str, FakePydanticModel]] = OffloadableField[dict[str, FakePydanticModel]](
        value={"key": FakePydanticModel()}
    )


@pytest.fixture
def mock_blob_storage():
    return InMemoryBlobStorage()


@pytest.fixture
def offloading_config():
    return PayloadOffloadingConfig(
        min_size_bytes=10,
        storage_config=BlobStorageConfig(
            storage_provider=StorageProvider.AZURE,
            container_name="abraxas-temporal-payload",
            azure_connection_string="XXX",
        ),
    )


@pytest.fixture
def fields_offloader(offloading_config):
    return FieldsOffloader(offloading_config)


# Tests
class TestFieldsOffloader:
    @pytest.mark.asyncio
    async def test_offload_if_needed_disabled(self) -> None:
        obj = FakeOffloadableModel()
        disabled_offloader = FieldsOffloader(offloading_config=None)
        result = await disabled_offloader.offload_if_needed(obj, namespace="namespace", run_id="run_1234")
        assert result == obj

    @pytest.mark.asyncio
    async def test_offload_if_needed_too_small(self, fields_offloader, mock_blob_storage: InMemoryBlobStorage):
        obj = FakeOffloadableModel()
        fields_offloader.offloading_config.min_size_bytes = 10000
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            result = await fields_offloader.offload_if_needed(obj, namespace="namespace", run_id="run_1234")
            assert result == obj

            result = await fields_offloader.restore_if_needed(result)
            assert result == obj

    @pytest.mark.asyncio
    async def test_offloading(self, fields_offloader, mock_blob_storage: InMemoryBlobStorage) -> None:
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            obj = FakeOffloadableModel()
            result = await fields_offloader.offload_if_needed(obj, namespace="namespace", run_id="run_1234")

            assert result.field_str.value is None
            assert result.field_model.value is None
            assert result.field_list_1.value is None
            assert result.field_list_2.value is None
            assert result.field_dict_1.value is None
            assert result.field_dict_2.value is None

            assert result.field_str.blob_ref is not None
            assert result.field_model.blob_ref is not None
            assert result.field_list_1.blob_ref is not None
            assert result.field_list_2.blob_ref is not None
            assert result.field_dict_1.blob_ref is not None
            assert result.field_dict_2.blob_ref is not None

            result = await fields_offloader.restore_if_needed(result)
            assert result == obj


class FakeSecretModel(BaseModel):
    public: str = "public_value_123456789"
    secret: EncryptedStrField = EncryptedStrField(data="secret_value_123456789")


class FakeSecretOffloadableModel(OffloadableModel):
    field_model: OffloadableField[FakeSecretModel] = OffloadableField[FakeSecretModel](value=FakeSecretModel())


class LegacyOffloadableField(BaseModel):
    """OffloadableField as SDKs that predate encoded blobs define it."""

    value: bytes | None
    blob_ref: str | None = None


class LegacyOffloadableModel(BaseModel):
    field_bytes: LegacyOffloadableField


class FakeBytesOffloadableModel(OffloadableModel):
    field_bytes: OffloadableField[bytes] = OffloadableField[bytes](value=b"bytes_value_123456789")


def _encryption_config(mode: PayloadEncryptionMode) -> PayloadEncryptionConfig:
    return PayloadEncryptionConfig(mode=mode, main_key=MAIN_KEY)


class TestFieldsOffloaderEncryption:
    @pytest.mark.asyncio
    async def test_full_encryption_encrypts_blobs(self, offloading_config, mock_blob_storage: InMemoryBlobStorage):
        offloader = FieldsOffloader(offloading_config, _encryption_config(PayloadEncryptionMode.FULL))
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            result = await offloader.offload_if_needed(FakeOffloadableModel(), namespace="namespace", run_id="run")

            assert result.field_str.blob_ref is None
            assert result.field_str.encoded_blob_ref is not None
            assert result.field_str.encoding_options == [EncodedPayloadOptions.ENCRYPTED]
            assert len(mock_blob_storage.blobs) == 6
            for blob in mock_blob_storage.blobs.values():
                assert b"str_1234567890" not in blob
                assert b"model_value_123456789" not in blob
                assert b"value" not in blob

            assert await offloader.restore_if_needed(result) == FakeOffloadableModel()

    @pytest.mark.asyncio
    async def test_partial_encryption_encrypts_marked_fields(
        self, offloading_config, mock_blob_storage: InMemoryBlobStorage
    ):
        offloader = FieldsOffloader(offloading_config, _encryption_config(PayloadEncryptionMode.PARTIAL))
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            result = await offloader.offload_if_needed(
                FakeSecretOffloadableModel(), namespace="namespace", run_id="run"
            )

            assert result.field_model.encoding_options == [EncodedPayloadOptions.PARTIALLY_ENCRYPTED]
            [blob] = mock_blob_storage.blobs.values()
            assert b"public_value_123456789" in blob
            assert b"secret_value_123456789" not in blob

            assert await offloader.restore_if_needed(result) == FakeSecretOffloadableModel()

    @pytest.mark.asyncio
    async def test_restores_blobs_offloaded_before_encryption(
        self, fields_offloader, offloading_config, mock_blob_storage: InMemoryBlobStorage
    ):
        encrypting_offloader = FieldsOffloader(offloading_config, _encryption_config(PayloadEncryptionMode.FULL))
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            result = await fields_offloader.offload_if_needed(
                FakeOffloadableModel(), namespace="namespace", run_id="run"
            )

            assert await encrypting_offloader.restore_if_needed(result) == FakeOffloadableModel()

    @pytest.mark.asyncio
    async def test_restoring_encrypted_blob_requires_encryption(
        self, fields_offloader, offloading_config, mock_blob_storage: InMemoryBlobStorage
    ):
        encrypting_offloader = FieldsOffloader(offloading_config, _encryption_config(PayloadEncryptionMode.FULL))
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            result = await encrypting_offloader.offload_if_needed(
                FakeOffloadableModel(), namespace="namespace", run_id="run"
            )

            with pytest.raises(FieldsOffloaderException, match="payload encryption is not configured"):
                await fields_offloader.restore_if_needed(result)

    @pytest.mark.asyncio
    async def test_older_sdks_do_not_restore_encoded_blobs(
        self, offloading_config, mock_blob_storage: InMemoryBlobStorage
    ):
        """A worker on an older SDK must fail on an encoded blob rather than return its encrypted bytes."""
        offloader = FieldsOffloader(offloading_config, _encryption_config(PayloadEncryptionMode.FULL))
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            result = await offloader.offload_if_needed(FakeBytesOffloadableModel(), namespace="namespace", run_id="run")

        legacy = LegacyOffloadableModel.model_validate_json(result.model_dump_json())

        # Older SDKs only restore fields with a blob_ref, so this one keeps no value and get_value() raises.
        assert legacy.field_bytes.blob_ref is None
        assert legacy.field_bytes.value is None

    @pytest.mark.asyncio
    async def test_unencoded_blobs_keep_blob_ref(self, fields_offloader, mock_blob_storage: InMemoryBlobStorage):
        """Without encryption, blobs keep the format older SDKs restore."""
        with patch(
            "mistralai.workflows.core.encoding.fields_offloader.get_blob_storage",
            side_effect=Mock(return_value=mock_blob_storage),
        ):
            result = await fields_offloader.offload_if_needed(
                FakeBytesOffloadableModel(), namespace="namespace", run_id="run"
            )

        legacy = LegacyOffloadableModel.model_validate_json(result.model_dump_json())
        assert legacy.field_bytes.blob_ref is not None
        assert mock_blob_storage.blobs[legacy.field_bytes.blob_ref] == b"bytes_value_123456789"
