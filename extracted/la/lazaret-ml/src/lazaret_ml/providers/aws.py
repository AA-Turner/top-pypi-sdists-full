"""AWS: S3 as the trusted bucket, and EC2 instances for the GPU test and the remote
sandbox.

S3
--

S3 enforces write-once itself: versioning, object lock with a default retention rule,
``If-None-Match: *`` on every write, and a bucket policy that refuses other writes (see
:class:`lazaret_ml.trust.bucket.S3Bucket`). SHA-256 checksums are checked by S3 on upload
and read back with ``HeadObject``.

Credentials come from ``AWS_ACCESS_KEY_ID`` / ``AWS_SECRET_ACCESS_KEY`` when set, else the
machine's own (an instance role, a profile); with ``storage.promote_role_arn`` the role is
assumed first.
"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from lazaret_ml.gpu.machine import GpuSetupError
from lazaret_ml.trust.bucket import BucketError, S3Bucket, bucket_and_prefix, reason

if TYPE_CHECKING:
    from lazaret_ml.config import AwsMachine, Secrets, StorageConfig

# The Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 22.04), latest, per region.
DLAMI_PARAMETER = (
    "/aws/service/deeplearning/ami/x86_64/base-oss-nvidia-driver-gpu-ubuntu-22.04/latest/ami-id"
)
DEFAULT_HOST_MANAGEMENT = "/ssm/managed-instance/default-ec2-instance-management-role"
# Canonical's Ubuntu 24.04 server AMI, latest, per region.
UBUNTU_PARAMETER = (
    "/aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id"
)


def _keys(secrets: Secrets) -> dict[str, str]:
    if secrets.is_set("AWS_ACCESS_KEY_ID") and secrets.is_set("AWS_SECRET_ACCESS_KEY"):
        return {
            "aws_access_key_id": secrets.get("AWS_ACCESS_KEY_ID") or "",
            "aws_secret_access_key": secrets.get("AWS_SECRET_ACCESS_KEY") or "",
        }
    return {}


def _boto3() -> Any:  # noqa: ANN401 - boto3 is untyped
    try:
        import boto3
    except ImportError:
        raise BucketError("boto3 is not installed; install lazaret-ml[promote]") from None
    return boto3


def client(region: str | None, secrets: Secrets) -> Any:  # noqa: ANN401
    """A plain S3 client: the given keys, else the machine's credentials."""
    boto3 = _boto3()
    try:
        return boto3.Session(region_name=region, **_keys(secrets)).client("s3")
    except Exception as exc:
        raise BucketError(f"cannot open S3: {reason(exc)}") from None


def object_store(storage: StorageConfig, secrets: Secrets) -> S3Bucket:
    boto3 = _boto3()
    bucket, prefix = bucket_and_prefix(storage.trusted_bucket)
    try:
        session = boto3.Session(region_name=storage.region, **_keys(secrets))
        if storage.promote_role_arn:
            creds = session.client("sts").assume_role(
                RoleArn=storage.promote_role_arn, RoleSessionName="lazaret-promote"
            )["Credentials"]
            session = boto3.Session(
                region_name=storage.region,
                aws_access_key_id=creds["AccessKeyId"],
                aws_secret_access_key=creds["SecretAccessKey"],
                aws_session_token=creds["SessionToken"],
            )
        s3 = session.client("s3")
    except Exception as exc:
        raise BucketError(f"cannot get credentials for the bucket: {reason(exc)}") from None
    return S3Bucket(s3, bucket, prefix, storage.require_object_lock)


