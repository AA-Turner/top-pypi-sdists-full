"""Payload encoding wired like a production worker, for tests that run against encryption.

Kept out of `tests/utils.py`: modules that define workflows import that one inside the sandbox,
which can't import the worker module.
"""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from typing import NamedTuple

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from mistralai.extra.workflows.encoding.config import PayloadEncryptionMode
from pydantic import SecretStr
from temporalio.converter import DataConverter

from mistralai.workflows.core.config.config import PayloadEncryptionConfig, config
from mistralai.workflows.core.temporal.payload_converter import MistralWorkflowsPayloadConverter
from mistralai.workflows.core.tracing._temporal_tracing_interceptor import TraceDataSerializer
from mistralai.workflows.core.worker import _build_worker_payload_encoding, _WorkerPayloadEncoding

TEST_MAIN_KEY = SecretStr(AESGCM.generate_key(bit_length=128).hex())
FULL = PayloadEncryptionConfig(mode=PayloadEncryptionMode.FULL, main_key=TEST_MAIN_KEY)


class WorkerEncoding(NamedTuple):
    payload_encoding: _WorkerPayloadEncoding
    data_converter: DataConverter


@contextlib.contextmanager
def worker_encoding(encryption_config: PayloadEncryptionConfig) -> Iterator[WorkerEncoding]:
    with pytest.MonkeyPatch.context() as monkeypatch:
        monkeypatch.setattr(config.worker, "temporal_payload_encryption", encryption_config)
        # The trace encoder is cached on first use; keep this config's encoder out of other tests.
        monkeypatch.setattr(TraceDataSerializer, "_trace_encoder", None)
        payload_encoding = _build_worker_payload_encoding(config.worker)
        yield WorkerEncoding(
            payload_encoding,
            DataConverter(
                payload_converter_class=MistralWorkflowsPayloadConverter,
                payload_codec=payload_encoding.payload_codec,
                failure_converter_class=payload_encoding.failure_converter,
            ),
        )
