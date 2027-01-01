"""Check the live runner's bucket guards and exact cleanup requests offline."""

import json
from unittest.mock import Mock, call

import boto3
import pytest
from botocore.exceptions import ClientError
from botocore.stub import Stubber

from s3_live import preflight, teardown, temporary_policy
from test_promote import policy_for

PREFIX = "lazaret-acceptance/" + "a" * 32 + "/"
BUCKET = "test-bucket"
LIST = {"Bucket": BUCKET, "Prefix": PREFIX}


def test_explicit_versions_and_upload_ids_only() -> None:
    client = boto3.client(
        "s3", region_name="us-west-2", aws_access_key_id="testing", aws_secret_access_key="testing"
    )
    obj = {"Key": PREFIX + "model/config.json", "VersionId": "version"}
    upload = {"Key": PREFIX + "model/weights", "UploadId": "upload"}
    with Stubber(client) as stub:
        stub.add_response("get_bucket_versioning", {"Status": "Enabled"}, {"Bucket": BUCKET})
        block = dict.fromkeys(
            ["BlockPublicPolicy", "BlockPublicAcls", "RestrictPublicBuckets", "IgnorePublicAcls"],
            True,
        )
        stub.add_response(
            "get_public_access_block", {"PublicAccessBlockConfiguration": block}, {"Bucket": BUCKET}
        )
        stub.add_client_error(
            "get_object_lock_configuration",
            service_error_code="ObjectLockConfigurationNotFoundError",
            http_status_code=404,
            expected_params={"Bucket": BUCKET},
        )
        stub.add_response("list_object_versions", {"Versions": [obj]}, LIST)
        stub.add_response("list_multipart_uploads", {"Uploads": [upload]}, LIST)
        stub.add_response("abort_multipart_upload", {}, {"Bucket": BUCKET, **upload})
        stub.add_response("delete_object", {}, {"Bucket": BUCKET, **obj})
        stub.add_response("list_object_versions", {}, LIST)
        stub.add_response("list_multipart_uploads", {}, LIST)
        preflight(client, BUCKET)
        teardown(client, BUCKET, PREFIX)
        stub.assert_no_pending_responses()


def test_bucket_safeguards() -> None:
    client = Mock()
    client.get_bucket_versioning.return_value = {}
    with pytest.raises(RuntimeError, match="versioned"):
        preflight(client, BUCKET)
    client.get_bucket_versioning.return_value = {"Status": "Enabled"}
    client.get_public_access_block.return_value = {"PublicAccessBlockConfiguration": {}}
    with pytest.raises(RuntimeError, match="public access"):
        preflight(client, BUCKET)
    client.get_public_access_block.return_value = {
        "PublicAccessBlockConfiguration": dict.fromkeys(
            ["BlockPublicPolicy", "BlockPublicAcls", "RestrictPublicBuckets", "IgnorePublicAcls"],
            True,
        )
    }
    with pytest.raises(RuntimeError, match="object lock"):
        preflight(client, BUCKET)


def test_live_policy_removal_precedes_object_cleanup() -> None:
    client = Mock()
    request = {"Bucket": BUCKET}
    policy = policy_for(BUCKET, PREFIX)
    client.get_bucket_policy.side_effect = [
        ClientError({"Error": {"Code": "NoSuchBucketPolicy"}}, "GetBucketPolicy"),
        {"Policy": policy},
    ]
    client.list_object_versions.side_effect = [
        {"Versions": [{"Key": PREFIX + "item", "VersionId": "v"}]},
        {},
    ]
    client.list_multipart_uploads.return_value = {}
    with temporary_policy(client, BUCKET, PREFIX):
        client.put_bucket_policy.assert_called_once_with(**request, Policy=policy)
    removal = client.mock_calls.index(call.delete_bucket_policy(**request))
    deletion = client.mock_calls.index(
        call.delete_object(**request, Key=PREFIX + "item", VersionId="v")
    )
    assert removal < deletion


def test_live_policy_refuses_to_replace_an_existing_policy() -> None:
    client = Mock()
    client.get_bucket_policy.return_value = {"Policy": json.dumps({"Statement": []})}
    with (
        pytest.raises(RuntimeError, match="without a bucket policy"),
        temporary_policy(client, BUCKET, PREFIX),
    ):
        pytest.fail("existing policy was accepted")
    client.put_bucket_policy.assert_not_called()
    client.delete_bucket_policy.assert_not_called()


def test_live_policy_leaves_an_unexpected_replacement_alone() -> None:
    client = Mock()
    client.get_bucket_policy.side_effect = [
        ClientError({"Error": {"Code": "NoSuchBucketPolicy"}}, "GetBucketPolicy"),
        {"Policy": json.dumps({"Statement": []})},
    ]
    with (
        pytest.raises(RuntimeError, match="changed during the run"),
        temporary_policy(client, BUCKET, PREFIX),
    ):
        pass
    client.delete_bucket_policy.assert_not_called()
    client.delete_object.assert_not_called()


@pytest.mark.parametrize(
    "listing",
    [
        {"Versions": [{"Key": "outside", "VersionId": "v"}]},
        {"Versions": [{"Key": PREFIX + "x", "VersionId": "null"}]},
        {"DeleteMarkers": [{"Key": PREFIX + "x"}]},
        {"IsTruncated": True},
    ],
)
def test_teardown_rejects_unexpected_inventory(listing: dict[str, object]) -> None:
    client = Mock()
    client.list_object_versions.return_value = listing
    client.list_multipart_uploads.return_value = {
        "Uploads": [{"Key": PREFIX + "x", "UploadId": "u"}]
    }
    with pytest.raises(RuntimeError):
        teardown(client, BUCKET, "")
    client.list_object_versions.assert_not_called()
    with pytest.raises(RuntimeError):
        teardown(client, BUCKET, PREFIX)
    client.delete_object.assert_not_called()
    client.abort_multipart_upload.assert_not_called()