class Ec2Machines:
    """EC2 instances for one job: a GPU for step 6, or a CPU machine for the sandbox.

    Credentials are this machine's AWS credentials (a profile, ``AWS_PROFILE``, or the
    environment). The launch attaches no IAM instance profile. The instance terminates
    itself when it shuts down, and its disk goes with it.
    """

    def __init__(
        self,
        config: AwsMachine,
        ec2: Any = None,  # noqa: ANN401
        ssm: Any = None,  # noqa: ANN401
        ami_parameter: str = DLAMI_PARAMETER,
        purpose: str = "gpu-test",
    ) -> None:
        self.config = config
        self.ami_parameter = ami_parameter
        self.purpose = purpose
        self.ssh_user = config.ssh_user
        if ec2 is None or ssm is None:
            try:
                session = _boto3().Session(region_name=config.region)
                ec2 = ec2 or session.client("ec2")
                ssm = ssm or session.client("ssm")
            except BucketError as exc:
                raise GpuSetupError(str(exc)) from None
        self.ec2 = ec2
        self.ssm = ssm

    def require_gpu_count(self, count: int) -> None:
        from lazaret_ml.gpu.provisioning import GpuCapacityUnavailable

        try:
            result = self.ec2.describe_instance_types(InstanceTypes=[self.config.instance_type])
            types = result["InstanceTypes"]
            devices = types[0].get("GpuInfo", {}).get("Gpus", []) if types else []
            available = sum(gpu["Count"] for gpu in devices if gpu["Manufacturer"] == "NVIDIA")
        except Exception:
            raise GpuSetupError("cannot verify the EC2 instance type GPU count") from None
        if available != count:
            raise GpuCapacityUnavailable(count, "aws")

    def create(self, name: str, user_data: str) -> str:
        if self.purpose == "gpu-test":
            try:
                setting = self.ssm.get_service_setting(SettingId=DEFAULT_HOST_MANAGEMENT)[
                    "ServiceSetting"
                ]
                disabled = setting["Status"] == "Default" and setting["SettingValue"] == ""
            except Exception:
                raise GpuSetupError(
                    "cannot verify AWS Systems Manager host management is disabled"
                ) from None
            if not disabled:
                raise GpuSetupError(
                    "disable AWS Systems Manager Default Host Management for GPU rentals"
                )
        ami = (
            self.config.ami or self.ssm.get_parameter(Name=self.ami_parameter)["Parameter"]["Value"]
        )
        image = self.ec2.describe_images(ImageIds=[ami])["Images"][0]
        interface: dict[str, Any] = {
            "DeviceIndex": 0,
            "AssociatePublicIpAddress": True,
            "Groups": [self.config.security_group_id],
            "DeleteOnTermination": True,
        }
        if self.config.subnet_id:
            interface["SubnetId"] = self.config.subnet_id
        done = self.ec2.run_instances(
            ImageId=ami,
            InstanceType=self.config.instance_type,
            MinCount=1,
            MaxCount=1,
            UserData=user_data,
            InstanceInitiatedShutdownBehavior="terminate",
            MetadataOptions={
                "HttpTokens": "required",
                "HttpEndpoint": "enabled",
                **(
                    {
                        "HttpPutResponseHopLimit": 1,
                        "HttpProtocolIpv6": "disabled",
                        "InstanceMetadataTags": "disabled",
                    }
                    if self.purpose == "gpu-test"
                    else {}
                ),
            },
            NetworkInterfaces=[interface],
            BlockDeviceMappings=[
                {
                    "DeviceName": image["RootDeviceName"],
                    "Ebs": {
                        "VolumeSize": self.config.disk_gb,
                        "VolumeType": "gp3",
                        "DeleteOnTermination": True,
                    },
                }
            ],
            TagSpecifications=[
                {
                    "ResourceType": "instance",
                    "Tags": [
                        {"Key": "Name", "Value": name},
                        {"Key": "lazaret", "Value": self.purpose},
                    ],
                }
            ],
        )
        return str(done["Instances"][0]["InstanceId"])

    def seal_gpu_metadata(self, machine_id: str) -> None:
        """Close IMDS after cloud-init and confirm the isolation from the controller."""
        try:
            self.ec2.modify_instance_metadata_options(
                InstanceId=machine_id, HttpEndpoint="disabled"
            )
            deadline = time.monotonic() + 60
            while time.monotonic() < deadline:
                found = self.ec2.describe_instances(InstanceIds=[machine_id])
                instance = found["Reservations"][0]["Instances"][0]
                if instance.get("InstanceId") != machine_id:
                    raise GpuSetupError("cannot verify the AWS GPU VM identity")
                if instance.get("IamInstanceProfile") is not None:
                    raise GpuSetupError("cannot verify AWS GPU VM without an IAM instance profile")
                options = instance["MetadataOptions"]
                if (
                    options.get("State") == "applied"
                    and options.get("HttpEndpoint") == "disabled"
                    and options.get("HttpTokens") == "required"
                ):
                    return
                time.sleep(2)
        except GpuSetupError:
            raise
        except Exception:
            raise GpuSetupError("cannot disable or verify AWS GPU VM metadata access") from None
        raise GpuSetupError("AWS GPU VM metadata access did not reach the required state")

    def address(self, machine_id: str) -> str | None:
        found = self.ec2.describe_instances(InstanceIds=[machine_id])
        instance = found["Reservations"][0]["Instances"][0]
        if instance.get("State", {}).get("Name") != "running":
            return None
        address = instance.get("PublicIpAddress")
        return str(address) if address else None

    def find_sandbox(self, name: str) -> tuple[str, str] | None:
        pages = self.ec2.get_paginator("describe_instances").paginate(
            Filters=[{"Name": "tag:Name", "Values": [name]}]
        )
        match = None
        for page in pages:
            for reservation in page["Reservations"]:
                for instance in reservation["Instances"]:
                    tags = {tag["Key"]: tag["Value"] for tag in instance["Tags"]}
                    state = instance["State"]["Name"]
                    if state == "terminated":
                        continue
                    if (
                        match is not None
                        or tags.get("Name") != name
                        or tags.get("lazaret") != "sandbox"
                        or state not in ("pending", "running", "stopping", "stopped")
                        or not instance["InstanceId"].startswith("i-")
                    ):
                        raise ValueError("unverified EC2 sandbox")
                    match = (str(instance["InstanceId"]), str(state))
        return match

    def destroy(self, machine_id: str) -> None:
        self.ec2.terminate_instances(InstanceIds=[machine_id])
