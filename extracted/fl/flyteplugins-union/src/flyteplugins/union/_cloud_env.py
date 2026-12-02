"""Names the cloud SDKs and object-store clients agree on, and the helpers that use them.

Nothing heavy is imported at module top, so anything can import this, including
CLI entry points that ``flyte --help`` loads, and both the library (``remote``,
``io``) and the CLI share one implementation.
"""

from __future__ import annotations

import os
import urllib.error
import urllib.request
from typing import Optional

# EC2 IMDS and the GCE metadata server share this link-local address. Object-store
# clients fall back to it when the environment holds no credentials.
METADATA_HOST = "169.254.169.254"
METADATA_PORT = 80

S3_SCHEME = "s3://"
GCS_SCHEMES = ("gs://", "gcs://")

# What `aws configure export-credentials` resolves a profile into, and the only
# form Rust object_store (and so obstore) reads from the environment.
AWS_CREDENTIAL_KEYS = ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN")

# Credentials already present in the environment, each as the variables that must
# all be set. Static keys (a task pod, an exported shell, propeller's FLYTE_AWS_*),
# then the identities object_store reads and refreshes itself: IRSA, EKS Pod
# Identity, ECS.
AWS_AMBIENT_CREDENTIALS = (
    ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"),
    ("FLYTE_AWS_ACCESS_KEY_ID", "FLYTE_AWS_SECRET_ACCESS_KEY"),
    ("AWS_WEB_IDENTITY_TOKEN_FILE",),
    ("AWS_CONTAINER_CREDENTIALS_FULL_URI",),
    ("AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",),
)

# S3 names a bucket's region in this header on any answer, a 403 included.
_S3_GLOBAL_HOST = "s3.amazonaws.com"
_REGION_HEADER = "x-amz-bucket-region"
_REGION_PROBE_SECONDS = 10

# Every AWS client reads one of these; setting both keeps them from disagreeing.
AWS_REGION_VARS = ("AWS_REGION", "AWS_DEFAULT_REGION")

# Where the AWS CLI keeps profiles, and the variables that move them.
AWS_CONFIG_FILE_VAR = "AWS_CONFIG_FILE"
AWS_CREDENTIALS_FILE_VAR = "AWS_SHARED_CREDENTIALS_FILE"
AWS_DEFAULT_CONFIG_DIR = ".aws"

# Application Default Credentials: an explicit key file, or what
# `gcloud auth application-default login` writes under the gcloud config dir.
GCP_CREDENTIALS_VAR = "GOOGLE_APPLICATION_CREDENTIALS"
GCP_CONFIG_DIR_VAR = "CLOUDSDK_CONFIG"
GCP_DEFAULT_CONFIG_DIR = (".config", "gcloud")
GCP_ADC_FILENAME = "application_default_credentials.json"


def s3_bucket(uri: str) -> Optional[str]:
    """The bucket name of an ``s3://`` URI, or ``None`` for anything else."""
    if not uri.startswith(S3_SCHEME):
        return None
    return uri[len(S3_SCHEME) :].split("/", 1)[0] or None


def region_configured() -> bool:
    return any(os.environ.get(var) for var in AWS_REGION_VARS)


def align_region(region: Optional[str]) -> None:
    """Put ``region`` where every AWS client in this process will read it.

    Several clients resolve the region independently in one command (obstore
    for the index, flyte.storage for uploads, the juicefs client for data), and
    each defaults to us-east-1. A variable already set was chosen deliberately
    and is kept; each is filled independently so the two never disagree.
    """
    if not region:
        return
    for var in AWS_REGION_VARS:
        if not os.environ.get(var):
            os.environ[var] = region


def region_for(uri: str) -> Optional[str]:
    """The region of ``uri``'s S3 bucket, asked of S3 itself, or ``None``.

    Needs no credentials, which matters for a locator: a volume records its
    region inside its metadata object, so reading that object needs the region
    the object would have told us. Skipped when a region is already configured.
    """
    bucket = s3_bucket(uri)
    if not bucket or region_configured():
        return None
    return bucket_region(bucket)


def bucket_region(bucket: str) -> Optional[str]:
    """The region an S3 bucket lives in, or ``None``.

    S3 returns ``x-amz-bucket-region`` even on a 403, so this needs no
    credentials — which is what makes it usable before anything has been
    configured. That matters for reading a volume by locator: the region is
    needed to fetch the metadata object, and the region is recorded *inside*
    the metadata object, so without this the only way out is to make the user
    say it.

    Never raises: a probe that fails just means the caller carries on with
    whatever it had.
    """
    try:
        req = urllib.request.Request(f"https://{bucket}.{_S3_GLOBAL_HOST}", method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=_REGION_PROBE_SECONDS) as r:
                return r.headers.get(_REGION_HEADER)
        except urllib.error.HTTPError as e:
            # 403 without credentials is the expected answer, and it still
            # carries the header — which is the whole point.
            return e.headers.get(_REGION_HEADER)
    except Exception:
        return None
