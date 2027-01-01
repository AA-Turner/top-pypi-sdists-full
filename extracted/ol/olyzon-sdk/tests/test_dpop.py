"""DPoP values both SDKs compute alike (`sdk/fixtures/dpop.json`), a proof's
claims, and where a key comes from: the fake platform (tests/fake_platform.py)
verifies whole proofs."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from olyzon._core.dpop import UNSIGNED, DpopKey, forwarded_hash, htu, jwk_thumbprint, sha256
from olyzon._core.session import UserClient

from .fake_platform import decode_jwt

FIXTURES = json.loads((Path(__file__).parents[2] / "fixtures" / "dpop.json").read_text("utf-8"))


def test_shared_values() -> None:
    for case in FIXTURES["sha256"]:
        assert sha256(case["input"]) == case["output"], case["input"]
    for case in FIXTURES["htu"]:
        assert htu(case["url"]) == case["htu"]
    assert jwk_thumbprint(FIXTURES["thumbprint"]["jwk"]) == FIXTURES["thumbprint"]["jkt"]
    forwarded = FIXTURES["forwarded"]
    assert forwarded_hash(forwarded["session"], forwarded["proof"]) == forwarded["obo"]


def test_a_proof_carries_only_the_claims_it_is_given() -> None:
    key = DpopKey()
    bare = decode_jwt(key.proof("post", "https://sts.us.stg.api.olyzon.ai/oauth/token?a=1"))
    assert bare["htm"] == "POST"
    assert bare["htq"] == sha256("a=1")
    assert bare["hbd"] == sha256(b"")
    assert not {"ath", "nonce", "obo"} & bare.keys()
    full = decode_jwt(key.proof("GET", "https://x/y", access_token="tok", nonce="n", obo="o"))
    assert (full["ath"], full["nonce"], full["obo"]) == (sha256("tok"), "n", "o")


def test_hbd_is_a_bodys_hash_and_none_when_it_is_unsigned() -> None:
    key = DpopKey()
    for case in FIXTURES["bodies"]:
        body = UNSIGNED if case.get("unsigned") else case["body"].encode()
        claims = decode_jwt(key.proof("PUT", "https://x/v1/profile/image", body))
        assert claims.get("hbd") == case["hbd"], case["description"]


def test_each_key_is_drawn_from_the_kernel_even_when_openssls_generator_repeats(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """On AgentCore Runtime V2, every session starts from one memory snapshot of the agent,
    and the OpenSSL that `cryptography` bundles repeats what it draws in each one: a key
    drawn from it would be every session's."""
    repeated = ec.generate_private_key(ec.SECP256R1())
    monkeypatch.setattr(ec, "generate_private_key", lambda *_args, **_kwargs: repeated)
    assert DpopKey().jkt != DpopKey().jkt


@pytest.mark.parametrize(
    "case", FIXTURES["keys"], ids=[case["description"] for case in FIXTURES["keys"]]
)
def test_the_key_40_random_bytes_give(
    monkeypatch: pytest.MonkeyPatch, case: dict[str, Any]
) -> None:
    """d = (c mod (n - 1)) + 1, from the kernel's bytes (`os.urandom`)."""
    seed = bytes.fromhex(case["seed"])
    monkeypatch.setattr(os, "urandom", lambda _size: seed)
    assert DpopKey().public_jwk == case["jwk"]


def test_a_client_draws_its_key_when_first_used_not_when_made(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A client made before the snapshot (at import) still has a key of its own in each
    session restored from it."""
    user = UserClient("https://sts.us.stg.api.olyzon.ai", lambda: "clerk-token")
    first = FIXTURES["keys"][0]
    monkeypatch.setattr(os, "urandom", lambda _size: bytes.fromhex(first["seed"]))
    assert user.key.public_jwk == first["jwk"]
