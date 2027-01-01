"""The proof of this host's AWS role, for litellm.

litellm signs in to Anthropic with a proof of identity in place of a key: it trades the proof for a sign-in, keeps that, and
renews it when a call needs it. It asks Google, Azure and GitHub for their proofs, and not AWS. `proof` does that. litellm
calls it inside each exchange, so nothing here keeps a proof or a sign-in.
"""
from __future__ import annotations

from typing import Protocol, cast

from krepis.safe_errors import failure

from .serve import log
from .settings import AWS_PROOF


class _Sts(Protocol):
    def get_web_identity_token(self, *, Audience: list[str], SigningAlgorithm: str, DurationSeconds: int) -> dict[str, str]: ...


def _sts() -> _Sts:
    import boto3  # pyright: ignore[reportMissingTypeStubs]
    from botocore.config import Config  # pyright: ignore[reportMissingTypeStubs]

    # A new session each time: one that found no credentials would go on without them.
    return cast(_Sts, boto3.Session().client("sts", config=Config(connect_timeout=5, read_timeout=5)))  # pyright: ignore[reportUnknownMemberType]


def proof(reference: str) -> str | None:
    """What litellm's own reader gives, and for `oidc/aws/<audience>` AWS's signed statement of this host's role."""
    if not reference.startswith(AWS_PROOF):
        from litellm.secret_managers.main import get_secret_str  # pyright: ignore[reportMissingTypeStubs]

        return get_secret_str(reference)
    try:
        # A proof may not outlive the credentials of the role, and a host gets new ones five minutes before the old ones end.
        return _sts().get_web_identity_token(Audience=[reference.removeprefix(AWS_PROOF)], SigningAlgorithm="RS256",
                                             DurationSeconds=300)["WebIdentityToken"]
    except Exception as error:
        log("prove_identity", "aws", "failed", reason=failure(error))  # litellm says only that it could not read one
        raise


def install() -> None:
    """litellm's engine takes a reader, but litellm makes the one that its calls use at its import. If a later litellm has
    another name for it, each call is refused with `Unsupported OIDC provider`, and the hourly probe of the models says so."""
    from litellm.llms.base_llm.auth.token_exchange import default_token_exchange_engine

    setattr(default_token_exchange_engine, "_assertion_reader", proof)
