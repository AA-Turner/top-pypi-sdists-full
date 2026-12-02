# Mints a short-term AWS Bedrock bearer token from ambient AWS credentials, for
# the real-inference stress lane (the committee tests run on Bedrock models and
# read the token as PLATFORM_BEDROCK_KEY / AWS_BEARER_TOKEN_BEDROCK).
#
# CI dependency: invoked by .github/workflows/release-staging.yml
# (release-staging-real-models job) at job start —
#   PLATFORM_BEDROCK_KEY=$(uv run --with botocore python tests/real_models/mint_bedrock_token.py)
# with AWS_ACCESS_KEY_ID/SECRET (+ AWS_REGION) already in the environment via
# aws-actions/configure-aws-credentials. A developer can run it the same way
# against an AWS profile: AWS_PROFILE=cmpnd-org-account-dev AWS_REGION=us-east-1 …
#
# There is deliberately NO serve-side minting: serve never holds an AWS keypair
# for this. The token is derived at job start from the GitHub Actions AWS
# credentials and expires on its own (default 12h). See PR-296 comment thread.
"""Mint an AWS Bedrock bearer token (a "Bedrock API key") from ambient AWS creds.

litellm reads this straight from ``api_key`` for a ``bedrock/`` model (or from
``AWS_BEARER_TOKEN_BEDROCK`` in the environment), so no per-provider secret and
no ``api_base`` are needed. The token is a SigV4-presigned ``CallWithBearerToken``
URL, base64-encoded — the format AWS documents for Bedrock API keys.
"""

from __future__ import annotations

import base64
import os

import botocore.auth
import botocore.awsrequest
import botocore.session

# The presign is region-signed; litellm must call Bedrock in the SAME region, or
# it surfaces as an auth failure ("API Key is valid"), not a region error.
DEFAULT_REGION = "us-east-1"
# Bedrock caps short-term keys at 12h; set the expiry at mint time.
MAX_EXPIRES_SECONDS = 43200


def mint_bedrock_token(region: str, expires: int = MAX_EXPIRES_SECONDS) -> str:
    creds = botocore.session.Session().get_credentials()
    if creds is None:
        raise SystemExit("no AWS credentials in the ambient chain (configure-aws-credentials / AWS_PROFILE)")
    frozen = creds.get_frozen_credentials()
    request = botocore.awsrequest.AWSRequest(
        method="POST", url="https://bedrock.amazonaws.com/?Action=CallWithBearerToken"
    )
    botocore.auth.SigV4QueryAuth(frozen, "bedrock", region, expires=expires).add_auth(request)
    # Strip the scheme and append the required &Version=1, then base64-encode.
    presigned = request.url
    assert presigned is not None  # SigV4QueryAuth.add_auth always sets the presigned URL
    token_url = presigned.split("://", 1)[1] + "&Version=1"
    return "bedrock-api-key-" + base64.b64encode(token_url.encode()).decode()


def _region() -> str:
    return os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or DEFAULT_REGION


def _bedrock_reachable(region: str) -> bool:
    """One tiny InvokeModel against a cheap model, to confirm the ambient
    principal actually has ``bedrock:InvokeModel`` (+ quota) before we hand a
    token to the test lane. Lets CI wire this up before the IAM grant lands: no
    access -> no token exported -> the committee tests skip rather than fail."""
    import boto3  # lazy: only --verify needs boto3; the plain mint path is botocore-only

    try:
        boto3.client("bedrock-runtime", region_name=region).converse(
            modelId="us.amazon.nova-micro-v1:0",
            messages=[{"role": "user", "content": [{"text": "hi"}]}],
            inferenceConfig={"maxTokens": 5},
        )
        return True
    except Exception as exc:  # noqa: BLE001 — any failure means "don't use Bedrock here"
        import sys

        msg = f"::warning::Bedrock unavailable ({type(exc).__name__}); committee stress tests will skip"
        print(msg, file=sys.stderr)
        return False


if __name__ == "__main__":
    import sys

    region = _region()
    if "--verify" in sys.argv[1:] and not _bedrock_reachable(region):
        raise SystemExit(1)
    print(mint_bedrock_token(region))
