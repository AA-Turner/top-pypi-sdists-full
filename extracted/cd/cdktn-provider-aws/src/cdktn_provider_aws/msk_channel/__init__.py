r'''
# `aws_msk_channel`

Refer to the Terraform Registry for docs: [`aws_msk_channel`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel).
'''
from __future__ import annotations

from pkgutil import extend_path
__path__ = extend_path(__path__, __name__)

import abc
import builtins
import datetime
import enum
import typing

import jsii
import publication
import typing_extensions

from jsii._type_checking import cached_type_hints, check_type


from .._jsii import *

class _LazyImport:
    def __init__(self, module_name: str) -> None:
        self._module_name = module_name
        self._module: typing.Any = None
    def __getattr__(self, name: str) -> typing.Any:
        if self._module is None:
            import importlib
            self._module = importlib.import_module(self._module_name)
        return getattr(self._module, name)

if typing.TYPE_CHECKING:

    import cdktn as _cdktn_78ede62e
    import constructs as _constructs_77d1e7e8
else:

    _cdktn_78ede62e = _LazyImport("cdktn")
    _constructs_77d1e7e8 = _LazyImport("constructs")


class MskChannel(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannel",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel aws_msk_channel}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        channel_name: builtins.str,
        cluster_arn: builtins.str,
        encryption_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelEncryptionConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        iceberg_destination: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestination", typing.Dict[builtins.str, typing.Any]]]]] = None,
        logging_info: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfo", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        s3_destination: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelS3Destination", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["MskChannelTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        topic_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelTopicConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel aws_msk_channel} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param channel_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#channel_name MskChannel#channel_name}.
        :param cluster_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#cluster_arn MskChannel#cluster_arn}.
        :param encryption_configuration: encryption_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#encryption_configuration MskChannel#encryption_configuration}
        :param iceberg_destination: iceberg_destination block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#iceberg_destination MskChannel#iceberg_destination}
        :param logging_info: logging_info block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#logging_info MskChannel#logging_info}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#region MskChannel#region}
        :param s3_destination: s3_destination block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#s3_destination MskChannel#s3_destination}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#tags MskChannel#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#timeouts MskChannel#timeouts}
        :param topic_configuration: topic_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#topic_configuration MskChannel#topic_configuration}
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d4b275e4a6c1fe81b0050d7eb2f98b1f4993ee0cd3d4e0ee6e22092e96fdab9)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = MskChannelConfig(
            channel_name=channel_name,
            cluster_arn=cluster_arn,
            encryption_configuration=encryption_configuration,
            iceberg_destination=iceberg_destination,
            logging_info=logging_info,
            region=region,
            s3_destination=s3_destination,
            tags=tags,
            timeouts=timeouts,
            topic_configuration=topic_configuration,
            connection=connection,
            count=count,
            depends_on=depends_on,
            for_each=for_each,
            lifecycle=lifecycle,
            provider=provider,
            provisioners=provisioners,
        )

        jsii.create(self.__class__, self, [scope, id, config])

    @jsii.member(jsii_name="generateConfigForImport")
    @builtins.classmethod
    def generate_config_for_import(
        cls,
        scope: "_constructs_77d1e7e8.Construct",
        import_to_id: builtins.str,
        import_from_id: builtins.str,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
    ) -> "_cdktn_78ede62e.ImportableResource":
        '''Generates CDKTN code for importing a MskChannel resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the MskChannel to import.
        :param import_from_id: The id of the existing MskChannel that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the MskChannel to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__78f5511c86089f364ee1c0c86b8d9654fe8c5f6146a3bbb36bb801d7b38f6f06)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putEncryptionConfiguration")
    def put_encryption_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelEncryptionConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c001b64d2edd0afe6ed8c6719a9f7663601239f280fd07519348ae26e723abed)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEncryptionConfiguration", [value]))

    @jsii.member(jsii_name="putIcebergDestination")
    def put_iceberg_destination(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestination", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00850261ee623c6ae9e7efbbdaf94f68265413b383f9dc6ea4b4a84323f52f5d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIcebergDestination", [value]))

    @jsii.member(jsii_name="putLoggingInfo")
    def put_logging_info(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfo", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__72f83b89a0768617e98e9d8da979177646f17a36e866592acc8f8248238837a0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLoggingInfo", [value]))

    @jsii.member(jsii_name="putS3Destination")
    def put_s3_destination(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelS3Destination", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7378097acc4976b0a45bd55c3fd99b0ba7f689b2a10f7919c5db2b07f7cb3253)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putS3Destination", [value]))

    @jsii.member(jsii_name="putTimeouts")
    def put_timeouts(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#create MskChannel#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#delete MskChannel#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#update MskChannel#update}
        '''
        value = MskChannelTimeouts(create=create, delete=delete, update=update)

        return typing.cast(None, jsii.invoke(self, "putTimeouts", [value]))

    @jsii.member(jsii_name="putTopicConfiguration")
    def put_topic_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelTopicConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2b7f0e34d9a9891d260754d27f889ed8de64da196eadd6c929a765793767211e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTopicConfiguration", [value]))

    @jsii.member(jsii_name="resetEncryptionConfiguration")
    def reset_encryption_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEncryptionConfiguration", []))

    @jsii.member(jsii_name="resetIcebergDestination")
    def reset_iceberg_destination(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIcebergDestination", []))

    @jsii.member(jsii_name="resetLoggingInfo")
    def reset_logging_info(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLoggingInfo", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetS3Destination")
    def reset_s3_destination(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3Destination", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

    @jsii.member(jsii_name="resetTimeouts")
    def reset_timeouts(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeouts", []))

    @jsii.member(jsii_name="resetTopicConfiguration")
    def reset_topic_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTopicConfiguration", []))

    @jsii.member(jsii_name="synthesizeAttributes")
    def _synthesize_attributes(self) -> typing.Mapping[builtins.str, typing.Any]:
        return typing.cast(typing.Mapping[builtins.str, typing.Any], jsii.invoke(self, "synthesizeAttributes", []))

    @jsii.member(jsii_name="synthesizeHclAttributes")
    def _synthesize_hcl_attributes(self) -> typing.Mapping[builtins.str, typing.Any]:
        return typing.cast(typing.Mapping[builtins.str, typing.Any], jsii.invoke(self, "synthesizeHclAttributes", []))

    @jsii.python.classproperty
    @jsii.member(jsii_name="tfResourceType")
    @builtins.classmethod
    def TF_RESOURCE_TYPE(cls) -> builtins.str:
        return typing.cast(builtins.str, jsii.sget(cls, "tfResourceType"))

    @builtins.property
    @jsii.member(jsii_name="arn")
    def arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "arn"))

    @builtins.property
    @jsii.member(jsii_name="destinationType")
    def destination_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "destinationType"))

    @builtins.property
    @jsii.member(jsii_name="encryptionConfiguration")
    def encryption_configuration(self) -> "MskChannelEncryptionConfigurationList":
        return typing.cast("MskChannelEncryptionConfigurationList", jsii.get(self, "encryptionConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="icebergDestination")
    def iceberg_destination(self) -> "MskChannelIcebergDestinationList":
        return typing.cast("MskChannelIcebergDestinationList", jsii.get(self, "icebergDestination"))

    @builtins.property
    @jsii.member(jsii_name="loggingInfo")
    def logging_info(self) -> "MskChannelLoggingInfoList":
        return typing.cast("MskChannelLoggingInfoList", jsii.get(self, "loggingInfo"))

    @builtins.property
    @jsii.member(jsii_name="s3Destination")
    def s3_destination(self) -> "MskChannelS3DestinationList":
        return typing.cast("MskChannelS3DestinationList", jsii.get(self, "s3Destination"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="timeouts")
    def timeouts(self) -> "MskChannelTimeoutsOutputReference":
        return typing.cast("MskChannelTimeoutsOutputReference", jsii.get(self, "timeouts"))

    @builtins.property
    @jsii.member(jsii_name="topicConfiguration")
    def topic_configuration(self) -> "MskChannelTopicConfigurationList":
        return typing.cast("MskChannelTopicConfigurationList", jsii.get(self, "topicConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="channelNameInput")
    def channel_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "channelNameInput"))

    @builtins.property
    @jsii.member(jsii_name="clusterArnInput")
    def cluster_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "clusterArnInput"))

    @builtins.property
    @jsii.member(jsii_name="encryptionConfigurationInput")
    def encryption_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelEncryptionConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelEncryptionConfiguration"]]], jsii.get(self, "encryptionConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="icebergDestinationInput")
    def iceberg_destination_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestination"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestination"]]], jsii.get(self, "icebergDestinationInput"))

    @builtins.property
    @jsii.member(jsii_name="loggingInfoInput")
    def logging_info_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfo"]]], jsii.get(self, "loggingInfoInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="s3DestinationInput")
    def s3_destination_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3Destination"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3Destination"]]], jsii.get(self, "s3DestinationInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="timeoutsInput")
    def timeouts_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTimeouts"]], jsii.get(self, "timeoutsInput"))

    @builtins.property
    @jsii.member(jsii_name="topicConfigurationInput")
    def topic_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfiguration"]]], jsii.get(self, "topicConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="channelName")
    def channel_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "channelName"))

    @channel_name.setter
    def channel_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c022c414c06c3a4b8f7ec98f7f9d463168469b068c533ec36347401238640e4e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "channelName", value)

    @builtins.property
    @jsii.member(jsii_name="clusterArn")
    def cluster_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "clusterArn"))

    @cluster_arn.setter
    def cluster_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__780ec2a32cb81a3946e13770778aa43a30a64d0eb40d376f600e025adafff35a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "clusterArn", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d4eb1030fbe8c394c378797d44597f94a921ee772df8b7625001ba3980659c7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c6fff9cbfdaf0ff81a57d42164059892e5c50fdc7d658e59749563140169cef9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "channel_name": "channelName",
        "cluster_arn": "clusterArn",
        "encryption_configuration": "encryptionConfiguration",
        "iceberg_destination": "icebergDestination",
        "logging_info": "loggingInfo",
        "region": "region",
        "s3_destination": "s3Destination",
        "tags": "tags",
        "timeouts": "timeouts",
        "topic_configuration": "topicConfiguration",
    },
)
class MskChannelConfig(_cdktn_78ede62e.TerraformMetaArguments):
    def __init__(
        self,
        *,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
        channel_name: builtins.str,
        cluster_arn: builtins.str,
        encryption_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelEncryptionConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        iceberg_destination: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestination", typing.Dict[builtins.str, typing.Any]]]]] = None,
        logging_info: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfo", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        s3_destination: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelS3Destination", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["MskChannelTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        topic_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelTopicConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param channel_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#channel_name MskChannel#channel_name}.
        :param cluster_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#cluster_arn MskChannel#cluster_arn}.
        :param encryption_configuration: encryption_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#encryption_configuration MskChannel#encryption_configuration}
        :param iceberg_destination: iceberg_destination block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#iceberg_destination MskChannel#iceberg_destination}
        :param logging_info: logging_info block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#logging_info MskChannel#logging_info}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#region MskChannel#region}
        :param s3_destination: s3_destination block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#s3_destination MskChannel#s3_destination}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#tags MskChannel#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#timeouts MskChannel#timeouts}
        :param topic_configuration: topic_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#topic_configuration MskChannel#topic_configuration}
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if isinstance(timeouts, dict):
            timeouts = MskChannelTimeouts(**timeouts)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ed37a523afb72b427664a15c9b5f1f510dd91f6cdba61518aa0a500566a24d1e)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument channel_name", value=channel_name, expected_type=type_hints["channel_name"])
            check_type(argname="argument cluster_arn", value=cluster_arn, expected_type=type_hints["cluster_arn"])
            check_type(argname="argument encryption_configuration", value=encryption_configuration, expected_type=type_hints["encryption_configuration"])
            check_type(argname="argument iceberg_destination", value=iceberg_destination, expected_type=type_hints["iceberg_destination"])
            check_type(argname="argument logging_info", value=logging_info, expected_type=type_hints["logging_info"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument s3_destination", value=s3_destination, expected_type=type_hints["s3_destination"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
            check_type(argname="argument timeouts", value=timeouts, expected_type=type_hints["timeouts"])
            check_type(argname="argument topic_configuration", value=topic_configuration, expected_type=type_hints["topic_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "channel_name": channel_name,
            "cluster_arn": cluster_arn,
        }
        if connection is not None:
            self._values["connection"] = connection
        if count is not None:
            self._values["count"] = count
        if depends_on is not None:
            self._values["depends_on"] = depends_on
        if for_each is not None:
            self._values["for_each"] = for_each
        if lifecycle is not None:
            self._values["lifecycle"] = lifecycle
        if provider is not None:
            self._values["provider"] = provider
        if provisioners is not None:
            self._values["provisioners"] = provisioners
        if encryption_configuration is not None:
            self._values["encryption_configuration"] = encryption_configuration
        if iceberg_destination is not None:
            self._values["iceberg_destination"] = iceberg_destination
        if logging_info is not None:
            self._values["logging_info"] = logging_info
        if region is not None:
            self._values["region"] = region
        if s3_destination is not None:
            self._values["s3_destination"] = s3_destination
        if tags is not None:
            self._values["tags"] = tags
        if timeouts is not None:
            self._values["timeouts"] = timeouts
        if topic_configuration is not None:
            self._values["topic_configuration"] = topic_configuration

    @builtins.property
    def connection(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", "_cdktn_78ede62e.WinrmProvisionerConnection"]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("connection")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", "_cdktn_78ede62e.WinrmProvisionerConnection"]], result)

    @builtins.property
    def count(
        self,
    ) -> typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("count")
        return typing.cast(typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]], result)

    @builtins.property
    def depends_on(
        self,
    ) -> typing.Optional[typing.List["_cdktn_78ede62e.ITerraformDependable"]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("depends_on")
        return typing.cast(typing.Optional[typing.List["_cdktn_78ede62e.ITerraformDependable"]], result)

    @builtins.property
    def for_each(self) -> typing.Optional["_cdktn_78ede62e.ITerraformIterator"]:
        '''
        :stability: experimental
        '''
        result = self._values.get("for_each")
        return typing.cast(typing.Optional["_cdktn_78ede62e.ITerraformIterator"], result)

    @builtins.property
    def lifecycle(
        self,
    ) -> typing.Optional["_cdktn_78ede62e.TerraformResourceLifecycle"]:
        '''
        :stability: experimental
        '''
        result = self._values.get("lifecycle")
        return typing.cast(typing.Optional["_cdktn_78ede62e.TerraformResourceLifecycle"], result)

    @builtins.property
    def provider(self) -> typing.Optional["_cdktn_78ede62e.TerraformProvider"]:
        '''
        :stability: experimental
        '''
        result = self._values.get("provider")
        return typing.cast(typing.Optional["_cdktn_78ede62e.TerraformProvider"], result)

    @builtins.property
    def provisioners(
        self,
    ) -> typing.Optional[typing.List[typing.Union["_cdktn_78ede62e.FileProvisioner", "_cdktn_78ede62e.LocalExecProvisioner", "_cdktn_78ede62e.RemoteExecProvisioner"]]]:
        '''
        :stability: experimental
        '''
        result = self._values.get("provisioners")
        return typing.cast(typing.Optional[typing.List[typing.Union["_cdktn_78ede62e.FileProvisioner", "_cdktn_78ede62e.LocalExecProvisioner", "_cdktn_78ede62e.RemoteExecProvisioner"]]], result)

    @builtins.property
    def channel_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#channel_name MskChannel#channel_name}.'''
        result = self._values.get("channel_name")
        assert result is not None, "Required property 'channel_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def cluster_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#cluster_arn MskChannel#cluster_arn}.'''
        result = self._values.get("cluster_arn")
        assert result is not None, "Required property 'cluster_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def encryption_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelEncryptionConfiguration"]]]:
        '''encryption_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#encryption_configuration MskChannel#encryption_configuration}
        '''
        result = self._values.get("encryption_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelEncryptionConfiguration"]]], result)

    @builtins.property
    def iceberg_destination(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestination"]]]:
        '''iceberg_destination block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#iceberg_destination MskChannel#iceberg_destination}
        '''
        result = self._values.get("iceberg_destination")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestination"]]], result)

    @builtins.property
    def logging_info(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfo"]]]:
        '''logging_info block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#logging_info MskChannel#logging_info}
        '''
        result = self._values.get("logging_info")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfo"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#region MskChannel#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def s3_destination(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3Destination"]]]:
        '''s3_destination block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#s3_destination MskChannel#s3_destination}
        '''
        result = self._values.get("s3_destination")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3Destination"]]], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#tags MskChannel#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def timeouts(self) -> typing.Optional["MskChannelTimeouts"]:
        '''timeouts block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#timeouts MskChannel#timeouts}
        '''
        result = self._values.get("timeouts")
        return typing.cast(typing.Optional["MskChannelTimeouts"], result)

    @builtins.property
    def topic_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfiguration"]]]:
        '''topic_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#topic_configuration MskChannel#topic_configuration}
        '''
        result = self._values.get("topic_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelEncryptionConfiguration",
    jsii_struct_bases=[],
    name_mapping={"kms_key_arn": "kmsKeyArn"},
)
class MskChannelEncryptionConfiguration:
    def __init__(self, *, kms_key_arn: builtins.str) -> None:
        '''
        :param kms_key_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#kms_key_arn MskChannel#kms_key_arn}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1ad4f14cb4f102cce6bfe49760ca1dda136d6322efad2c0bf942641fe4ab5ab2)
            check_type(argname="argument kms_key_arn", value=kms_key_arn, expected_type=type_hints["kms_key_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "kms_key_arn": kms_key_arn,
        }

    @builtins.property
    def kms_key_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#kms_key_arn MskChannel#kms_key_arn}.'''
        result = self._values.get("kms_key_arn")
        assert result is not None, "Required property 'kms_key_arn' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelEncryptionConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelEncryptionConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelEncryptionConfigurationList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f6342b5ce3b8297f4ab2d28be668f35b42d8b2b514e71658f0de1149efaf99ff)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelEncryptionConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b8a7c86f52fff303257afdd2cd30926dc1585f3c99253b3c1e06556e63b79b49)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelEncryptionConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelEncryptionConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelEncryptionConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelEncryptionConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4b71d92c94d2ee9f4fb2927e8c9e2eee5b41d4b00762bf1e6151f3b12a5161c5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelEncryptionConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelEncryptionConfigurationOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd29d0ec6c7e53261f7d79bf200b2778e97b25ca657ea61d048df2d27be6736e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="kmsKeyArnInput")
    def kms_key_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyArnInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyArn")
    def kms_key_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyArn"))

    @kms_key_arn.setter
    def kms_key_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__25648ffc8f173f41c9476b86dac21f806f69cb6395b02d439b24df377389b84f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelEncryptionConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelEncryptionConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelEncryptionConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__806737303756585f42b08e91f49da66872a7110f245089b0aeb40e4d9e744c61)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestination",
    jsii_struct_bases=[],
    name_mapping={
        "append_only": "appendOnly",
        "service_execution_role_arn": "serviceExecutionRoleArn",
        "catalog": "catalog",
        "compression_type": "compressionType",
        "data_freshness_in_seconds": "dataFreshnessInSeconds",
        "dead_letter_queue_s3": "deadLetterQueueS3",
        "destination_table": "destinationTable",
        "schema_evolution": "schemaEvolution",
        "table_creation": "tableCreation",
    },
)
class MskChannelIcebergDestination:
    def __init__(
        self,
        *,
        append_only: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
        service_execution_role_arn: builtins.str,
        catalog: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationCatalog", typing.Dict[builtins.str, typing.Any]]]]] = None,
        compression_type: typing.Optional[builtins.str] = None,
        data_freshness_in_seconds: typing.Optional[jsii.Number] = None,
        dead_letter_queue_s3: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDeadLetterQueueS3", typing.Dict[builtins.str, typing.Any]]]]] = None,
        destination_table: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDestinationTable", typing.Dict[builtins.str, typing.Any]]]]] = None,
        schema_evolution: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationSchemaEvolution", typing.Dict[builtins.str, typing.Any]]]]] = None,
        table_creation: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationTableCreation", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param append_only: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#append_only MskChannel#append_only}.
        :param service_execution_role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#service_execution_role_arn MskChannel#service_execution_role_arn}.
        :param catalog: catalog block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#catalog MskChannel#catalog}
        :param compression_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#compression_type MskChannel#compression_type}.
        :param data_freshness_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#data_freshness_in_seconds MskChannel#data_freshness_in_seconds}.
        :param dead_letter_queue_s3: dead_letter_queue_s3 block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#dead_letter_queue_s3 MskChannel#dead_letter_queue_s3}
        :param destination_table: destination_table block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#destination_table MskChannel#destination_table}
        :param schema_evolution: schema_evolution block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#schema_evolution MskChannel#schema_evolution}
        :param table_creation: table_creation block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#table_creation MskChannel#table_creation}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__46f8d812dc6c0ef42d2ec11d788d672ac5a7f61c73426b5e942415342ac39961)
            check_type(argname="argument append_only", value=append_only, expected_type=type_hints["append_only"])
            check_type(argname="argument service_execution_role_arn", value=service_execution_role_arn, expected_type=type_hints["service_execution_role_arn"])
            check_type(argname="argument catalog", value=catalog, expected_type=type_hints["catalog"])
            check_type(argname="argument compression_type", value=compression_type, expected_type=type_hints["compression_type"])
            check_type(argname="argument data_freshness_in_seconds", value=data_freshness_in_seconds, expected_type=type_hints["data_freshness_in_seconds"])
            check_type(argname="argument dead_letter_queue_s3", value=dead_letter_queue_s3, expected_type=type_hints["dead_letter_queue_s3"])
            check_type(argname="argument destination_table", value=destination_table, expected_type=type_hints["destination_table"])
            check_type(argname="argument schema_evolution", value=schema_evolution, expected_type=type_hints["schema_evolution"])
            check_type(argname="argument table_creation", value=table_creation, expected_type=type_hints["table_creation"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "append_only": append_only,
            "service_execution_role_arn": service_execution_role_arn,
        }
        if catalog is not None:
            self._values["catalog"] = catalog
        if compression_type is not None:
            self._values["compression_type"] = compression_type
        if data_freshness_in_seconds is not None:
            self._values["data_freshness_in_seconds"] = data_freshness_in_seconds
        if dead_letter_queue_s3 is not None:
            self._values["dead_letter_queue_s3"] = dead_letter_queue_s3
        if destination_table is not None:
            self._values["destination_table"] = destination_table
        if schema_evolution is not None:
            self._values["schema_evolution"] = schema_evolution
        if table_creation is not None:
            self._values["table_creation"] = table_creation

    @builtins.property
    def append_only(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#append_only MskChannel#append_only}.'''
        result = self._values.get("append_only")
        assert result is not None, "Required property 'append_only' is missing"
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], result)

    @builtins.property
    def service_execution_role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#service_execution_role_arn MskChannel#service_execution_role_arn}.'''
        result = self._values.get("service_execution_role_arn")
        assert result is not None, "Required property 'service_execution_role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def catalog(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationCatalog"]]]:
        '''catalog block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#catalog MskChannel#catalog}
        '''
        result = self._values.get("catalog")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationCatalog"]]], result)

    @builtins.property
    def compression_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#compression_type MskChannel#compression_type}.'''
        result = self._values.get("compression_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def data_freshness_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#data_freshness_in_seconds MskChannel#data_freshness_in_seconds}.'''
        result = self._values.get("data_freshness_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def dead_letter_queue_s3(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDeadLetterQueueS3"]]]:
        '''dead_letter_queue_s3 block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#dead_letter_queue_s3 MskChannel#dead_letter_queue_s3}
        '''
        result = self._values.get("dead_letter_queue_s3")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDeadLetterQueueS3"]]], result)

    @builtins.property
    def destination_table(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTable"]]]:
        '''destination_table block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#destination_table MskChannel#destination_table}
        '''
        result = self._values.get("destination_table")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTable"]]], result)

    @builtins.property
    def schema_evolution(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationSchemaEvolution"]]]:
        '''schema_evolution block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#schema_evolution MskChannel#schema_evolution}
        '''
        result = self._values.get("schema_evolution")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationSchemaEvolution"]]], result)

    @builtins.property
    def table_creation(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationTableCreation"]]]:
        '''table_creation block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#table_creation MskChannel#table_creation}
        '''
        result = self._values.get("table_creation")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationTableCreation"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestination(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationCatalog",
    jsii_struct_bases=[],
    name_mapping={
        "catalog_arn": "catalogArn",
        "warehouse_location": "warehouseLocation",
    },
)
class MskChannelIcebergDestinationCatalog:
    def __init__(
        self,
        *,
        catalog_arn: typing.Optional[builtins.str] = None,
        warehouse_location: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param catalog_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#catalog_arn MskChannel#catalog_arn}.
        :param warehouse_location: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#warehouse_location MskChannel#warehouse_location}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__68672d669af55bc1af51bd209e9b5f0047650132d6bd823caa2cca87c31511ed)
            check_type(argname="argument catalog_arn", value=catalog_arn, expected_type=type_hints["catalog_arn"])
            check_type(argname="argument warehouse_location", value=warehouse_location, expected_type=type_hints["warehouse_location"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if catalog_arn is not None:
            self._values["catalog_arn"] = catalog_arn
        if warehouse_location is not None:
            self._values["warehouse_location"] = warehouse_location

    @builtins.property
    def catalog_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#catalog_arn MskChannel#catalog_arn}.'''
        result = self._values.get("catalog_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def warehouse_location(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#warehouse_location MskChannel#warehouse_location}.'''
        result = self._values.get("warehouse_location")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestinationCatalog(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelIcebergDestinationCatalogList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationCatalogList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__208559c10c958408051d2e1a0faff95a50abefb8c8b10e1b9d6890c2c8b39d68)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelIcebergDestinationCatalogOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__300fcc646ff5adb575af7e4592454044ab2b4995b49cc6fe65af2237d62186b3)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationCatalogOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationCatalog"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationCatalog"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationCatalog"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__279eeec944328538277b4550f81876f8b9d0085b1093a1a35728870151bc9893)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationCatalogOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationCatalogOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__40506a296819cca2e68008c68fc71cac07eb688b1ba8aa7c99486513b1cf2c72)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetCatalogArn")
    def reset_catalog_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCatalogArn", []))

    @jsii.member(jsii_name="resetWarehouseLocation")
    def reset_warehouse_location(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetWarehouseLocation", []))

    @builtins.property
    @jsii.member(jsii_name="catalogArnInput")
    def catalog_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "catalogArnInput"))

    @builtins.property
    @jsii.member(jsii_name="warehouseLocationInput")
    def warehouse_location_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "warehouseLocationInput"))

    @builtins.property
    @jsii.member(jsii_name="catalogArn")
    def catalog_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "catalogArn"))

    @catalog_arn.setter
    def catalog_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fae80dac25fd738c61f363bee5c482d0fc1122c1ffc1239ae27821b43057a13f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "catalogArn", value)

    @builtins.property
    @jsii.member(jsii_name="warehouseLocation")
    def warehouse_location(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "warehouseLocation"))

    @warehouse_location.setter
    def warehouse_location(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__db6a1974d4120f588757ddd2a63d0c36b49ca5358608a198c780797a53bbabba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "warehouseLocation", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationCatalog"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationCatalog"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationCatalog"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d21c151b8465619d2731405d7a15426a15a9de398e59213472e71cecb3e26f2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDeadLetterQueueS3",
    jsii_struct_bases=[],
    name_mapping={
        "bucket_arn": "bucketArn",
        "error_output_prefix": "errorOutputPrefix",
        "expected_bucket_owner": "expectedBucketOwner",
    },
)
class MskChannelIcebergDestinationDeadLetterQueueS3:
    def __init__(
        self,
        *,
        bucket_arn: builtins.str,
        error_output_prefix: typing.Optional[builtins.str] = None,
        expected_bucket_owner: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param bucket_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket_arn MskChannel#bucket_arn}.
        :param error_output_prefix: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#error_output_prefix MskChannel#error_output_prefix}.
        :param expected_bucket_owner: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#expected_bucket_owner MskChannel#expected_bucket_owner}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0d98aeb8572e0b461bfabd409f26ba11780b1fc381a6c279f4c889069867c8b0)
            check_type(argname="argument bucket_arn", value=bucket_arn, expected_type=type_hints["bucket_arn"])
            check_type(argname="argument error_output_prefix", value=error_output_prefix, expected_type=type_hints["error_output_prefix"])
            check_type(argname="argument expected_bucket_owner", value=expected_bucket_owner, expected_type=type_hints["expected_bucket_owner"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "bucket_arn": bucket_arn,
        }
        if error_output_prefix is not None:
            self._values["error_output_prefix"] = error_output_prefix
        if expected_bucket_owner is not None:
            self._values["expected_bucket_owner"] = expected_bucket_owner

    @builtins.property
    def bucket_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket_arn MskChannel#bucket_arn}.'''
        result = self._values.get("bucket_arn")
        assert result is not None, "Required property 'bucket_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def error_output_prefix(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#error_output_prefix MskChannel#error_output_prefix}.'''
        result = self._values.get("error_output_prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def expected_bucket_owner(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#expected_bucket_owner MskChannel#expected_bucket_owner}.'''
        result = self._values.get("expected_bucket_owner")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestinationDeadLetterQueueS3(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelIcebergDestinationDeadLetterQueueS3List(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDeadLetterQueueS3List",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7de4bcb4829f8186f5d2e0556bff3aefd2fe3e797ef6d2ef7def80cb6fa032f1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelIcebergDestinationDeadLetterQueueS3OutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bacc5cbb298e4a20194c4e30f38666045df46d51f9d5b209dca3775a2174c5fb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationDeadLetterQueueS3OutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDeadLetterQueueS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDeadLetterQueueS3"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDeadLetterQueueS3"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__971e3d918bf6303e035a009a0249722f69bc7fa415d4dcf0fe3e0e6e19b76a99)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationDeadLetterQueueS3OutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDeadLetterQueueS3OutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b86482811e59edb0fa37de64cdd0002c81c88b01c7ac63316e0789d0c3f62fdc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetErrorOutputPrefix")
    def reset_error_output_prefix(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetErrorOutputPrefix", []))

    @jsii.member(jsii_name="resetExpectedBucketOwner")
    def reset_expected_bucket_owner(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExpectedBucketOwner", []))

    @builtins.property
    @jsii.member(jsii_name="bucketArnInput")
    def bucket_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "bucketArnInput"))

    @builtins.property
    @jsii.member(jsii_name="errorOutputPrefixInput")
    def error_output_prefix_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "errorOutputPrefixInput"))

    @builtins.property
    @jsii.member(jsii_name="expectedBucketOwnerInput")
    def expected_bucket_owner_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "expectedBucketOwnerInput"))

    @builtins.property
    @jsii.member(jsii_name="bucketArn")
    def bucket_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "bucketArn"))

    @bucket_arn.setter
    def bucket_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d63f86d652db0c1e20204fe5ba5ca198a349d924b8f0ef5819ee13f05ae865f9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "bucketArn", value)

    @builtins.property
    @jsii.member(jsii_name="errorOutputPrefix")
    def error_output_prefix(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "errorOutputPrefix"))

    @error_output_prefix.setter
    def error_output_prefix(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__878786889ac8dfbdb12d0e37889dfe7b4d0cd988e68aa222e27cb258c14f2556)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "errorOutputPrefix", value)

    @builtins.property
    @jsii.member(jsii_name="expectedBucketOwner")
    def expected_bucket_owner(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "expectedBucketOwner"))

    @expected_bucket_owner.setter
    def expected_bucket_owner(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9d50953e6ce3886269819ac026ce2be85e90cd24fa37844969942192b180d59d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "expectedBucketOwner", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDeadLetterQueueS3"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDeadLetterQueueS3"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDeadLetterQueueS3"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__25e00fded2fb2277cc9ad6ab6637c6e5459f76d6da395d0b538e3c3d3f7ac48c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTable",
    jsii_struct_bases=[],
    name_mapping={
        "destination_database_name": "destinationDatabaseName",
        "destination_table_name": "destinationTableName",
        "partition_spec": "partitionSpec",
    },
)
class MskChannelIcebergDestinationDestinationTable:
    def __init__(
        self,
        *,
        destination_database_name: typing.Optional[builtins.str] = None,
        destination_table_name: typing.Optional[builtins.str] = None,
        partition_spec: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDestinationTablePartitionSpec", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param destination_database_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#destination_database_name MskChannel#destination_database_name}.
        :param destination_table_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#destination_table_name MskChannel#destination_table_name}.
        :param partition_spec: partition_spec block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#partition_spec MskChannel#partition_spec}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e115818f302f1dace1e11178d0de4b2199f94fab047a61869da73d208f149e9a)
            check_type(argname="argument destination_database_name", value=destination_database_name, expected_type=type_hints["destination_database_name"])
            check_type(argname="argument destination_table_name", value=destination_table_name, expected_type=type_hints["destination_table_name"])
            check_type(argname="argument partition_spec", value=partition_spec, expected_type=type_hints["partition_spec"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if destination_database_name is not None:
            self._values["destination_database_name"] = destination_database_name
        if destination_table_name is not None:
            self._values["destination_table_name"] = destination_table_name
        if partition_spec is not None:
            self._values["partition_spec"] = partition_spec

    @builtins.property
    def destination_database_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#destination_database_name MskChannel#destination_database_name}.'''
        result = self._values.get("destination_database_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def destination_table_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#destination_table_name MskChannel#destination_table_name}.'''
        result = self._values.get("destination_table_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def partition_spec(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpec"]]]:
        '''partition_spec block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#partition_spec MskChannel#partition_spec}
        '''
        result = self._values.get("partition_spec")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpec"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestinationDestinationTable(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelIcebergDestinationDestinationTableList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTableList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b06ee330a96517be0f15b0f647e7a7705b8db144489a908611a9742442726647)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelIcebergDestinationDestinationTableOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c4842dd4ea2eb9b897af576c7462a9c7d8151a64941a59275e5dc1d1e8c5bef)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationDestinationTableOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTable"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTable"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTable"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cb21f6c059aed1cb19c028406dae859f5f3d957f7bb30ab88dae5db5e04894bf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationDestinationTableOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTableOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6aef7b899fb8d3ce7e38a2e1900cbcd058c24ca4334cb8e6ccb3ec3a044c172e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putPartitionSpec")
    def put_partition_spec(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDestinationTablePartitionSpec", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8eae63a203e58947cd3249ff3c5c3183661d93bf1823e501056636ea4288a725)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPartitionSpec", [value]))

    @jsii.member(jsii_name="resetDestinationDatabaseName")
    def reset_destination_database_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDestinationDatabaseName", []))

    @jsii.member(jsii_name="resetDestinationTableName")
    def reset_destination_table_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDestinationTableName", []))

    @jsii.member(jsii_name="resetPartitionSpec")
    def reset_partition_spec(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPartitionSpec", []))

    @builtins.property
    @jsii.member(jsii_name="partitionSpec")
    def partition_spec(
        self,
    ) -> "MskChannelIcebergDestinationDestinationTablePartitionSpecList":
        return typing.cast("MskChannelIcebergDestinationDestinationTablePartitionSpecList", jsii.get(self, "partitionSpec"))

    @builtins.property
    @jsii.member(jsii_name="destinationDatabaseNameInput")
    def destination_database_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "destinationDatabaseNameInput"))

    @builtins.property
    @jsii.member(jsii_name="destinationTableNameInput")
    def destination_table_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "destinationTableNameInput"))

    @builtins.property
    @jsii.member(jsii_name="partitionSpecInput")
    def partition_spec_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpec"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpec"]]], jsii.get(self, "partitionSpecInput"))

    @builtins.property
    @jsii.member(jsii_name="destinationDatabaseName")
    def destination_database_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "destinationDatabaseName"))

    @destination_database_name.setter
    def destination_database_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__517d7d9a58a7bd940a95760e72d0efd523b8867ef88c867721ff628ffba7349b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "destinationDatabaseName", value)

    @builtins.property
    @jsii.member(jsii_name="destinationTableName")
    def destination_table_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "destinationTableName"))

    @destination_table_name.setter
    def destination_table_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fe09d31687125add0d9a331534a38024ae8adc6fa7749d77a34839bc05f6e291)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "destinationTableName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTable"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTable"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTable"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__41eec64d14a20b6a05d3bca3908dc1ee8ddec1ea7a2de11528468018a1df786c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTablePartitionSpec",
    jsii_struct_bases=[],
    name_mapping={"partition_strategy": "partitionStrategy", "source": "source"},
)
class MskChannelIcebergDestinationDestinationTablePartitionSpec:
    def __init__(
        self,
        *,
        partition_strategy: builtins.str,
        source: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDestinationTablePartitionSpecSource", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param partition_strategy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#partition_strategy MskChannel#partition_strategy}.
        :param source: source block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#source MskChannel#source}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a7c1750ed9a248a3eedd2fc257140460be3e7785e1003f822b8244c494130aa4)
            check_type(argname="argument partition_strategy", value=partition_strategy, expected_type=type_hints["partition_strategy"])
            check_type(argname="argument source", value=source, expected_type=type_hints["source"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "partition_strategy": partition_strategy,
        }
        if source is not None:
            self._values["source"] = source

    @builtins.property
    def partition_strategy(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#partition_strategy MskChannel#partition_strategy}.'''
        result = self._values.get("partition_strategy")
        assert result is not None, "Required property 'partition_strategy' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def source(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]]:
        '''source block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#source MskChannel#source}
        '''
        result = self._values.get("source")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestinationDestinationTablePartitionSpec(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelIcebergDestinationDestinationTablePartitionSpecList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTablePartitionSpecList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e42d3dcb5c9b6d735e2b70ff16f7c61a872e36c547ed06b8ece51467789c5abe)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelIcebergDestinationDestinationTablePartitionSpecOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__653bb773864412fda1593c42317a4259608f2448ee8cc96caf133339bdc477f3)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationDestinationTablePartitionSpecOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpec"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpec"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpec"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b8fd9922480a3e7c60cf0a4cd6489f2b9a59b28554f319e07301e73f9ea1c4aa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationDestinationTablePartitionSpecOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTablePartitionSpecOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__25acefb47dc76995756efe6e69dc97450fce0dbb2509f894f4f33d2962735fce)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putSource")
    def put_source(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDestinationTablePartitionSpecSource", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__52a9637321cf525b297c9e88dc6222c37fb0209a764b8c4abfcc43b6b4d76c6c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSource", [value]))

    @jsii.member(jsii_name="resetSource")
    def reset_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSource", []))

    @builtins.property
    @jsii.member(jsii_name="source")
    def source(
        self,
    ) -> "MskChannelIcebergDestinationDestinationTablePartitionSpecSourceList":
        return typing.cast("MskChannelIcebergDestinationDestinationTablePartitionSpecSourceList", jsii.get(self, "source"))

    @builtins.property
    @jsii.member(jsii_name="partitionStrategyInput")
    def partition_strategy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "partitionStrategyInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceInput")
    def source_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]], jsii.get(self, "sourceInput"))

    @builtins.property
    @jsii.member(jsii_name="partitionStrategy")
    def partition_strategy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "partitionStrategy"))

    @partition_strategy.setter
    def partition_strategy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f3903a22bd9a717456d30534ff6d81525b83c09bd2da26105628cb4cde451570)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "partitionStrategy", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTablePartitionSpec"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTablePartitionSpec"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTablePartitionSpec"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc6cec459d2e5845ec116d5b5aacbebdf6fc67682f149ae7ccc60b7d7b327b27)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTablePartitionSpecSource",
    jsii_struct_bases=[],
    name_mapping={"source_name": "sourceName"},
)
class MskChannelIcebergDestinationDestinationTablePartitionSpecSource:
    def __init__(self, *, source_name: typing.Optional[builtins.str] = None) -> None:
        '''
        :param source_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#source_name MskChannel#source_name}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a3f3114b0a9e3d941a146b854c01df8c951ed8a3df67a67827bf406fafa1e8d6)
            check_type(argname="argument source_name", value=source_name, expected_type=type_hints["source_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if source_name is not None:
            self._values["source_name"] = source_name

    @builtins.property
    def source_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#source_name MskChannel#source_name}.'''
        result = self._values.get("source_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestinationDestinationTablePartitionSpecSource(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelIcebergDestinationDestinationTablePartitionSpecSourceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTablePartitionSpecSourceList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a88538c4bf93fd44ef29b704e0e67a0084103ddc7502df1592f0e788a7e63888)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelIcebergDestinationDestinationTablePartitionSpecSourceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__281ea7d88eb921fcbd18a39949e3021c44fce61f8bd406057dee8db525cf0bfe)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationDestinationTablePartitionSpecSourceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9998985c9c0022f9a422e4f4158648d287fdb7183fb4ff808024e62de55a183a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationDestinationTablePartitionSpecSourceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationDestinationTablePartitionSpecSourceOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0a5e594dcbad1b092560517149e18a81f3e0080930a6da8f1e5ce4fdfee1bb7c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetSourceName")
    def reset_source_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSourceName", []))

    @builtins.property
    @jsii.member(jsii_name="sourceNameInput")
    def source_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceNameInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceName")
    def source_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceName"))

    @source_name.setter
    def source_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1ccf1a461b1e57ea576f4bc0d59827d84952d73d1c70f716da36ebc7a0e2fd7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sourceName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationDestinationTablePartitionSpecSource"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9557ab8fec73f42d8e73a8c5fccdf755c1d5cd2bd2549e51a142d2b0172fc927)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__28a07f308f8e4af4bafa0fb4ab99894011fb3a0023bf33269ac1de431ef69803)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MskChannelIcebergDestinationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cf1c0d2e708cc24550c095cf73fa97e421206d55a4f722a8f7946ccac476ba92)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestination"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestination"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestination"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1ae3f95c85c973022f0d3f56da68b39dc19ac15b056d9d750e65bfb844532034)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2c0bad03eef8ab0278f6220cd1451b987252533a2d41078a4858c8810ad63aba)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCatalog")
    def put_catalog(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationCatalog", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9fb2d08ac0c6712f4104cf4ea83aa6362ff5f859609c0bafcfef0608de144ada)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCatalog", [value]))

    @jsii.member(jsii_name="putDeadLetterQueueS3")
    def put_dead_letter_queue_s3(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDeadLetterQueueS3", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e398c1613ebf100098364c3b7bac8836226c2533b3bc5ff8a993ad148d42fa0d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDeadLetterQueueS3", [value]))

    @jsii.member(jsii_name="putDestinationTable")
    def put_destination_table(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationDestinationTable", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__80301c7078bf6b0541f03bcb615bef728fc1bdaaf6cb1f0a9d822d64f3f8e4c6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDestinationTable", [value]))

    @jsii.member(jsii_name="putSchemaEvolution")
    def put_schema_evolution(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationSchemaEvolution", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6c1b35c9cd2dd888ca30b8524a4367a7a3217ff9271976de5663f6288f862bc0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSchemaEvolution", [value]))

    @jsii.member(jsii_name="putTableCreation")
    def put_table_creation(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelIcebergDestinationTableCreation", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c8967a4a4df4c9f7366e86c27b34e6b59cbe4fc232e96a1258a1b27e09cce224)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTableCreation", [value]))

    @jsii.member(jsii_name="resetCatalog")
    def reset_catalog(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCatalog", []))

    @jsii.member(jsii_name="resetCompressionType")
    def reset_compression_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCompressionType", []))

    @jsii.member(jsii_name="resetDataFreshnessInSeconds")
    def reset_data_freshness_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataFreshnessInSeconds", []))

    @jsii.member(jsii_name="resetDeadLetterQueueS3")
    def reset_dead_letter_queue_s3(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeadLetterQueueS3", []))

    @jsii.member(jsii_name="resetDestinationTable")
    def reset_destination_table(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDestinationTable", []))

    @jsii.member(jsii_name="resetSchemaEvolution")
    def reset_schema_evolution(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSchemaEvolution", []))

    @jsii.member(jsii_name="resetTableCreation")
    def reset_table_creation(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTableCreation", []))

    @builtins.property
    @jsii.member(jsii_name="catalog")
    def catalog(self) -> "MskChannelIcebergDestinationCatalogList":
        return typing.cast("MskChannelIcebergDestinationCatalogList", jsii.get(self, "catalog"))

    @builtins.property
    @jsii.member(jsii_name="deadLetterQueueS3")
    def dead_letter_queue_s3(
        self,
    ) -> "MskChannelIcebergDestinationDeadLetterQueueS3List":
        return typing.cast("MskChannelIcebergDestinationDeadLetterQueueS3List", jsii.get(self, "deadLetterQueueS3"))

    @builtins.property
    @jsii.member(jsii_name="destinationTable")
    def destination_table(self) -> "MskChannelIcebergDestinationDestinationTableList":
        return typing.cast("MskChannelIcebergDestinationDestinationTableList", jsii.get(self, "destinationTable"))

    @builtins.property
    @jsii.member(jsii_name="schemaEvolution")
    def schema_evolution(self) -> "MskChannelIcebergDestinationSchemaEvolutionList":
        return typing.cast("MskChannelIcebergDestinationSchemaEvolutionList", jsii.get(self, "schemaEvolution"))

    @builtins.property
    @jsii.member(jsii_name="tableCreation")
    def table_creation(self) -> "MskChannelIcebergDestinationTableCreationList":
        return typing.cast("MskChannelIcebergDestinationTableCreationList", jsii.get(self, "tableCreation"))

    @builtins.property
    @jsii.member(jsii_name="appendOnlyInput")
    def append_only_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "appendOnlyInput"))

    @builtins.property
    @jsii.member(jsii_name="catalogInput")
    def catalog_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationCatalog"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationCatalog"]]], jsii.get(self, "catalogInput"))

    @builtins.property
    @jsii.member(jsii_name="compressionTypeInput")
    def compression_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "compressionTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="dataFreshnessInSecondsInput")
    def data_freshness_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "dataFreshnessInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="deadLetterQueueS3Input")
    def dead_letter_queue_s3_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDeadLetterQueueS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDeadLetterQueueS3"]]], jsii.get(self, "deadLetterQueueS3Input"))

    @builtins.property
    @jsii.member(jsii_name="destinationTableInput")
    def destination_table_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTable"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationDestinationTable"]]], jsii.get(self, "destinationTableInput"))

    @builtins.property
    @jsii.member(jsii_name="schemaEvolutionInput")
    def schema_evolution_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationSchemaEvolution"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationSchemaEvolution"]]], jsii.get(self, "schemaEvolutionInput"))

    @builtins.property
    @jsii.member(jsii_name="serviceExecutionRoleArnInput")
    def service_execution_role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "serviceExecutionRoleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="tableCreationInput")
    def table_creation_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationTableCreation"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationTableCreation"]]], jsii.get(self, "tableCreationInput"))

    @builtins.property
    @jsii.member(jsii_name="appendOnly")
    def append_only(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "appendOnly"))

    @append_only.setter
    def append_only(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a72952f1ed1aa65b203291b4e6fc581208d158ccb8aa55e7d6ab8d8491b02e6e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "appendOnly", value)

    @builtins.property
    @jsii.member(jsii_name="compressionType")
    def compression_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "compressionType"))

    @compression_type.setter
    def compression_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9fc0fe186402868bd6f41b9ca7298bdc611b35de6ee033f8152dab003db5bc78)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "compressionType", value)

    @builtins.property
    @jsii.member(jsii_name="dataFreshnessInSeconds")
    def data_freshness_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "dataFreshnessInSeconds"))

    @data_freshness_in_seconds.setter
    def data_freshness_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d022cf3a36549fb51aa3b76d3939684b09376d768489d962b2bf8bf3f41d7b54)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dataFreshnessInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="serviceExecutionRoleArn")
    def service_execution_role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "serviceExecutionRoleArn"))

    @service_execution_role_arn.setter
    def service_execution_role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7f1aba02ac7bab966e9a239e9ccc685e504334bded995a87f7d7864fcf27e65b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "serviceExecutionRoleArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestination"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestination"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestination"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b8f59a81d2b246689d2066415c4b84067ef4f4118f88c1cf92b2c446acc717d0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationSchemaEvolution",
    jsii_struct_bases=[],
    name_mapping={"enable_schema_evolution": "enableSchemaEvolution"},
)
class MskChannelIcebergDestinationSchemaEvolution:
    def __init__(
        self,
        *,
        enable_schema_evolution: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param enable_schema_evolution: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enable_schema_evolution MskChannel#enable_schema_evolution}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c192d8b6b702040c42844817df61211464961ea84079dc98adb972a313e8540)
            check_type(argname="argument enable_schema_evolution", value=enable_schema_evolution, expected_type=type_hints["enable_schema_evolution"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if enable_schema_evolution is not None:
            self._values["enable_schema_evolution"] = enable_schema_evolution

    @builtins.property
    def enable_schema_evolution(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enable_schema_evolution MskChannel#enable_schema_evolution}.'''
        result = self._values.get("enable_schema_evolution")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestinationSchemaEvolution(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelIcebergDestinationSchemaEvolutionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationSchemaEvolutionList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0731e6eb49fbd3755428c2c6e2739b1aa3da6b89c40a07c6822015209a0f8740)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelIcebergDestinationSchemaEvolutionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__983616a976c2e474182e3ef76fa6d4df170d364b573ad0b2b6a6d290a45068e8)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationSchemaEvolutionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationSchemaEvolution"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationSchemaEvolution"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationSchemaEvolution"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f158cc541627bfaf613b76b2246a44ae9f53e7558376d56e78fed06eb07b983)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationSchemaEvolutionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationSchemaEvolutionOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c91c74e259ff93b5163eae7e7b26db2ff63e29d88440d74bec75717acf4ee3bb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetEnableSchemaEvolution")
    def reset_enable_schema_evolution(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableSchemaEvolution", []))

    @builtins.property
    @jsii.member(jsii_name="enableSchemaEvolutionInput")
    def enable_schema_evolution_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableSchemaEvolutionInput"))

    @builtins.property
    @jsii.member(jsii_name="enableSchemaEvolution")
    def enable_schema_evolution(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableSchemaEvolution"))

    @enable_schema_evolution.setter
    def enable_schema_evolution(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4ce012e1bc802121bb649303fc809a4567d60defa1ccc458dd7a0f1a7eff21d9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableSchemaEvolution", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationSchemaEvolution"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationSchemaEvolution"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationSchemaEvolution"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__97236ec370bedc33a419b30ddcd8f71c37de9404c140bf63a239bc9a2d396c02)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationTableCreation",
    jsii_struct_bases=[],
    name_mapping={"enable_table_creation": "enableTableCreation"},
)
class MskChannelIcebergDestinationTableCreation:
    def __init__(
        self,
        *,
        enable_table_creation: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param enable_table_creation: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enable_table_creation MskChannel#enable_table_creation}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83f25016da4249a3104efaa6477affcbf888ce555832a2dec1c2bbeb3dddd04b)
            check_type(argname="argument enable_table_creation", value=enable_table_creation, expected_type=type_hints["enable_table_creation"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if enable_table_creation is not None:
            self._values["enable_table_creation"] = enable_table_creation

    @builtins.property
    def enable_table_creation(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enable_table_creation MskChannel#enable_table_creation}.'''
        result = self._values.get("enable_table_creation")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelIcebergDestinationTableCreation(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelIcebergDestinationTableCreationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationTableCreationList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3aec420f87a681b8801c3f1270c0705887945fc9fd276fb088e983d710bac0c4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelIcebergDestinationTableCreationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e32559ab836f14c818295756662ff9ff4c4f0da6eeece3c425651e5efb9e08b7)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelIcebergDestinationTableCreationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationTableCreation"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationTableCreation"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelIcebergDestinationTableCreation"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00662154e196cfb98d9469b8027f536662ad1e0f586b4baa6896ef2c7b941573)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelIcebergDestinationTableCreationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelIcebergDestinationTableCreationOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c598daaf912764eb9fc0c944bb6316c208f0e182a66dbcc5308c720be37211e9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetEnableTableCreation")
    def reset_enable_table_creation(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableTableCreation", []))

    @builtins.property
    @jsii.member(jsii_name="enableTableCreationInput")
    def enable_table_creation_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableTableCreationInput"))

    @builtins.property
    @jsii.member(jsii_name="enableTableCreation")
    def enable_table_creation(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableTableCreation"))

    @enable_table_creation.setter
    def enable_table_creation(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a5da535b9eb04e36de6836f8bc72ed8e11968fa8c20589749d417a0326bc7d3a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableTableCreation", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationTableCreation"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationTableCreation"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelIcebergDestinationTableCreation"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d1b41b9f26642e8c1c77cd138bc1aabbd190a3acf3cb90b6d1303861576bd7b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfo",
    jsii_struct_bases=[],
    name_mapping={
        "cloudwatch_logs": "cloudwatchLogs",
        "firehose": "firehose",
        "s3": "s3",
    },
)
class MskChannelLoggingInfo:
    def __init__(
        self,
        *,
        cloudwatch_logs: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfoCloudwatchLogs", typing.Dict[builtins.str, typing.Any]]]]] = None,
        firehose: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfoFirehose", typing.Dict[builtins.str, typing.Any]]]]] = None,
        s3: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfoS3", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param cloudwatch_logs: cloudwatch_logs block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#cloudwatch_logs MskChannel#cloudwatch_logs}
        :param firehose: firehose block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#firehose MskChannel#firehose}
        :param s3: s3 block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#s3 MskChannel#s3}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__31f4f2caba729471b5202e643633823fbdf7e34871b2aa7552bf8f0b04fc21a5)
            check_type(argname="argument cloudwatch_logs", value=cloudwatch_logs, expected_type=type_hints["cloudwatch_logs"])
            check_type(argname="argument firehose", value=firehose, expected_type=type_hints["firehose"])
            check_type(argname="argument s3", value=s3, expected_type=type_hints["s3"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if cloudwatch_logs is not None:
            self._values["cloudwatch_logs"] = cloudwatch_logs
        if firehose is not None:
            self._values["firehose"] = firehose
        if s3 is not None:
            self._values["s3"] = s3

    @builtins.property
    def cloudwatch_logs(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoCloudwatchLogs"]]]:
        '''cloudwatch_logs block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#cloudwatch_logs MskChannel#cloudwatch_logs}
        '''
        result = self._values.get("cloudwatch_logs")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoCloudwatchLogs"]]], result)

    @builtins.property
    def firehose(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoFirehose"]]]:
        '''firehose block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#firehose MskChannel#firehose}
        '''
        result = self._values.get("firehose")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoFirehose"]]], result)

    @builtins.property
    def s3(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoS3"]]]:
        '''s3 block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#s3 MskChannel#s3}
        '''
        result = self._values.get("s3")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoS3"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelLoggingInfo(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoCloudwatchLogs",
    jsii_struct_bases=[],
    name_mapping={"enabled": "enabled", "log_group": "logGroup"},
)
class MskChannelLoggingInfoCloudwatchLogs:
    def __init__(
        self,
        *,
        enabled: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
        log_group: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param enabled: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enabled MskChannel#enabled}.
        :param log_group: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#log_group MskChannel#log_group}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dfe7a3a268ee06793f6bf653f974db50dbf44dfa5c605e684c62387daa2623f2)
            check_type(argname="argument enabled", value=enabled, expected_type=type_hints["enabled"])
            check_type(argname="argument log_group", value=log_group, expected_type=type_hints["log_group"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "enabled": enabled,
        }
        if log_group is not None:
            self._values["log_group"] = log_group

    @builtins.property
    def enabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enabled MskChannel#enabled}.'''
        result = self._values.get("enabled")
        assert result is not None, "Required property 'enabled' is missing"
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], result)

    @builtins.property
    def log_group(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#log_group MskChannel#log_group}.'''
        result = self._values.get("log_group")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelLoggingInfoCloudwatchLogs(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelLoggingInfoCloudwatchLogsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoCloudwatchLogsList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17d8c88378458c8696c72d8bab55834848fb2e62a778ddd9e74a9921cb129a2b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelLoggingInfoCloudwatchLogsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__64b26606bfc3ec6064d35aa941f10370ea280026843fb8d5f9aeb0696c898dd4)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelLoggingInfoCloudwatchLogsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoCloudwatchLogs"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoCloudwatchLogs"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoCloudwatchLogs"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__036dd7e6bbdc1824e69a4e730464b5d4a49e2ff8a324c9b4136b8250758f2d46)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelLoggingInfoCloudwatchLogsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoCloudwatchLogsOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ca60fa9cd5e29b9faa4eaa44a3cca1a261715b0302e1b76437b2f231b8ec83a4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetLogGroup")
    def reset_log_group(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLogGroup", []))

    @builtins.property
    @jsii.member(jsii_name="enabledInput")
    def enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enabledInput"))

    @builtins.property
    @jsii.member(jsii_name="logGroupInput")
    def log_group_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "logGroupInput"))

    @builtins.property
    @jsii.member(jsii_name="enabled")
    def enabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enabled"))

    @enabled.setter
    def enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0eda7cbb1a346aa1d94664754ce045595ea52b19cfb1ba21bcbbfa9b25740892)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enabled", value)

    @builtins.property
    @jsii.member(jsii_name="logGroup")
    def log_group(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "logGroup"))

    @log_group.setter
    def log_group(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4bbb5f17c6e164e371b7c498f03fa4f9be0bc4f8b4b71d8eb550e1b930b130a0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "logGroup", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoCloudwatchLogs"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoCloudwatchLogs"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoCloudwatchLogs"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d4d6e7f5b3b49054da6ad4816a647e0415c6f883b5983ce6bdda393b33b64da1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoFirehose",
    jsii_struct_bases=[],
    name_mapping={"enabled": "enabled", "delivery_stream": "deliveryStream"},
)
class MskChannelLoggingInfoFirehose:
    def __init__(
        self,
        *,
        enabled: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
        delivery_stream: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param enabled: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enabled MskChannel#enabled}.
        :param delivery_stream: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#delivery_stream MskChannel#delivery_stream}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__63f8b4d2801b468b548c64a63de2bef90d11766751bd3f18ed3c520a1eddac07)
            check_type(argname="argument enabled", value=enabled, expected_type=type_hints["enabled"])
            check_type(argname="argument delivery_stream", value=delivery_stream, expected_type=type_hints["delivery_stream"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "enabled": enabled,
        }
        if delivery_stream is not None:
            self._values["delivery_stream"] = delivery_stream

    @builtins.property
    def enabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enabled MskChannel#enabled}.'''
        result = self._values.get("enabled")
        assert result is not None, "Required property 'enabled' is missing"
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], result)

    @builtins.property
    def delivery_stream(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#delivery_stream MskChannel#delivery_stream}.'''
        result = self._values.get("delivery_stream")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelLoggingInfoFirehose(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelLoggingInfoFirehoseList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoFirehoseList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3738a340235c364ec907edc2ed027d09685ce463bed7412d2d95207bc5cd342b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MskChannelLoggingInfoFirehoseOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26948d05ad632040291fe2bd55a2fe2c42de445527b8994be51bea996927fb40)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelLoggingInfoFirehoseOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoFirehose"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoFirehose"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoFirehose"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7798c6707c107359ab6ec5219272c9ca47e57cad3c865e0487be10df0fb45866)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelLoggingInfoFirehoseOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoFirehoseOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa47bc66215a30e6848bf0bae850dc848efbd971bb5421620b48eedb2ca267ab)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetDeliveryStream")
    def reset_delivery_stream(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeliveryStream", []))

    @builtins.property
    @jsii.member(jsii_name="deliveryStreamInput")
    def delivery_stream_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "deliveryStreamInput"))

    @builtins.property
    @jsii.member(jsii_name="enabledInput")
    def enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enabledInput"))

    @builtins.property
    @jsii.member(jsii_name="deliveryStream")
    def delivery_stream(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "deliveryStream"))

    @delivery_stream.setter
    def delivery_stream(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__87db42d9c385373750024cc43fbf5e463bc512ba898b641e3d342d4830bc5782)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "deliveryStream", value)

    @builtins.property
    @jsii.member(jsii_name="enabled")
    def enabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enabled"))

    @enabled.setter
    def enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f501cbeff710a3698b36bf09d3db221e42b3563ebf8ea82b6d799fb31b6e3ce)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enabled", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoFirehose"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoFirehose"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoFirehose"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__73e67ce744fd9988e06e96109167391d788f705863a10a8c4011d47a332bada3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelLoggingInfoList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6b97fecc981642c249986375f51b303574de3db533e211a5c715b9a89df639c7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MskChannelLoggingInfoOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0cf21fceff4c912c8a153d4f4ca8857aba2905c19a41b4040d47e5c6bb697a53)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelLoggingInfoOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfo"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfo"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a0de9d29f5cd38fda88894576cb323cfba29c0602782e74b313ba926bead2b2f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelLoggingInfoOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__51eefc647bb7e0c83f1d50e896b59c9725eda190e7e2803bbad398f3aaaa5e76)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCloudwatchLogs")
    def put_cloudwatch_logs(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfoCloudwatchLogs", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e8d3aef615da7fb015b920bb9be43a0de12fec332c2913a83361b36c813d1080)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCloudwatchLogs", [value]))

    @jsii.member(jsii_name="putFirehose")
    def put_firehose(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfoFirehose", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c052f41ae17b11b4b033c8223cd930917f426eb3726187c8836e50b764622b97)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFirehose", [value]))

    @jsii.member(jsii_name="putS3")
    def put_s3(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelLoggingInfoS3", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5f6dca45187c7c78913bffff27dce50c9c871f63f3512d4a8c3bcea8fcb83abd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putS3", [value]))

    @jsii.member(jsii_name="resetCloudwatchLogs")
    def reset_cloudwatch_logs(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCloudwatchLogs", []))

    @jsii.member(jsii_name="resetFirehose")
    def reset_firehose(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFirehose", []))

    @jsii.member(jsii_name="resetS3")
    def reset_s3(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3", []))

    @builtins.property
    @jsii.member(jsii_name="cloudwatchLogs")
    def cloudwatch_logs(self) -> "MskChannelLoggingInfoCloudwatchLogsList":
        return typing.cast("MskChannelLoggingInfoCloudwatchLogsList", jsii.get(self, "cloudwatchLogs"))

    @builtins.property
    @jsii.member(jsii_name="firehose")
    def firehose(self) -> "MskChannelLoggingInfoFirehoseList":
        return typing.cast("MskChannelLoggingInfoFirehoseList", jsii.get(self, "firehose"))

    @builtins.property
    @jsii.member(jsii_name="s3")
    def s3(self) -> "MskChannelLoggingInfoS3List":
        return typing.cast("MskChannelLoggingInfoS3List", jsii.get(self, "s3"))

    @builtins.property
    @jsii.member(jsii_name="cloudwatchLogsInput")
    def cloudwatch_logs_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoCloudwatchLogs"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoCloudwatchLogs"]]], jsii.get(self, "cloudwatchLogsInput"))

    @builtins.property
    @jsii.member(jsii_name="firehoseInput")
    def firehose_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoFirehose"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoFirehose"]]], jsii.get(self, "firehoseInput"))

    @builtins.property
    @jsii.member(jsii_name="s3Input")
    def s3_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoS3"]]], jsii.get(self, "s3Input"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfo"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfo"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfo"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__876e8017bd02f522c2f10cd50a454f5f58c0ecb9d4989a6569598ba72f5ffe55)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoS3",
    jsii_struct_bases=[],
    name_mapping={"enabled": "enabled", "bucket": "bucket", "prefix": "prefix"},
)
class MskChannelLoggingInfoS3:
    def __init__(
        self,
        *,
        enabled: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
        bucket: typing.Optional[builtins.str] = None,
        prefix: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param enabled: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enabled MskChannel#enabled}.
        :param bucket: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket MskChannel#bucket}.
        :param prefix: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#prefix MskChannel#prefix}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ee818029f5fdd9f2081169fe28066f90192bcafcb98998fd6e6d6f581c17244a)
            check_type(argname="argument enabled", value=enabled, expected_type=type_hints["enabled"])
            check_type(argname="argument bucket", value=bucket, expected_type=type_hints["bucket"])
            check_type(argname="argument prefix", value=prefix, expected_type=type_hints["prefix"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "enabled": enabled,
        }
        if bucket is not None:
            self._values["bucket"] = bucket
        if prefix is not None:
            self._values["prefix"] = prefix

    @builtins.property
    def enabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#enabled MskChannel#enabled}.'''
        result = self._values.get("enabled")
        assert result is not None, "Required property 'enabled' is missing"
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], result)

    @builtins.property
    def bucket(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket MskChannel#bucket}.'''
        result = self._values.get("bucket")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def prefix(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#prefix MskChannel#prefix}.'''
        result = self._values.get("prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelLoggingInfoS3(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelLoggingInfoS3List(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoS3List",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c567e8163ea4f476a2471b9e2c30f4d58265a260f13bb57ab1b0fdac652cb360)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MskChannelLoggingInfoS3OutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__54b3b3f993d0d9a5ed3f5ee4f58aecada35461d635af905795efe0d464dff863)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelLoggingInfoS3OutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoS3"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelLoggingInfoS3"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17dfba96dfa5da6e5a563d637683b5caa6d2054646f9df5d0749f070cb8ca62b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelLoggingInfoS3OutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelLoggingInfoS3OutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__945c3ba1e6ebb56e896800bd26a21f4527080149009b184b2fb6b40275d61b43)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetBucket")
    def reset_bucket(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBucket", []))

    @jsii.member(jsii_name="resetPrefix")
    def reset_prefix(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPrefix", []))

    @builtins.property
    @jsii.member(jsii_name="bucketInput")
    def bucket_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "bucketInput"))

    @builtins.property
    @jsii.member(jsii_name="enabledInput")
    def enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enabledInput"))

    @builtins.property
    @jsii.member(jsii_name="prefixInput")
    def prefix_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "prefixInput"))

    @builtins.property
    @jsii.member(jsii_name="bucket")
    def bucket(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "bucket"))

    @bucket.setter
    def bucket(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e2e3b20c46657b863db34b18d45c748f689bd5778b3118bf49b2a5004977d9c7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "bucket", value)

    @builtins.property
    @jsii.member(jsii_name="enabled")
    def enabled(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enabled"))

    @enabled.setter
    def enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6b1d89fe5c87ec0010a0cfc6690029089730d5ef7230bef7a63df0985993d31b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enabled", value)

    @builtins.property
    @jsii.member(jsii_name="prefix")
    def prefix(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "prefix"))

    @prefix.setter
    def prefix(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a1ccb334546eeec4167150c1a374ad38ee3e618d3ca8ad08a784bb7c301b9b93)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "prefix", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoS3"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoS3"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelLoggingInfoS3"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4aacfb8ed6eabea2e81aebb3ddbec6e0b249a73a1dc0a9cda341c8bd9952d75a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3Destination",
    jsii_struct_bases=[],
    name_mapping={
        "service_execution_role_arn": "serviceExecutionRoleArn",
        "data_freshness_in_seconds": "dataFreshnessInSeconds",
        "dead_letter_queue_s3": "deadLetterQueueS3",
        "storage": "storage",
    },
)
class MskChannelS3Destination:
    def __init__(
        self,
        *,
        service_execution_role_arn: builtins.str,
        data_freshness_in_seconds: typing.Optional[jsii.Number] = None,
        dead_letter_queue_s3: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelS3DestinationDeadLetterQueueS3", typing.Dict[builtins.str, typing.Any]]]]] = None,
        storage: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelS3DestinationStorage", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param service_execution_role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#service_execution_role_arn MskChannel#service_execution_role_arn}.
        :param data_freshness_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#data_freshness_in_seconds MskChannel#data_freshness_in_seconds}.
        :param dead_letter_queue_s3: dead_letter_queue_s3 block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#dead_letter_queue_s3 MskChannel#dead_letter_queue_s3}
        :param storage: storage block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#storage MskChannel#storage}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2ecd72eb076ab6afb6644ce7bb67a5898e6c3b87a43e6c22a6d09dec03c2bf56)
            check_type(argname="argument service_execution_role_arn", value=service_execution_role_arn, expected_type=type_hints["service_execution_role_arn"])
            check_type(argname="argument data_freshness_in_seconds", value=data_freshness_in_seconds, expected_type=type_hints["data_freshness_in_seconds"])
            check_type(argname="argument dead_letter_queue_s3", value=dead_letter_queue_s3, expected_type=type_hints["dead_letter_queue_s3"])
            check_type(argname="argument storage", value=storage, expected_type=type_hints["storage"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "service_execution_role_arn": service_execution_role_arn,
        }
        if data_freshness_in_seconds is not None:
            self._values["data_freshness_in_seconds"] = data_freshness_in_seconds
        if dead_letter_queue_s3 is not None:
            self._values["dead_letter_queue_s3"] = dead_letter_queue_s3
        if storage is not None:
            self._values["storage"] = storage

    @builtins.property
    def service_execution_role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#service_execution_role_arn MskChannel#service_execution_role_arn}.'''
        result = self._values.get("service_execution_role_arn")
        assert result is not None, "Required property 'service_execution_role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def data_freshness_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#data_freshness_in_seconds MskChannel#data_freshness_in_seconds}.'''
        result = self._values.get("data_freshness_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def dead_letter_queue_s3(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationDeadLetterQueueS3"]]]:
        '''dead_letter_queue_s3 block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#dead_letter_queue_s3 MskChannel#dead_letter_queue_s3}
        '''
        result = self._values.get("dead_letter_queue_s3")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationDeadLetterQueueS3"]]], result)

    @builtins.property
    def storage(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationStorage"]]]:
        '''storage block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#storage MskChannel#storage}
        '''
        result = self._values.get("storage")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationStorage"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelS3Destination(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationDeadLetterQueueS3",
    jsii_struct_bases=[],
    name_mapping={
        "bucket_arn": "bucketArn",
        "error_output_prefix": "errorOutputPrefix",
        "expected_bucket_owner": "expectedBucketOwner",
    },
)
class MskChannelS3DestinationDeadLetterQueueS3:
    def __init__(
        self,
        *,
        bucket_arn: builtins.str,
        error_output_prefix: typing.Optional[builtins.str] = None,
        expected_bucket_owner: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param bucket_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket_arn MskChannel#bucket_arn}.
        :param error_output_prefix: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#error_output_prefix MskChannel#error_output_prefix}.
        :param expected_bucket_owner: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#expected_bucket_owner MskChannel#expected_bucket_owner}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__afcadc80265cabaf12e2378076e32f94236239e62d53ea65cdb927d7303a0357)
            check_type(argname="argument bucket_arn", value=bucket_arn, expected_type=type_hints["bucket_arn"])
            check_type(argname="argument error_output_prefix", value=error_output_prefix, expected_type=type_hints["error_output_prefix"])
            check_type(argname="argument expected_bucket_owner", value=expected_bucket_owner, expected_type=type_hints["expected_bucket_owner"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "bucket_arn": bucket_arn,
        }
        if error_output_prefix is not None:
            self._values["error_output_prefix"] = error_output_prefix
        if expected_bucket_owner is not None:
            self._values["expected_bucket_owner"] = expected_bucket_owner

    @builtins.property
    def bucket_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket_arn MskChannel#bucket_arn}.'''
        result = self._values.get("bucket_arn")
        assert result is not None, "Required property 'bucket_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def error_output_prefix(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#error_output_prefix MskChannel#error_output_prefix}.'''
        result = self._values.get("error_output_prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def expected_bucket_owner(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#expected_bucket_owner MskChannel#expected_bucket_owner}.'''
        result = self._values.get("expected_bucket_owner")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelS3DestinationDeadLetterQueueS3(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelS3DestinationDeadLetterQueueS3List(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationDeadLetterQueueS3List",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__440e8d854eff96ec6691d55c46bf2b182d9967d34dbe9afcba7abc19bb2e5d94)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelS3DestinationDeadLetterQueueS3OutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__330ea3737c4f629201e8ad5fa41676ce1dc0e3ae0d225e443cbb7f11d4209bba)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelS3DestinationDeadLetterQueueS3OutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationDeadLetterQueueS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationDeadLetterQueueS3"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationDeadLetterQueueS3"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e4d60873527e46f3af29c4dc070c5f6976c385eea4dea560c58e80fb0749b42a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelS3DestinationDeadLetterQueueS3OutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationDeadLetterQueueS3OutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4784aa66f7a907445b70c4f6c6ae96488affea8534e739d14428585dd6099cc4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetErrorOutputPrefix")
    def reset_error_output_prefix(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetErrorOutputPrefix", []))

    @jsii.member(jsii_name="resetExpectedBucketOwner")
    def reset_expected_bucket_owner(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExpectedBucketOwner", []))

    @builtins.property
    @jsii.member(jsii_name="bucketArnInput")
    def bucket_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "bucketArnInput"))

    @builtins.property
    @jsii.member(jsii_name="errorOutputPrefixInput")
    def error_output_prefix_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "errorOutputPrefixInput"))

    @builtins.property
    @jsii.member(jsii_name="expectedBucketOwnerInput")
    def expected_bucket_owner_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "expectedBucketOwnerInput"))

    @builtins.property
    @jsii.member(jsii_name="bucketArn")
    def bucket_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "bucketArn"))

    @bucket_arn.setter
    def bucket_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ea1ced78c3e31c25483bdc19bb06566a8881754c433b89fe8d993ecdbee4886f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "bucketArn", value)

    @builtins.property
    @jsii.member(jsii_name="errorOutputPrefix")
    def error_output_prefix(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "errorOutputPrefix"))

    @error_output_prefix.setter
    def error_output_prefix(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__70bf779b628058dcae7063dd7ec9806d67472754f038155df799d93db3236eca)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "errorOutputPrefix", value)

    @builtins.property
    @jsii.member(jsii_name="expectedBucketOwner")
    def expected_bucket_owner(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "expectedBucketOwner"))

    @expected_bucket_owner.setter
    def expected_bucket_owner(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ce778ea778f7889bf81339b1dc957f3124e1b20eed0e4b714262961fffc53ee1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "expectedBucketOwner", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3DestinationDeadLetterQueueS3"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3DestinationDeadLetterQueueS3"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3DestinationDeadLetterQueueS3"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0b87d5362f92aa126638980f4b8330bdbeebf01e3ca94fb001397b45259dabaa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelS3DestinationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b2e2c907df706af8a58695d3ec74970f90e7d4fb34e257acf2891a80199d8b0a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MskChannelS3DestinationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8924df03600b6ddf8ca044f01ec7b8a5ef6a0fe220ec05d26abb44bd027ae684)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelS3DestinationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3Destination"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3Destination"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3Destination"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0da55e29c3e901b1d8670283ada513a3ab210d87995c4d12f36a083a20fbfb43)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelS3DestinationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__232b513081bea81b47e98c70ffc75cd431b67946d02fa5a37d3eb95a436ec5b0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putDeadLetterQueueS3")
    def put_dead_letter_queue_s3(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelS3DestinationDeadLetterQueueS3", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2122a9167c73a22e9c8fb32477409da28ca4bd0e6e75ca090daa72415fcb53c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDeadLetterQueueS3", [value]))

    @jsii.member(jsii_name="putStorage")
    def put_storage(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelS3DestinationStorage", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d29ac6c61b11ef83e9280fa9875dee336c62eaa389f996a38ac316d79d5e3418)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStorage", [value]))

    @jsii.member(jsii_name="resetDataFreshnessInSeconds")
    def reset_data_freshness_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataFreshnessInSeconds", []))

    @jsii.member(jsii_name="resetDeadLetterQueueS3")
    def reset_dead_letter_queue_s3(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeadLetterQueueS3", []))

    @jsii.member(jsii_name="resetStorage")
    def reset_storage(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStorage", []))

    @builtins.property
    @jsii.member(jsii_name="deadLetterQueueS3")
    def dead_letter_queue_s3(self) -> "MskChannelS3DestinationDeadLetterQueueS3List":
        return typing.cast("MskChannelS3DestinationDeadLetterQueueS3List", jsii.get(self, "deadLetterQueueS3"))

    @builtins.property
    @jsii.member(jsii_name="storage")
    def storage(self) -> "MskChannelS3DestinationStorageList":
        return typing.cast("MskChannelS3DestinationStorageList", jsii.get(self, "storage"))

    @builtins.property
    @jsii.member(jsii_name="dataFreshnessInSecondsInput")
    def data_freshness_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "dataFreshnessInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="deadLetterQueueS3Input")
    def dead_letter_queue_s3_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationDeadLetterQueueS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationDeadLetterQueueS3"]]], jsii.get(self, "deadLetterQueueS3Input"))

    @builtins.property
    @jsii.member(jsii_name="serviceExecutionRoleArnInput")
    def service_execution_role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "serviceExecutionRoleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="storageInput")
    def storage_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationStorage"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationStorage"]]], jsii.get(self, "storageInput"))

    @builtins.property
    @jsii.member(jsii_name="dataFreshnessInSeconds")
    def data_freshness_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "dataFreshnessInSeconds"))

    @data_freshness_in_seconds.setter
    def data_freshness_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c30e2a0df409c80ebe6de7dd500a9c2b7c43e6adc065fe0fb814ef33ca2ea906)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dataFreshnessInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="serviceExecutionRoleArn")
    def service_execution_role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "serviceExecutionRoleArn"))

    @service_execution_role_arn.setter
    def service_execution_role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c93ef7c890d73c6e4d01031eba11df89ad12ab4de7aba0dd2e43d63a1f702c1a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "serviceExecutionRoleArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3Destination"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3Destination"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3Destination"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5e670dbcd2a0dd6c93108c5a0f011af599f152388112c422708e51d698fcce29)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationStorage",
    jsii_struct_bases=[],
    name_mapping={
        "bucket_arn": "bucketArn",
        "compression_type": "compressionType",
        "storage_class": "storageClass",
        "expected_bucket_owner": "expectedBucketOwner",
        "output_key_template": "outputKeyTemplate",
        "output_prefix": "outputPrefix",
    },
)
class MskChannelS3DestinationStorage:
    def __init__(
        self,
        *,
        bucket_arn: builtins.str,
        compression_type: builtins.str,
        storage_class: builtins.str,
        expected_bucket_owner: typing.Optional[builtins.str] = None,
        output_key_template: typing.Optional[builtins.str] = None,
        output_prefix: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param bucket_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket_arn MskChannel#bucket_arn}.
        :param compression_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#compression_type MskChannel#compression_type}.
        :param storage_class: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#storage_class MskChannel#storage_class}.
        :param expected_bucket_owner: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#expected_bucket_owner MskChannel#expected_bucket_owner}.
        :param output_key_template: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#output_key_template MskChannel#output_key_template}.
        :param output_prefix: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#output_prefix MskChannel#output_prefix}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__60782f1834d3c7f9dca29da59413069676044c4fa4a02813731bd73007799858)
            check_type(argname="argument bucket_arn", value=bucket_arn, expected_type=type_hints["bucket_arn"])
            check_type(argname="argument compression_type", value=compression_type, expected_type=type_hints["compression_type"])
            check_type(argname="argument storage_class", value=storage_class, expected_type=type_hints["storage_class"])
            check_type(argname="argument expected_bucket_owner", value=expected_bucket_owner, expected_type=type_hints["expected_bucket_owner"])
            check_type(argname="argument output_key_template", value=output_key_template, expected_type=type_hints["output_key_template"])
            check_type(argname="argument output_prefix", value=output_prefix, expected_type=type_hints["output_prefix"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "bucket_arn": bucket_arn,
            "compression_type": compression_type,
            "storage_class": storage_class,
        }
        if expected_bucket_owner is not None:
            self._values["expected_bucket_owner"] = expected_bucket_owner
        if output_key_template is not None:
            self._values["output_key_template"] = output_key_template
        if output_prefix is not None:
            self._values["output_prefix"] = output_prefix

    @builtins.property
    def bucket_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#bucket_arn MskChannel#bucket_arn}.'''
        result = self._values.get("bucket_arn")
        assert result is not None, "Required property 'bucket_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def compression_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#compression_type MskChannel#compression_type}.'''
        result = self._values.get("compression_type")
        assert result is not None, "Required property 'compression_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def storage_class(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#storage_class MskChannel#storage_class}.'''
        result = self._values.get("storage_class")
        assert result is not None, "Required property 'storage_class' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def expected_bucket_owner(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#expected_bucket_owner MskChannel#expected_bucket_owner}.'''
        result = self._values.get("expected_bucket_owner")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def output_key_template(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#output_key_template MskChannel#output_key_template}.'''
        result = self._values.get("output_key_template")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def output_prefix(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#output_prefix MskChannel#output_prefix}.'''
        result = self._values.get("output_prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelS3DestinationStorage(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelS3DestinationStorageList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationStorageList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3df4b362d3e5b63b1d42f8cba2622de28dc4a4e9599448300bcf4d824790829d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelS3DestinationStorageOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__29981d8a975fab7c52aa3bfeac79fa61307eee23ddbc49074d3b4b16e01f69cc)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelS3DestinationStorageOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationStorage"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationStorage"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelS3DestinationStorage"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2430f97ed0b09f3be0caad1921787d09134e046269412075fbc360ee3c8e7a99)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelS3DestinationStorageOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelS3DestinationStorageOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0f618ac9ac310e2aecc331c36e7574ef55d8c041d9143d7a8ba7073122a522d7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetExpectedBucketOwner")
    def reset_expected_bucket_owner(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExpectedBucketOwner", []))

    @jsii.member(jsii_name="resetOutputKeyTemplate")
    def reset_output_key_template(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOutputKeyTemplate", []))

    @jsii.member(jsii_name="resetOutputPrefix")
    def reset_output_prefix(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOutputPrefix", []))

    @builtins.property
    @jsii.member(jsii_name="bucketArnInput")
    def bucket_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "bucketArnInput"))

    @builtins.property
    @jsii.member(jsii_name="compressionTypeInput")
    def compression_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "compressionTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="expectedBucketOwnerInput")
    def expected_bucket_owner_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "expectedBucketOwnerInput"))

    @builtins.property
    @jsii.member(jsii_name="outputKeyTemplateInput")
    def output_key_template_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "outputKeyTemplateInput"))

    @builtins.property
    @jsii.member(jsii_name="outputPrefixInput")
    def output_prefix_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "outputPrefixInput"))

    @builtins.property
    @jsii.member(jsii_name="storageClassInput")
    def storage_class_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "storageClassInput"))

    @builtins.property
    @jsii.member(jsii_name="bucketArn")
    def bucket_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "bucketArn"))

    @bucket_arn.setter
    def bucket_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__456247e6c74789327b373ea796adafd0f87d8e91842d1fae15c5b585be0565c2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "bucketArn", value)

    @builtins.property
    @jsii.member(jsii_name="compressionType")
    def compression_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "compressionType"))

    @compression_type.setter
    def compression_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0f690f6ed8421ad8bef252f3e6f9d2cb75afe5aefe3aff5033021b878cff5ba0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "compressionType", value)

    @builtins.property
    @jsii.member(jsii_name="expectedBucketOwner")
    def expected_bucket_owner(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "expectedBucketOwner"))

    @expected_bucket_owner.setter
    def expected_bucket_owner(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__63c4f864be7c6d606edb2827ec5b2aca08fde08f7ccfa6e89862c86d1ea134d9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "expectedBucketOwner", value)

    @builtins.property
    @jsii.member(jsii_name="outputKeyTemplate")
    def output_key_template(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "outputKeyTemplate"))

    @output_key_template.setter
    def output_key_template(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__078adbc9e941ac0ccdfafc36bd4a72fbcbe987367a99dcce95910fa6f35d2ad7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "outputKeyTemplate", value)

    @builtins.property
    @jsii.member(jsii_name="outputPrefix")
    def output_prefix(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "outputPrefix"))

    @output_prefix.setter
    def output_prefix(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f618080fc355e78ae7c01b1b05d598f3bcfb1ea0eca2acb2585de3d4511fdc2a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "outputPrefix", value)

    @builtins.property
    @jsii.member(jsii_name="storageClass")
    def storage_class(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "storageClass"))

    @storage_class.setter
    def storage_class(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9beaf2a3f7a3d7b6cd684f2e013d0fe89c3aee7cb0987ef12f553cc413660455)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "storageClass", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3DestinationStorage"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3DestinationStorage"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelS3DestinationStorage"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__092ce2716054fadc3ffd311f4498175a739c658d7b54a0c9ae2cfd306eb63952)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTimeouts",
    jsii_struct_bases=[],
    name_mapping={"create": "create", "delete": "delete", "update": "update"},
)
class MskChannelTimeouts:
    def __init__(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#create MskChannel#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#delete MskChannel#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#update MskChannel#update}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__526f8b45fc4056fcada8f341bd85fb20c2d6fd9236bd4d781006cc288f72fd53)
            check_type(argname="argument create", value=create, expected_type=type_hints["create"])
            check_type(argname="argument delete", value=delete, expected_type=type_hints["delete"])
            check_type(argname="argument update", value=update, expected_type=type_hints["update"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if create is not None:
            self._values["create"] = create
        if delete is not None:
            self._values["delete"] = delete
        if update is not None:
            self._values["update"] = update

    @builtins.property
    def create(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#create MskChannel#create}
        '''
        result = self._values.get("create")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def delete(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#delete MskChannel#delete}
        '''
        result = self._values.get("delete")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def update(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#update MskChannel#update}
        '''
        result = self._values.get("update")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelTimeouts(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelTimeoutsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTimeoutsOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9a89000fe53c5b854b3f892084cfd0625a25c0921b3fd14de88931e002799c6c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @jsii.member(jsii_name="resetCreate")
    def reset_create(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreate", []))

    @jsii.member(jsii_name="resetDelete")
    def reset_delete(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDelete", []))

    @jsii.member(jsii_name="resetUpdate")
    def reset_update(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUpdate", []))

    @builtins.property
    @jsii.member(jsii_name="createInput")
    def create_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createInput"))

    @builtins.property
    @jsii.member(jsii_name="deleteInput")
    def delete_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "deleteInput"))

    @builtins.property
    @jsii.member(jsii_name="updateInput")
    def update_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "updateInput"))

    @builtins.property
    @jsii.member(jsii_name="create")
    def create(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "create"))

    @create.setter
    def create(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aa385fe601fb20a44ba38c866b03577ac23ef5262e083a90dbd8f98abea071b0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "create", value)

    @builtins.property
    @jsii.member(jsii_name="delete")
    def delete(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "delete"))

    @delete.setter
    def delete(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c6ad2641c620cc40f2bd4d7a4f7b905b547c375eec26b9a32209b70373b3e402)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "delete", value)

    @builtins.property
    @jsii.member(jsii_name="update")
    def update(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "update"))

    @update.setter
    def update(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5838aecae4af08a42801f5fc83ab74c2c8d3da3c35af35b13b0a1d946536dad7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "update", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTimeouts"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTimeouts"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__418551865de25750bffa4e562988cca11809c177673ce4c49cb4527f24ffac04)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "topic_arn": "topicArn",
        "record_converter": "recordConverter",
        "record_schema": "recordSchema",
    },
)
class MskChannelTopicConfiguration:
    def __init__(
        self,
        *,
        topic_arn: builtins.str,
        record_converter: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelTopicConfigurationRecordConverter", typing.Dict[builtins.str, typing.Any]]]]] = None,
        record_schema: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelTopicConfigurationRecordSchema", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param topic_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#topic_arn MskChannel#topic_arn}.
        :param record_converter: record_converter block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#record_converter MskChannel#record_converter}
        :param record_schema: record_schema block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#record_schema MskChannel#record_schema}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cdf30d4b388c921c0ba50b56620fd5c18f63b693b11b336c0b94db2943a8c5de)
            check_type(argname="argument topic_arn", value=topic_arn, expected_type=type_hints["topic_arn"])
            check_type(argname="argument record_converter", value=record_converter, expected_type=type_hints["record_converter"])
            check_type(argname="argument record_schema", value=record_schema, expected_type=type_hints["record_schema"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "topic_arn": topic_arn,
        }
        if record_converter is not None:
            self._values["record_converter"] = record_converter
        if record_schema is not None:
            self._values["record_schema"] = record_schema

    @builtins.property
    def topic_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#topic_arn MskChannel#topic_arn}.'''
        result = self._values.get("topic_arn")
        assert result is not None, "Required property 'topic_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def record_converter(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordConverter"]]]:
        '''record_converter block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#record_converter MskChannel#record_converter}
        '''
        result = self._values.get("record_converter")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordConverter"]]], result)

    @builtins.property
    def record_schema(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordSchema"]]]:
        '''record_schema block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#record_schema MskChannel#record_schema}
        '''
        result = self._values.get("record_schema")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordSchema"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelTopicConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelTopicConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0fbc24f594c03ce6a0dc7debf90610ae2ac8e0f470d86631fd59ef555d109d8f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MskChannelTopicConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dcf8d11cc0dce86283d65baab08d600cc826e17de03f2a2ad98bd0a6d7f51677)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelTopicConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6ff844318bf9054a52a3e44e75113f2f10b1a1d360d540a63230481e9edb751a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelTopicConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a500fb5e3ce5c5ca628370e44099ba5643052bf268e7d0c7e3b0f43ca787422c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putRecordConverter")
    def put_record_converter(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelTopicConfigurationRecordConverter", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7977bd9bb5a60c40d98c930677c8455d3c82e721062db95af56b830ce9d865ca)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRecordConverter", [value]))

    @jsii.member(jsii_name="putRecordSchema")
    def put_record_schema(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MskChannelTopicConfigurationRecordSchema", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fca9a029c6209ad74629b13ddd78cabce1f85d4e4f7c883856b567513c45713c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRecordSchema", [value]))

    @jsii.member(jsii_name="resetRecordConverter")
    def reset_record_converter(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRecordConverter", []))

    @jsii.member(jsii_name="resetRecordSchema")
    def reset_record_schema(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRecordSchema", []))

    @builtins.property
    @jsii.member(jsii_name="recordConverter")
    def record_converter(self) -> "MskChannelTopicConfigurationRecordConverterList":
        return typing.cast("MskChannelTopicConfigurationRecordConverterList", jsii.get(self, "recordConverter"))

    @builtins.property
    @jsii.member(jsii_name="recordSchema")
    def record_schema(self) -> "MskChannelTopicConfigurationRecordSchemaList":
        return typing.cast("MskChannelTopicConfigurationRecordSchemaList", jsii.get(self, "recordSchema"))

    @builtins.property
    @jsii.member(jsii_name="recordConverterInput")
    def record_converter_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordConverter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordConverter"]]], jsii.get(self, "recordConverterInput"))

    @builtins.property
    @jsii.member(jsii_name="recordSchemaInput")
    def record_schema_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordSchema"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordSchema"]]], jsii.get(self, "recordSchemaInput"))

    @builtins.property
    @jsii.member(jsii_name="topicArnInput")
    def topic_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "topicArnInput"))

    @builtins.property
    @jsii.member(jsii_name="topicArn")
    def topic_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "topicArn"))

    @topic_arn.setter
    def topic_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00dc2a0191929301e9063516c1be0e6ef48fc20f04993c091108c1a980e80346)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "topicArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc181f689a9c079ea3d0c8ceadf475161436e2f1025af9f77570af5a07850d53)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationRecordConverter",
    jsii_struct_bases=[],
    name_mapping={"value_converter": "valueConverter"},
)
class MskChannelTopicConfigurationRecordConverter:
    def __init__(self, *, value_converter: builtins.str) -> None:
        '''
        :param value_converter: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#value_converter MskChannel#value_converter}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__529b5bd82c2984226c854f0c964e512e474d3302fa6febf3a5f8b39093a47711)
            check_type(argname="argument value_converter", value=value_converter, expected_type=type_hints["value_converter"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "value_converter": value_converter,
        }

    @builtins.property
    def value_converter(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#value_converter MskChannel#value_converter}.'''
        result = self._values.get("value_converter")
        assert result is not None, "Required property 'value_converter' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelTopicConfigurationRecordConverter(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelTopicConfigurationRecordConverterList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationRecordConverterList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__91b4a795d60cf93cbd1a8ebeb1f44548c3003cc00de9ef9f2f622f3a44f548f7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelTopicConfigurationRecordConverterOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7a3af428870d4cef563e12d73329c9efcbb3ddecc0ac5cf17973ed5b48884538)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelTopicConfigurationRecordConverterOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordConverter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordConverter"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordConverter"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc6f5df26216902a9583b9b904ef0a48c81f77f56b128573af31678bf1301def)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelTopicConfigurationRecordConverterOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationRecordConverterOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4cc2074c2bbd7d0d0614b9835a95c720a609bd4ea9470c845ea2b48d033b7ecf)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="valueConverterInput")
    def value_converter_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "valueConverterInput"))

    @builtins.property
    @jsii.member(jsii_name="valueConverter")
    def value_converter(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "valueConverter"))

    @value_converter.setter
    def value_converter(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__60739058e9f488f041aad3c4989f77226e7192a8a9f68853765df9c2e9b49a97)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "valueConverter", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfigurationRecordConverter"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfigurationRecordConverter"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfigurationRecordConverter"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fbc9023e4dfa455ca0044ddb89ed355b5da94b12e750f3ad48e92346a0d75902)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationRecordSchema",
    jsii_struct_bases=[],
    name_mapping={"gsr_arn": "gsrArn"},
)
class MskChannelTopicConfigurationRecordSchema:
    def __init__(self, *, gsr_arn: builtins.str) -> None:
        '''
        :param gsr_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#gsr_arn MskChannel#gsr_arn}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6fea6fbff912345786781a4ce3cf504cf397b2b9e54f1dc16fee3599dfbf6db0)
            check_type(argname="argument gsr_arn", value=gsr_arn, expected_type=type_hints["gsr_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "gsr_arn": gsr_arn,
        }

    @builtins.property
    def gsr_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/msk_channel#gsr_arn MskChannel#gsr_arn}.'''
        result = self._values.get("gsr_arn")
        assert result is not None, "Required property 'gsr_arn' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MskChannelTopicConfigurationRecordSchema(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MskChannelTopicConfigurationRecordSchemaList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationRecordSchemaList",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        wraps_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param wraps_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__78825149ac99e5d8b54e79f3b88f7e133112c6971ba22b0248435926addf7b67)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MskChannelTopicConfigurationRecordSchemaOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f984a79e26e6530d7f99cbe862af5e291e693910246910a0d35d31d4c550e9f7)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MskChannelTopicConfigurationRecordSchemaOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordSchema"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordSchema"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MskChannelTopicConfigurationRecordSchema"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4e726765f8ff9bdf3adc976e3d7e869067c55481ca7569eff76a2d5f57395cdb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MskChannelTopicConfigurationRecordSchemaOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mskChannel.MskChannelTopicConfigurationRecordSchemaOutputReference",
):
    def __init__(
        self,
        terraform_resource: "_cdktn_78ede62e.IInterpolatingParent",
        terraform_attribute: builtins.str,
        complex_object_index: jsii.Number,
        complex_object_is_from_set: builtins.bool,
    ) -> None:
        '''
        :param terraform_resource: The parent resource.
        :param terraform_attribute: The attribute on the parent resource this class is referencing.
        :param complex_object_index: the index of this item in the list.
        :param complex_object_is_from_set: whether the list is wrapping a set (will add tolist() to be able to access an item via an index).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fd8363c55bb69a5a7fc6be547513595f55511e9e4bd1ff9351024e95f2864c14)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="gsrArnInput")
    def gsr_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "gsrArnInput"))

    @builtins.property
    @jsii.member(jsii_name="gsrArn")
    def gsr_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "gsrArn"))

    @gsr_arn.setter
    def gsr_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__69d54f130b40a180f714b57f69af47580786eceece84e2522a2d767e828c5a35)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "gsrArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfigurationRecordSchema"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfigurationRecordSchema"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MskChannelTopicConfigurationRecordSchema"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4b2d7deadee56bd879994b118c48c4a9b60349b1cd9353d57cbe1a2ff456605d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "MskChannel",
    "MskChannelConfig",
    "MskChannelEncryptionConfiguration",
    "MskChannelEncryptionConfigurationList",
    "MskChannelEncryptionConfigurationOutputReference",
    "MskChannelIcebergDestination",
    "MskChannelIcebergDestinationCatalog",
    "MskChannelIcebergDestinationCatalogList",
    "MskChannelIcebergDestinationCatalogOutputReference",
    "MskChannelIcebergDestinationDeadLetterQueueS3",
    "MskChannelIcebergDestinationDeadLetterQueueS3List",
    "MskChannelIcebergDestinationDeadLetterQueueS3OutputReference",
    "MskChannelIcebergDestinationDestinationTable",
    "MskChannelIcebergDestinationDestinationTableList",
    "MskChannelIcebergDestinationDestinationTableOutputReference",
    "MskChannelIcebergDestinationDestinationTablePartitionSpec",
    "MskChannelIcebergDestinationDestinationTablePartitionSpecList",
    "MskChannelIcebergDestinationDestinationTablePartitionSpecOutputReference",
    "MskChannelIcebergDestinationDestinationTablePartitionSpecSource",
    "MskChannelIcebergDestinationDestinationTablePartitionSpecSourceList",
    "MskChannelIcebergDestinationDestinationTablePartitionSpecSourceOutputReference",
    "MskChannelIcebergDestinationList",
    "MskChannelIcebergDestinationOutputReference",
    "MskChannelIcebergDestinationSchemaEvolution",
    "MskChannelIcebergDestinationSchemaEvolutionList",
    "MskChannelIcebergDestinationSchemaEvolutionOutputReference",
    "MskChannelIcebergDestinationTableCreation",
    "MskChannelIcebergDestinationTableCreationList",
    "MskChannelIcebergDestinationTableCreationOutputReference",
    "MskChannelLoggingInfo",
    "MskChannelLoggingInfoCloudwatchLogs",
    "MskChannelLoggingInfoCloudwatchLogsList",
    "MskChannelLoggingInfoCloudwatchLogsOutputReference",
    "MskChannelLoggingInfoFirehose",
    "MskChannelLoggingInfoFirehoseList",
    "MskChannelLoggingInfoFirehoseOutputReference",
    "MskChannelLoggingInfoList",
    "MskChannelLoggingInfoOutputReference",
    "MskChannelLoggingInfoS3",
    "MskChannelLoggingInfoS3List",
    "MskChannelLoggingInfoS3OutputReference",
    "MskChannelS3Destination",
    "MskChannelS3DestinationDeadLetterQueueS3",
    "MskChannelS3DestinationDeadLetterQueueS3List",
    "MskChannelS3DestinationDeadLetterQueueS3OutputReference",
    "MskChannelS3DestinationList",
    "MskChannelS3DestinationOutputReference",
    "MskChannelS3DestinationStorage",
    "MskChannelS3DestinationStorageList",
    "MskChannelS3DestinationStorageOutputReference",
    "MskChannelTimeouts",
    "MskChannelTimeoutsOutputReference",
    "MskChannelTopicConfiguration",
    "MskChannelTopicConfigurationList",
    "MskChannelTopicConfigurationOutputReference",
    "MskChannelTopicConfigurationRecordConverter",
    "MskChannelTopicConfigurationRecordConverterList",
    "MskChannelTopicConfigurationRecordConverterOutputReference",
    "MskChannelTopicConfigurationRecordSchema",
    "MskChannelTopicConfigurationRecordSchemaList",
    "MskChannelTopicConfigurationRecordSchemaOutputReference",
]

publication.publish()

def _typecheckingstub__8d4b275e4a6c1fe81b0050d7eb2f98b1f4993ee0cd3d4e0ee6e22092e96fdab9(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    channel_name: builtins.str,
    cluster_arn: builtins.str,
    encryption_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelEncryptionConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    iceberg_destination: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestination, typing.Dict[builtins.str, typing.Any]]]]] = None,
    logging_info: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfo, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    s3_destination: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelS3Destination, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[MskChannelTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    topic_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelTopicConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__78f5511c86089f364ee1c0c86b8d9654fe8c5f6146a3bbb36bb801d7b38f6f06(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c001b64d2edd0afe6ed8c6719a9f7663601239f280fd07519348ae26e723abed(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelEncryptionConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00850261ee623c6ae9e7efbbdaf94f68265413b383f9dc6ea4b4a84323f52f5d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestination, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__72f83b89a0768617e98e9d8da979177646f17a36e866592acc8f8248238837a0(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfo, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7378097acc4976b0a45bd55c3fd99b0ba7f689b2a10f7919c5db2b07f7cb3253(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelS3Destination, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b7f0e34d9a9891d260754d27f889ed8de64da196eadd6c929a765793767211e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelTopicConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c022c414c06c3a4b8f7ec98f7f9d463168469b068c533ec36347401238640e4e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__780ec2a32cb81a3946e13770778aa43a30a64d0eb40d376f600e025adafff35a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d4eb1030fbe8c394c378797d44597f94a921ee772df8b7625001ba3980659c7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c6fff9cbfdaf0ff81a57d42164059892e5c50fdc7d658e59749563140169cef9(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ed37a523afb72b427664a15c9b5f1f510dd91f6cdba61518aa0a500566a24d1e(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    channel_name: builtins.str,
    cluster_arn: builtins.str,
    encryption_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelEncryptionConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    iceberg_destination: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestination, typing.Dict[builtins.str, typing.Any]]]]] = None,
    logging_info: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfo, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    s3_destination: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelS3Destination, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[MskChannelTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    topic_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelTopicConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ad4f14cb4f102cce6bfe49760ca1dda136d6322efad2c0bf942641fe4ab5ab2(
    *,
    kms_key_arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f6342b5ce3b8297f4ab2d28be668f35b42d8b2b514e71658f0de1149efaf99ff(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8a7c86f52fff303257afdd2cd30926dc1585f3c99253b3c1e06556e63b79b49(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4b71d92c94d2ee9f4fb2927e8c9e2eee5b41d4b00762bf1e6151f3b12a5161c5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelEncryptionConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd29d0ec6c7e53261f7d79bf200b2778e97b25ca657ea61d048df2d27be6736e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25648ffc8f173f41c9476b86dac21f806f69cb6395b02d439b24df377389b84f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__806737303756585f42b08e91f49da66872a7110f245089b0aeb40e4d9e744c61(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelEncryptionConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__46f8d812dc6c0ef42d2ec11d788d672ac5a7f61c73426b5e942415342ac39961(
    *,
    append_only: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
    service_execution_role_arn: builtins.str,
    catalog: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationCatalog, typing.Dict[builtins.str, typing.Any]]]]] = None,
    compression_type: typing.Optional[builtins.str] = None,
    data_freshness_in_seconds: typing.Optional[jsii.Number] = None,
    dead_letter_queue_s3: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDeadLetterQueueS3, typing.Dict[builtins.str, typing.Any]]]]] = None,
    destination_table: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDestinationTable, typing.Dict[builtins.str, typing.Any]]]]] = None,
    schema_evolution: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationSchemaEvolution, typing.Dict[builtins.str, typing.Any]]]]] = None,
    table_creation: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationTableCreation, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__68672d669af55bc1af51bd209e9b5f0047650132d6bd823caa2cca87c31511ed(
    *,
    catalog_arn: typing.Optional[builtins.str] = None,
    warehouse_location: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__208559c10c958408051d2e1a0faff95a50abefb8c8b10e1b9d6890c2c8b39d68(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__300fcc646ff5adb575af7e4592454044ab2b4995b49cc6fe65af2237d62186b3(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__279eeec944328538277b4550f81876f8b9d0085b1093a1a35728870151bc9893(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestinationCatalog]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__40506a296819cca2e68008c68fc71cac07eb688b1ba8aa7c99486513b1cf2c72(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fae80dac25fd738c61f363bee5c482d0fc1122c1ffc1239ae27821b43057a13f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__db6a1974d4120f588757ddd2a63d0c36b49ca5358608a198c780797a53bbabba(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d21c151b8465619d2731405d7a15426a15a9de398e59213472e71cecb3e26f2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestinationCatalog]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0d98aeb8572e0b461bfabd409f26ba11780b1fc381a6c279f4c889069867c8b0(
    *,
    bucket_arn: builtins.str,
    error_output_prefix: typing.Optional[builtins.str] = None,
    expected_bucket_owner: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7de4bcb4829f8186f5d2e0556bff3aefd2fe3e797ef6d2ef7def80cb6fa032f1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bacc5cbb298e4a20194c4e30f38666045df46d51f9d5b209dca3775a2174c5fb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__971e3d918bf6303e035a009a0249722f69bc7fa415d4dcf0fe3e0e6e19b76a99(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestinationDeadLetterQueueS3]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b86482811e59edb0fa37de64cdd0002c81c88b01c7ac63316e0789d0c3f62fdc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d63f86d652db0c1e20204fe5ba5ca198a349d924b8f0ef5819ee13f05ae865f9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__878786889ac8dfbdb12d0e37889dfe7b4d0cd988e68aa222e27cb258c14f2556(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9d50953e6ce3886269819ac026ce2be85e90cd24fa37844969942192b180d59d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25e00fded2fb2277cc9ad6ab6637c6e5459f76d6da395d0b538e3c3d3f7ac48c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestinationDeadLetterQueueS3]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e115818f302f1dace1e11178d0de4b2199f94fab047a61869da73d208f149e9a(
    *,
    destination_database_name: typing.Optional[builtins.str] = None,
    destination_table_name: typing.Optional[builtins.str] = None,
    partition_spec: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDestinationTablePartitionSpec, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b06ee330a96517be0f15b0f647e7a7705b8db144489a908611a9742442726647(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c4842dd4ea2eb9b897af576c7462a9c7d8151a64941a59275e5dc1d1e8c5bef(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb21f6c059aed1cb19c028406dae859f5f3d957f7bb30ab88dae5db5e04894bf(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestinationDestinationTable]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6aef7b899fb8d3ce7e38a2e1900cbcd058c24ca4334cb8e6ccb3ec3a044c172e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8eae63a203e58947cd3249ff3c5c3183661d93bf1823e501056636ea4288a725(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDestinationTablePartitionSpec, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__517d7d9a58a7bd940a95760e72d0efd523b8867ef88c867721ff628ffba7349b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fe09d31687125add0d9a331534a38024ae8adc6fa7749d77a34839bc05f6e291(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__41eec64d14a20b6a05d3bca3908dc1ee8ddec1ea7a2de11528468018a1df786c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestinationDestinationTable]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a7c1750ed9a248a3eedd2fc257140460be3e7785e1003f822b8244c494130aa4(
    *,
    partition_strategy: builtins.str,
    source: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDestinationTablePartitionSpecSource, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e42d3dcb5c9b6d735e2b70ff16f7c61a872e36c547ed06b8ece51467789c5abe(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__653bb773864412fda1593c42317a4259608f2448ee8cc96caf133339bdc477f3(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8fd9922480a3e7c60cf0a4cd6489f2b9a59b28554f319e07301e73f9ea1c4aa(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestinationDestinationTablePartitionSpec]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25acefb47dc76995756efe6e69dc97450fce0dbb2509f894f4f33d2962735fce(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__52a9637321cf525b297c9e88dc6222c37fb0209a764b8c4abfcc43b6b4d76c6c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDestinationTablePartitionSpecSource, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3903a22bd9a717456d30534ff6d81525b83c09bd2da26105628cb4cde451570(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc6cec459d2e5845ec116d5b5aacbebdf6fc67682f149ae7ccc60b7d7b327b27(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestinationDestinationTablePartitionSpec]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3f3114b0a9e3d941a146b854c01df8c951ed8a3df67a67827bf406fafa1e8d6(
    *,
    source_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a88538c4bf93fd44ef29b704e0e67a0084103ddc7502df1592f0e788a7e63888(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__281ea7d88eb921fcbd18a39949e3021c44fce61f8bd406057dee8db525cf0bfe(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9998985c9c0022f9a422e4f4158648d287fdb7183fb4ff808024e62de55a183a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestinationDestinationTablePartitionSpecSource]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0a5e594dcbad1b092560517149e18a81f3e0080930a6da8f1e5ce4fdfee1bb7c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1ccf1a461b1e57ea576f4bc0d59827d84952d73d1c70f716da36ebc7a0e2fd7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9557ab8fec73f42d8e73a8c5fccdf755c1d5cd2bd2549e51a142d2b0172fc927(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestinationDestinationTablePartitionSpecSource]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__28a07f308f8e4af4bafa0fb4ab99894011fb3a0023bf33269ac1de431ef69803(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf1c0d2e708cc24550c095cf73fa97e421206d55a4f722a8f7946ccac476ba92(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ae3f95c85c973022f0d3f56da68b39dc19ac15b056d9d750e65bfb844532034(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestination]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c0bad03eef8ab0278f6220cd1451b987252533a2d41078a4858c8810ad63aba(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9fb2d08ac0c6712f4104cf4ea83aa6362ff5f859609c0bafcfef0608de144ada(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationCatalog, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e398c1613ebf100098364c3b7bac8836226c2533b3bc5ff8a993ad148d42fa0d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDeadLetterQueueS3, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__80301c7078bf6b0541f03bcb615bef728fc1bdaaf6cb1f0a9d822d64f3f8e4c6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationDestinationTable, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6c1b35c9cd2dd888ca30b8524a4367a7a3217ff9271976de5663f6288f862bc0(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationSchemaEvolution, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c8967a4a4df4c9f7366e86c27b34e6b59cbe4fc232e96a1258a1b27e09cce224(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelIcebergDestinationTableCreation, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a72952f1ed1aa65b203291b4e6fc581208d158ccb8aa55e7d6ab8d8491b02e6e(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9fc0fe186402868bd6f41b9ca7298bdc611b35de6ee033f8152dab003db5bc78(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d022cf3a36549fb51aa3b76d3939684b09376d768489d962b2bf8bf3f41d7b54(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7f1aba02ac7bab966e9a239e9ccc685e504334bded995a87f7d7864fcf27e65b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8f59a81d2b246689d2066415c4b84067ef4f4118f88c1cf92b2c446acc717d0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestination]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8c192d8b6b702040c42844817df61211464961ea84079dc98adb972a313e8540(
    *,
    enable_schema_evolution: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0731e6eb49fbd3755428c2c6e2739b1aa3da6b89c40a07c6822015209a0f8740(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__983616a976c2e474182e3ef76fa6d4df170d364b573ad0b2b6a6d290a45068e8(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f158cc541627bfaf613b76b2246a44ae9f53e7558376d56e78fed06eb07b983(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestinationSchemaEvolution]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c91c74e259ff93b5163eae7e7b26db2ff63e29d88440d74bec75717acf4ee3bb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4ce012e1bc802121bb649303fc809a4567d60defa1ccc458dd7a0f1a7eff21d9(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__97236ec370bedc33a419b30ddcd8f71c37de9404c140bf63a239bc9a2d396c02(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestinationSchemaEvolution]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83f25016da4249a3104efaa6477affcbf888ce555832a2dec1c2bbeb3dddd04b(
    *,
    enable_table_creation: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3aec420f87a681b8801c3f1270c0705887945fc9fd276fb088e983d710bac0c4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e32559ab836f14c818295756662ff9ff4c4f0da6eeece3c425651e5efb9e08b7(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00662154e196cfb98d9469b8027f536662ad1e0f586b4baa6896ef2c7b941573(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelIcebergDestinationTableCreation]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c598daaf912764eb9fc0c944bb6316c208f0e182a66dbcc5308c720be37211e9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a5da535b9eb04e36de6836f8bc72ed8e11968fa8c20589749d417a0326bc7d3a(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d1b41b9f26642e8c1c77cd138bc1aabbd190a3acf3cb90b6d1303861576bd7b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelIcebergDestinationTableCreation]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__31f4f2caba729471b5202e643633823fbdf7e34871b2aa7552bf8f0b04fc21a5(
    *,
    cloudwatch_logs: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfoCloudwatchLogs, typing.Dict[builtins.str, typing.Any]]]]] = None,
    firehose: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfoFirehose, typing.Dict[builtins.str, typing.Any]]]]] = None,
    s3: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfoS3, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dfe7a3a268ee06793f6bf653f974db50dbf44dfa5c605e684c62387daa2623f2(
    *,
    enabled: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
    log_group: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17d8c88378458c8696c72d8bab55834848fb2e62a778ddd9e74a9921cb129a2b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__64b26606bfc3ec6064d35aa941f10370ea280026843fb8d5f9aeb0696c898dd4(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__036dd7e6bbdc1824e69a4e730464b5d4a49e2ff8a324c9b4136b8250758f2d46(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelLoggingInfoCloudwatchLogs]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca60fa9cd5e29b9faa4eaa44a3cca1a261715b0302e1b76437b2f231b8ec83a4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0eda7cbb1a346aa1d94664754ce045595ea52b19cfb1ba21bcbbfa9b25740892(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4bbb5f17c6e164e371b7c498f03fa4f9be0bc4f8b4b71d8eb550e1b930b130a0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d4d6e7f5b3b49054da6ad4816a647e0415c6f883b5983ce6bdda393b33b64da1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelLoggingInfoCloudwatchLogs]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63f8b4d2801b468b548c64a63de2bef90d11766751bd3f18ed3c520a1eddac07(
    *,
    enabled: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
    delivery_stream: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3738a340235c364ec907edc2ed027d09685ce463bed7412d2d95207bc5cd342b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26948d05ad632040291fe2bd55a2fe2c42de445527b8994be51bea996927fb40(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7798c6707c107359ab6ec5219272c9ca47e57cad3c865e0487be10df0fb45866(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelLoggingInfoFirehose]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa47bc66215a30e6848bf0bae850dc848efbd971bb5421620b48eedb2ca267ab(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__87db42d9c385373750024cc43fbf5e463bc512ba898b641e3d342d4830bc5782(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f501cbeff710a3698b36bf09d3db221e42b3563ebf8ea82b6d799fb31b6e3ce(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__73e67ce744fd9988e06e96109167391d788f705863a10a8c4011d47a332bada3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelLoggingInfoFirehose]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6b97fecc981642c249986375f51b303574de3db533e211a5c715b9a89df639c7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0cf21fceff4c912c8a153d4f4ca8857aba2905c19a41b4040d47e5c6bb697a53(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a0de9d29f5cd38fda88894576cb323cfba29c0602782e74b313ba926bead2b2f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelLoggingInfo]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__51eefc647bb7e0c83f1d50e896b59c9725eda190e7e2803bbad398f3aaaa5e76(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e8d3aef615da7fb015b920bb9be43a0de12fec332c2913a83361b36c813d1080(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfoCloudwatchLogs, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c052f41ae17b11b4b033c8223cd930917f426eb3726187c8836e50b764622b97(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfoFirehose, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f6dca45187c7c78913bffff27dce50c9c871f63f3512d4a8c3bcea8fcb83abd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelLoggingInfoS3, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__876e8017bd02f522c2f10cd50a454f5f58c0ecb9d4989a6569598ba72f5ffe55(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelLoggingInfo]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee818029f5fdd9f2081169fe28066f90192bcafcb98998fd6e6d6f581c17244a(
    *,
    enabled: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
    bucket: typing.Optional[builtins.str] = None,
    prefix: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c567e8163ea4f476a2471b9e2c30f4d58265a260f13bb57ab1b0fdac652cb360(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__54b3b3f993d0d9a5ed3f5ee4f58aecada35461d635af905795efe0d464dff863(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17dfba96dfa5da6e5a563d637683b5caa6d2054646f9df5d0749f070cb8ca62b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelLoggingInfoS3]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__945c3ba1e6ebb56e896800bd26a21f4527080149009b184b2fb6b40275d61b43(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e2e3b20c46657b863db34b18d45c748f689bd5778b3118bf49b2a5004977d9c7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6b1d89fe5c87ec0010a0cfc6690029089730d5ef7230bef7a63df0985993d31b(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a1ccb334546eeec4167150c1a374ad38ee3e618d3ca8ad08a784bb7c301b9b93(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4aacfb8ed6eabea2e81aebb3ddbec6e0b249a73a1dc0a9cda341c8bd9952d75a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelLoggingInfoS3]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2ecd72eb076ab6afb6644ce7bb67a5898e6c3b87a43e6c22a6d09dec03c2bf56(
    *,
    service_execution_role_arn: builtins.str,
    data_freshness_in_seconds: typing.Optional[jsii.Number] = None,
    dead_letter_queue_s3: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelS3DestinationDeadLetterQueueS3, typing.Dict[builtins.str, typing.Any]]]]] = None,
    storage: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelS3DestinationStorage, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__afcadc80265cabaf12e2378076e32f94236239e62d53ea65cdb927d7303a0357(
    *,
    bucket_arn: builtins.str,
    error_output_prefix: typing.Optional[builtins.str] = None,
    expected_bucket_owner: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__440e8d854eff96ec6691d55c46bf2b182d9967d34dbe9afcba7abc19bb2e5d94(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__330ea3737c4f629201e8ad5fa41676ce1dc0e3ae0d225e443cbb7f11d4209bba(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4d60873527e46f3af29c4dc070c5f6976c385eea4dea560c58e80fb0749b42a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelS3DestinationDeadLetterQueueS3]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4784aa66f7a907445b70c4f6c6ae96488affea8534e739d14428585dd6099cc4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ea1ced78c3e31c25483bdc19bb06566a8881754c433b89fe8d993ecdbee4886f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__70bf779b628058dcae7063dd7ec9806d67472754f038155df799d93db3236eca(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ce778ea778f7889bf81339b1dc957f3124e1b20eed0e4b714262961fffc53ee1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0b87d5362f92aa126638980f4b8330bdbeebf01e3ca94fb001397b45259dabaa(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelS3DestinationDeadLetterQueueS3]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b2e2c907df706af8a58695d3ec74970f90e7d4fb34e257acf2891a80199d8b0a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8924df03600b6ddf8ca044f01ec7b8a5ef6a0fe220ec05d26abb44bd027ae684(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0da55e29c3e901b1d8670283ada513a3ab210d87995c4d12f36a083a20fbfb43(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelS3Destination]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__232b513081bea81b47e98c70ffc75cd431b67946d02fa5a37d3eb95a436ec5b0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2122a9167c73a22e9c8fb32477409da28ca4bd0e6e75ca090daa72415fcb53c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelS3DestinationDeadLetterQueueS3, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d29ac6c61b11ef83e9280fa9875dee336c62eaa389f996a38ac316d79d5e3418(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelS3DestinationStorage, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c30e2a0df409c80ebe6de7dd500a9c2b7c43e6adc065fe0fb814ef33ca2ea906(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c93ef7c890d73c6e4d01031eba11df89ad12ab4de7aba0dd2e43d63a1f702c1a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5e670dbcd2a0dd6c93108c5a0f011af599f152388112c422708e51d698fcce29(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelS3Destination]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60782f1834d3c7f9dca29da59413069676044c4fa4a02813731bd73007799858(
    *,
    bucket_arn: builtins.str,
    compression_type: builtins.str,
    storage_class: builtins.str,
    expected_bucket_owner: typing.Optional[builtins.str] = None,
    output_key_template: typing.Optional[builtins.str] = None,
    output_prefix: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3df4b362d3e5b63b1d42f8cba2622de28dc4a4e9599448300bcf4d824790829d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__29981d8a975fab7c52aa3bfeac79fa61307eee23ddbc49074d3b4b16e01f69cc(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2430f97ed0b09f3be0caad1921787d09134e046269412075fbc360ee3c8e7a99(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelS3DestinationStorage]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f618ac9ac310e2aecc331c36e7574ef55d8c041d9143d7a8ba7073122a522d7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__456247e6c74789327b373ea796adafd0f87d8e91842d1fae15c5b585be0565c2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f690f6ed8421ad8bef252f3e6f9d2cb75afe5aefe3aff5033021b878cff5ba0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63c4f864be7c6d606edb2827ec5b2aca08fde08f7ccfa6e89862c86d1ea134d9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__078adbc9e941ac0ccdfafc36bd4a72fbcbe987367a99dcce95910fa6f35d2ad7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f618080fc355e78ae7c01b1b05d598f3bcfb1ea0eca2acb2585de3d4511fdc2a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9beaf2a3f7a3d7b6cd684f2e013d0fe89c3aee7cb0987ef12f553cc413660455(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__092ce2716054fadc3ffd311f4498175a739c658d7b54a0c9ae2cfd306eb63952(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelS3DestinationStorage]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__526f8b45fc4056fcada8f341bd85fb20c2d6fd9236bd4d781006cc288f72fd53(
    *,
    create: typing.Optional[builtins.str] = None,
    delete: typing.Optional[builtins.str] = None,
    update: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9a89000fe53c5b854b3f892084cfd0625a25c0921b3fd14de88931e002799c6c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa385fe601fb20a44ba38c866b03577ac23ef5262e083a90dbd8f98abea071b0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c6ad2641c620cc40f2bd4d7a4f7b905b547c375eec26b9a32209b70373b3e402(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5838aecae4af08a42801f5fc83ab74c2c8d3da3c35af35b13b0a1d946536dad7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__418551865de25750bffa4e562988cca11809c177673ce4c49cb4527f24ffac04(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelTimeouts]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cdf30d4b388c921c0ba50b56620fd5c18f63b693b11b336c0b94db2943a8c5de(
    *,
    topic_arn: builtins.str,
    record_converter: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelTopicConfigurationRecordConverter, typing.Dict[builtins.str, typing.Any]]]]] = None,
    record_schema: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelTopicConfigurationRecordSchema, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0fbc24f594c03ce6a0dc7debf90610ae2ac8e0f470d86631fd59ef555d109d8f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dcf8d11cc0dce86283d65baab08d600cc826e17de03f2a2ad98bd0a6d7f51677(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ff844318bf9054a52a3e44e75113f2f10b1a1d360d540a63230481e9edb751a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelTopicConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a500fb5e3ce5c5ca628370e44099ba5643052bf268e7d0c7e3b0f43ca787422c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7977bd9bb5a60c40d98c930677c8455d3c82e721062db95af56b830ce9d865ca(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelTopicConfigurationRecordConverter, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fca9a029c6209ad74629b13ddd78cabce1f85d4e4f7c883856b567513c45713c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MskChannelTopicConfigurationRecordSchema, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00dc2a0191929301e9063516c1be0e6ef48fc20f04993c091108c1a980e80346(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc181f689a9c079ea3d0c8ceadf475161436e2f1025af9f77570af5a07850d53(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelTopicConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__529b5bd82c2984226c854f0c964e512e474d3302fa6febf3a5f8b39093a47711(
    *,
    value_converter: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__91b4a795d60cf93cbd1a8ebeb1f44548c3003cc00de9ef9f2f622f3a44f548f7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7a3af428870d4cef563e12d73329c9efcbb3ddecc0ac5cf17973ed5b48884538(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc6f5df26216902a9583b9b904ef0a48c81f77f56b128573af31678bf1301def(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelTopicConfigurationRecordConverter]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4cc2074c2bbd7d0d0614b9835a95c720a609bd4ea9470c845ea2b48d033b7ecf(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60739058e9f488f041aad3c4989f77226e7192a8a9f68853765df9c2e9b49a97(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fbc9023e4dfa455ca0044ddb89ed355b5da94b12e750f3ad48e92346a0d75902(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelTopicConfigurationRecordConverter]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6fea6fbff912345786781a4ce3cf504cf397b2b9e54f1dc16fee3599dfbf6db0(
    *,
    gsr_arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__78825149ac99e5d8b54e79f3b88f7e133112c6971ba22b0248435926addf7b67(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f984a79e26e6530d7f99cbe862af5e291e693910246910a0d35d31d4c550e9f7(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4e726765f8ff9bdf3adc976e3d7e869067c55481ca7569eff76a2d5f57395cdb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MskChannelTopicConfigurationRecordSchema]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fd8363c55bb69a5a7fc6be547513595f55511e9e4bd1ff9351024e95f2864c14(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__69d54f130b40a180f714b57f69af47580786eceece84e2522a2d767e828c5a35(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4b2d7deadee56bd879994b118c48c4a9b60349b1cd9353d57cbe1a2ff456605d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MskChannelTopicConfigurationRecordSchema]],
) -> None:
    """Type checking stubs"""
    pass
