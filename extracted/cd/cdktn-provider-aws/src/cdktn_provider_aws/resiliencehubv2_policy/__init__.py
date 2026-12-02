r'''
# `aws_resiliencehubv2_policy`

Refer to the Terraform Registry for docs: [`aws_resiliencehubv2_policy`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy).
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


class Resiliencehubv2Policy(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2Policy",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy aws_resiliencehubv2_policy}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        name: builtins.str,
        availability_slo: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyAvailabilitySlo", typing.Dict[builtins.str, typing.Any]]]]] = None,
        data_recovery: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyDataRecovery", typing.Dict[builtins.str, typing.Any]]]]] = None,
        description: typing.Optional[builtins.str] = None,
        kms_key_id: typing.Optional[builtins.str] = None,
        multi_az: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyMultiAz", typing.Dict[builtins.str, typing.Any]]]]] = None,
        multi_region: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyMultiRegion", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        sharing_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy aws_resiliencehubv2_policy} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#name Resiliencehubv2Policy#name}.
        :param availability_slo: availability_slo block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#availability_slo Resiliencehubv2Policy#availability_slo}
        :param data_recovery: data_recovery block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#data_recovery Resiliencehubv2Policy#data_recovery}
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#description Resiliencehubv2Policy#description}.
        :param kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#kms_key_id Resiliencehubv2Policy#kms_key_id}.
        :param multi_az: multi_az block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#multi_az Resiliencehubv2Policy#multi_az}
        :param multi_region: multi_region block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#multi_region Resiliencehubv2Policy#multi_region}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#region Resiliencehubv2Policy#region}
        :param sharing_enabled: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#sharing_enabled Resiliencehubv2Policy#sharing_enabled}.
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#tags Resiliencehubv2Policy#tags}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__61fcaba30febf7ebc8b75b0e68bb624dd27b407e18097298c2b21d62a0a8adee)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = Resiliencehubv2PolicyConfig(
            name=name,
            availability_slo=availability_slo,
            data_recovery=data_recovery,
            description=description,
            kms_key_id=kms_key_id,
            multi_az=multi_az,
            multi_region=multi_region,
            region=region,
            sharing_enabled=sharing_enabled,
            tags=tags,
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
        '''Generates CDKTN code for importing a Resiliencehubv2Policy resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the Resiliencehubv2Policy to import.
        :param import_from_id: The id of the existing Resiliencehubv2Policy that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the Resiliencehubv2Policy to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bb4cf3ae48d13e1ced094aa8adf36fe2e37d8c573e446402134afc6bba396958)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putAvailabilitySlo")
    def put_availability_slo(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyAvailabilitySlo", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7e518399bd405e3e1ab94034f6da31bfdb2968d6c1f6e4ae74a07684e6c73dce)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAvailabilitySlo", [value]))

    @jsii.member(jsii_name="putDataRecovery")
    def put_data_recovery(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyDataRecovery", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d2d5aa16a9dfac4566fb5326db2eeb63a367399c77ce84e88101d0120250aca)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDataRecovery", [value]))

    @jsii.member(jsii_name="putMultiAz")
    def put_multi_az(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyMultiAz", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7208bbe082408a8d84e3d8517c9919374bc8cb6dc4270c6ae5d11c95bfe4f966)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putMultiAz", [value]))

    @jsii.member(jsii_name="putMultiRegion")
    def put_multi_region(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyMultiRegion", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a72648d821a0dba9b243e1c648755d634ce6c8919e783258c5fada9dcd5a4cd5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putMultiRegion", [value]))

    @jsii.member(jsii_name="resetAvailabilitySlo")
    def reset_availability_slo(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAvailabilitySlo", []))

    @jsii.member(jsii_name="resetDataRecovery")
    def reset_data_recovery(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataRecovery", []))

    @jsii.member(jsii_name="resetDescription")
    def reset_description(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDescription", []))

    @jsii.member(jsii_name="resetKmsKeyId")
    def reset_kms_key_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKmsKeyId", []))

    @jsii.member(jsii_name="resetMultiAz")
    def reset_multi_az(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMultiAz", []))

    @jsii.member(jsii_name="resetMultiRegion")
    def reset_multi_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMultiRegion", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetSharingEnabled")
    def reset_sharing_enabled(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSharingEnabled", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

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
    @jsii.member(jsii_name="availabilitySlo")
    def availability_slo(self) -> "Resiliencehubv2PolicyAvailabilitySloList":
        return typing.cast("Resiliencehubv2PolicyAvailabilitySloList", jsii.get(self, "availabilitySlo"))

    @builtins.property
    @jsii.member(jsii_name="dataRecovery")
    def data_recovery(self) -> "Resiliencehubv2PolicyDataRecoveryList":
        return typing.cast("Resiliencehubv2PolicyDataRecoveryList", jsii.get(self, "dataRecovery"))

    @builtins.property
    @jsii.member(jsii_name="multiAz")
    def multi_az(self) -> "Resiliencehubv2PolicyMultiAzList":
        return typing.cast("Resiliencehubv2PolicyMultiAzList", jsii.get(self, "multiAz"))

    @builtins.property
    @jsii.member(jsii_name="multiRegion")
    def multi_region(self) -> "Resiliencehubv2PolicyMultiRegionList":
        return typing.cast("Resiliencehubv2PolicyMultiRegionList", jsii.get(self, "multiRegion"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="availabilitySloInput")
    def availability_slo_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyAvailabilitySlo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyAvailabilitySlo"]]], jsii.get(self, "availabilitySloInput"))

    @builtins.property
    @jsii.member(jsii_name="dataRecoveryInput")
    def data_recovery_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyDataRecovery"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyDataRecovery"]]], jsii.get(self, "dataRecoveryInput"))

    @builtins.property
    @jsii.member(jsii_name="descriptionInput")
    def description_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "descriptionInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyIdInput")
    def kms_key_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="multiAzInput")
    def multi_az_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiAz"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiAz"]]], jsii.get(self, "multiAzInput"))

    @builtins.property
    @jsii.member(jsii_name="multiRegionInput")
    def multi_region_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiRegion"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiRegion"]]], jsii.get(self, "multiRegionInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="sharingEnabledInput")
    def sharing_enabled_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "sharingEnabledInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="description")
    def description(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "description"))

    @description.setter
    def description(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ded35287d84680203817cfed35a1617cfa0a8654ddb25f15c38fbf7ada49009b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "description", value)

    @builtins.property
    @jsii.member(jsii_name="kmsKeyId")
    def kms_key_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyId"))

    @kms_key_id.setter
    def kms_key_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__45620da4972bab4f09f2c9b9503ccbdeb43b7b27b78cfc1cf3c132de9565e693)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyId", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__816b93dce695f4b21d90467a51b748301803063ff2dad4dd7dc65e34a7a18c01)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__51cac6433758ecc9fa8a5ee843c8595a2e67bfbcb53b19b3023a1306d6203936)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="sharingEnabled")
    def sharing_enabled(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "sharingEnabled"))

    @sharing_enabled.setter
    def sharing_enabled(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bd44c857b37a8e079a10702a5bcfa3afbcfbd4f523e58c5267e4e3f7700c6324)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sharingEnabled", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b201d5d53777374f3c2af6cb938a16e48873a62fa7725d2d3695e3d11f3c1bf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyAvailabilitySlo",
    jsii_struct_bases=[],
    name_mapping={"target": "target"},
)
class Resiliencehubv2PolicyAvailabilitySlo:
    def __init__(self, *, target: jsii.Number) -> None:
        '''
        :param target: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#target Resiliencehubv2Policy#target}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8594e2240d533c1d5a45450b10c8443356abdb6936c24b9aa35e4d9eed819594)
            check_type(argname="argument target", value=target, expected_type=type_hints["target"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "target": target,
        }

    @builtins.property
    def target(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#target Resiliencehubv2Policy#target}.'''
        result = self._values.get("target")
        assert result is not None, "Required property 'target' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2PolicyAvailabilitySlo(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Resiliencehubv2PolicyAvailabilitySloList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyAvailabilitySloList",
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
            type_hints = cached_type_hints(_typecheckingstub__9c6ad22e462581269dc71d92acdcd9a84ca74e6d2985c18abbffc0a413e2dd9c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Resiliencehubv2PolicyAvailabilitySloOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__60bc0d91b265aade285b932951eed169e18a43335cefd9450a1892298d0cea87)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Resiliencehubv2PolicyAvailabilitySloOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyAvailabilitySlo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyAvailabilitySlo"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyAvailabilitySlo"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0ac42b18ac59851464b6162b4264591147bc6137539c4f2638042dbda5da194b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2PolicyAvailabilitySloOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyAvailabilitySloOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__aa59b176658196739e1a7792cef3c320523e43fcbcfd6c106873fcbee9343afa)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="targetInput")
    def target_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "targetInput"))

    @builtins.property
    @jsii.member(jsii_name="target")
    def target(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "target"))

    @target.setter
    def target(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6ce99a7ea9381dee721ee16043f51947a55ae9babb3d033f1f5d39a2163c6bf3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "target", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyAvailabilitySlo"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyAvailabilitySlo"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyAvailabilitySlo"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__10ab48ef6f14df0dbfcdefe5d8ae4c7fe1b20e3df49630e043271412f5be3d2d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "name": "name",
        "availability_slo": "availabilitySlo",
        "data_recovery": "dataRecovery",
        "description": "description",
        "kms_key_id": "kmsKeyId",
        "multi_az": "multiAz",
        "multi_region": "multiRegion",
        "region": "region",
        "sharing_enabled": "sharingEnabled",
        "tags": "tags",
    },
)
class Resiliencehubv2PolicyConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        name: builtins.str,
        availability_slo: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyAvailabilitySlo", typing.Dict[builtins.str, typing.Any]]]]] = None,
        data_recovery: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyDataRecovery", typing.Dict[builtins.str, typing.Any]]]]] = None,
        description: typing.Optional[builtins.str] = None,
        kms_key_id: typing.Optional[builtins.str] = None,
        multi_az: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyMultiAz", typing.Dict[builtins.str, typing.Any]]]]] = None,
        multi_region: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2PolicyMultiRegion", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        sharing_enabled: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#name Resiliencehubv2Policy#name}.
        :param availability_slo: availability_slo block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#availability_slo Resiliencehubv2Policy#availability_slo}
        :param data_recovery: data_recovery block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#data_recovery Resiliencehubv2Policy#data_recovery}
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#description Resiliencehubv2Policy#description}.
        :param kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#kms_key_id Resiliencehubv2Policy#kms_key_id}.
        :param multi_az: multi_az block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#multi_az Resiliencehubv2Policy#multi_az}
        :param multi_region: multi_region block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#multi_region Resiliencehubv2Policy#multi_region}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#region Resiliencehubv2Policy#region}
        :param sharing_enabled: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#sharing_enabled Resiliencehubv2Policy#sharing_enabled}.
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#tags Resiliencehubv2Policy#tags}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ff36b493d9c56f814930d136eed0ee9287f957d7b6235c5f9eb7ea540197b7a)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument availability_slo", value=availability_slo, expected_type=type_hints["availability_slo"])
            check_type(argname="argument data_recovery", value=data_recovery, expected_type=type_hints["data_recovery"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument kms_key_id", value=kms_key_id, expected_type=type_hints["kms_key_id"])
            check_type(argname="argument multi_az", value=multi_az, expected_type=type_hints["multi_az"])
            check_type(argname="argument multi_region", value=multi_region, expected_type=type_hints["multi_region"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument sharing_enabled", value=sharing_enabled, expected_type=type_hints["sharing_enabled"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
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
        if availability_slo is not None:
            self._values["availability_slo"] = availability_slo
        if data_recovery is not None:
            self._values["data_recovery"] = data_recovery
        if description is not None:
            self._values["description"] = description
        if kms_key_id is not None:
            self._values["kms_key_id"] = kms_key_id
        if multi_az is not None:
            self._values["multi_az"] = multi_az
        if multi_region is not None:
            self._values["multi_region"] = multi_region
        if region is not None:
            self._values["region"] = region
        if sharing_enabled is not None:
            self._values["sharing_enabled"] = sharing_enabled
        if tags is not None:
            self._values["tags"] = tags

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
    def name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#name Resiliencehubv2Policy#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def availability_slo(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyAvailabilitySlo"]]]:
        '''availability_slo block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#availability_slo Resiliencehubv2Policy#availability_slo}
        '''
        result = self._values.get("availability_slo")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyAvailabilitySlo"]]], result)

    @builtins.property
    def data_recovery(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyDataRecovery"]]]:
        '''data_recovery block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#data_recovery Resiliencehubv2Policy#data_recovery}
        '''
        result = self._values.get("data_recovery")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyDataRecovery"]]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#description Resiliencehubv2Policy#description}.'''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def kms_key_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#kms_key_id Resiliencehubv2Policy#kms_key_id}.'''
        result = self._values.get("kms_key_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def multi_az(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiAz"]]]:
        '''multi_az block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#multi_az Resiliencehubv2Policy#multi_az}
        '''
        result = self._values.get("multi_az")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiAz"]]], result)

    @builtins.property
    def multi_region(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiRegion"]]]:
        '''multi_region block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#multi_region Resiliencehubv2Policy#multi_region}
        '''
        result = self._values.get("multi_region")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiRegion"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#region Resiliencehubv2Policy#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def sharing_enabled(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#sharing_enabled Resiliencehubv2Policy#sharing_enabled}.'''
        result = self._values.get("sharing_enabled")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#tags Resiliencehubv2Policy#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2PolicyConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyDataRecovery",
    jsii_struct_bases=[],
    name_mapping={"time_between_backups_in_minutes": "timeBetweenBackupsInMinutes"},
)
class Resiliencehubv2PolicyDataRecovery:
    def __init__(self, *, time_between_backups_in_minutes: jsii.Number) -> None:
        '''
        :param time_between_backups_in_minutes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#time_between_backups_in_minutes Resiliencehubv2Policy#time_between_backups_in_minutes}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b6559c965167b79ad6a340f8fa996b1bf83ff5c1e70cc583bd64f83870d3520)
            check_type(argname="argument time_between_backups_in_minutes", value=time_between_backups_in_minutes, expected_type=type_hints["time_between_backups_in_minutes"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "time_between_backups_in_minutes": time_between_backups_in_minutes,
        }

    @builtins.property
    def time_between_backups_in_minutes(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#time_between_backups_in_minutes Resiliencehubv2Policy#time_between_backups_in_minutes}.'''
        result = self._values.get("time_between_backups_in_minutes")
        assert result is not None, "Required property 'time_between_backups_in_minutes' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2PolicyDataRecovery(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Resiliencehubv2PolicyDataRecoveryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyDataRecoveryList",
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
            type_hints = cached_type_hints(_typecheckingstub__10d9f26de61cc0de71217edd2eb29e1dff1b1c2f83bbe10c74a7120a5f02be1a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Resiliencehubv2PolicyDataRecoveryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9de4d31069f0993b2b711e934edb44439d120e38fbd6fbbef43631164c0ded37)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Resiliencehubv2PolicyDataRecoveryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyDataRecovery"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyDataRecovery"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyDataRecovery"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5310bd393e521ddaafe7db502995600468df3ea117de3f0a0ed4d4cb3da1da20)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2PolicyDataRecoveryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyDataRecoveryOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__474f56869c40c4885e7fd2915eddc396327b8ad8ff5f75f0c63a6da1286ff5c8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="timeBetweenBackupsInMinutesInput")
    def time_between_backups_in_minutes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "timeBetweenBackupsInMinutesInput"))

    @builtins.property
    @jsii.member(jsii_name="timeBetweenBackupsInMinutes")
    def time_between_backups_in_minutes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "timeBetweenBackupsInMinutes"))

    @time_between_backups_in_minutes.setter
    def time_between_backups_in_minutes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f477c4ee40aa248a57b6e1a617bd75008c41f606de879f1a79faffed5b6aebf7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "timeBetweenBackupsInMinutes", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyDataRecovery"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyDataRecovery"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyDataRecovery"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5fa0768cccaa603f9216263b33fb4d3432425a8b85317ca75e387bd57973c5b2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyMultiAz",
    jsii_struct_bases=[],
    name_mapping={
        "disaster_recovery_approach": "disasterRecoveryApproach",
        "rpo_in_minutes": "rpoInMinutes",
        "rto_in_minutes": "rtoInMinutes",
    },
)
class Resiliencehubv2PolicyMultiAz:
    def __init__(
        self,
        *,
        disaster_recovery_approach: builtins.str,
        rpo_in_minutes: typing.Optional[jsii.Number] = None,
        rto_in_minutes: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param disaster_recovery_approach: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#disaster_recovery_approach Resiliencehubv2Policy#disaster_recovery_approach}.
        :param rpo_in_minutes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rpo_in_minutes Resiliencehubv2Policy#rpo_in_minutes}.
        :param rto_in_minutes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rto_in_minutes Resiliencehubv2Policy#rto_in_minutes}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eb321e3cb6ed2bfe36781b5aea1b90ea1141395438572fffef2d960e7dfdc632)
            check_type(argname="argument disaster_recovery_approach", value=disaster_recovery_approach, expected_type=type_hints["disaster_recovery_approach"])
            check_type(argname="argument rpo_in_minutes", value=rpo_in_minutes, expected_type=type_hints["rpo_in_minutes"])
            check_type(argname="argument rto_in_minutes", value=rto_in_minutes, expected_type=type_hints["rto_in_minutes"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "disaster_recovery_approach": disaster_recovery_approach,
        }
        if rpo_in_minutes is not None:
            self._values["rpo_in_minutes"] = rpo_in_minutes
        if rto_in_minutes is not None:
            self._values["rto_in_minutes"] = rto_in_minutes

    @builtins.property
    def disaster_recovery_approach(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#disaster_recovery_approach Resiliencehubv2Policy#disaster_recovery_approach}.'''
        result = self._values.get("disaster_recovery_approach")
        assert result is not None, "Required property 'disaster_recovery_approach' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def rpo_in_minutes(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rpo_in_minutes Resiliencehubv2Policy#rpo_in_minutes}.'''
        result = self._values.get("rpo_in_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def rto_in_minutes(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rto_in_minutes Resiliencehubv2Policy#rto_in_minutes}.'''
        result = self._values.get("rto_in_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2PolicyMultiAz(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Resiliencehubv2PolicyMultiAzList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyMultiAzList",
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
            type_hints = cached_type_hints(_typecheckingstub__a18c48ad6dcd333c25e12219c3cb1024dce13fc3b235f79fe26046f73e4940b8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "Resiliencehubv2PolicyMultiAzOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__67e280a49fb6c3c5350030c11520b6df2f4e6e0cbd27d16d875a3773e2407050)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Resiliencehubv2PolicyMultiAzOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiAz"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiAz"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiAz"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2862fd7d3ce4134d8afb49e346df55b6084c5ae7afb154d1b9d6160015e68bf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2PolicyMultiAzOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyMultiAzOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4e65e7b45aeeef091a5c4bf546bc424f21de78e70aa29eacb33b19c441690670)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetRpoInMinutes")
    def reset_rpo_in_minutes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRpoInMinutes", []))

    @jsii.member(jsii_name="resetRtoInMinutes")
    def reset_rto_in_minutes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRtoInMinutes", []))

    @builtins.property
    @jsii.member(jsii_name="disasterRecoveryApproachInput")
    def disaster_recovery_approach_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "disasterRecoveryApproachInput"))

    @builtins.property
    @jsii.member(jsii_name="rpoInMinutesInput")
    def rpo_in_minutes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "rpoInMinutesInput"))

    @builtins.property
    @jsii.member(jsii_name="rtoInMinutesInput")
    def rto_in_minutes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "rtoInMinutesInput"))

    @builtins.property
    @jsii.member(jsii_name="disasterRecoveryApproach")
    def disaster_recovery_approach(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "disasterRecoveryApproach"))

    @disaster_recovery_approach.setter
    def disaster_recovery_approach(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6abd5ff18a4837941509e22f9b00763e36f5399ce3cb38c07a473026b6b81774)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "disasterRecoveryApproach", value)

    @builtins.property
    @jsii.member(jsii_name="rpoInMinutes")
    def rpo_in_minutes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "rpoInMinutes"))

    @rpo_in_minutes.setter
    def rpo_in_minutes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__06fac9fa364dcdbc2914193f030a9ba0fc27259e167946e324dda32ae948eecd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "rpoInMinutes", value)

    @builtins.property
    @jsii.member(jsii_name="rtoInMinutes")
    def rto_in_minutes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "rtoInMinutes"))

    @rto_in_minutes.setter
    def rto_in_minutes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__90d6f801e67cf904d8993808b26eb7622cd43c634bfd299bddc51546e39c3428)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "rtoInMinutes", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyMultiAz"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyMultiAz"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyMultiAz"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__134349e87cab04e6197768da84ded1f6badc3a463d408be9f90f8d747ba8f448)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyMultiRegion",
    jsii_struct_bases=[],
    name_mapping={
        "disaster_recovery_approach": "disasterRecoveryApproach",
        "rpo_in_minutes": "rpoInMinutes",
        "rto_in_minutes": "rtoInMinutes",
    },
)
class Resiliencehubv2PolicyMultiRegion:
    def __init__(
        self,
        *,
        disaster_recovery_approach: builtins.str,
        rpo_in_minutes: typing.Optional[jsii.Number] = None,
        rto_in_minutes: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param disaster_recovery_approach: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#disaster_recovery_approach Resiliencehubv2Policy#disaster_recovery_approach}.
        :param rpo_in_minutes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rpo_in_minutes Resiliencehubv2Policy#rpo_in_minutes}.
        :param rto_in_minutes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rto_in_minutes Resiliencehubv2Policy#rto_in_minutes}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1783f8b2e8091672a1bfaac70a1ab8c62c74778b97789ce9dad4bb141088808)
            check_type(argname="argument disaster_recovery_approach", value=disaster_recovery_approach, expected_type=type_hints["disaster_recovery_approach"])
            check_type(argname="argument rpo_in_minutes", value=rpo_in_minutes, expected_type=type_hints["rpo_in_minutes"])
            check_type(argname="argument rto_in_minutes", value=rto_in_minutes, expected_type=type_hints["rto_in_minutes"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "disaster_recovery_approach": disaster_recovery_approach,
        }
        if rpo_in_minutes is not None:
            self._values["rpo_in_minutes"] = rpo_in_minutes
        if rto_in_minutes is not None:
            self._values["rto_in_minutes"] = rto_in_minutes

    @builtins.property
    def disaster_recovery_approach(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#disaster_recovery_approach Resiliencehubv2Policy#disaster_recovery_approach}.'''
        result = self._values.get("disaster_recovery_approach")
        assert result is not None, "Required property 'disaster_recovery_approach' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def rpo_in_minutes(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rpo_in_minutes Resiliencehubv2Policy#rpo_in_minutes}.'''
        result = self._values.get("rpo_in_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def rto_in_minutes(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_policy#rto_in_minutes Resiliencehubv2Policy#rto_in_minutes}.'''
        result = self._values.get("rto_in_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2PolicyMultiRegion(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Resiliencehubv2PolicyMultiRegionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyMultiRegionList",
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
            type_hints = cached_type_hints(_typecheckingstub__838eb43536903fd8f002a527070073418019fc74e168750d58a3915f412c8916)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Resiliencehubv2PolicyMultiRegionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17fba459152f2a2bb45e6ec47d43cb4aeb6f82284bab3dae266c3ad00cdafb81)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Resiliencehubv2PolicyMultiRegionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiRegion"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiRegion"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2PolicyMultiRegion"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a34c99f4e7016f41aa5eb96e4ea5efba9c3f796a07741217a538f63f468b9ebc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2PolicyMultiRegionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Policy.Resiliencehubv2PolicyMultiRegionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e62a2d5b1690df363694994a2a3f2f61607fbf88922a3e06eea2858d1aa9783e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetRpoInMinutes")
    def reset_rpo_in_minutes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRpoInMinutes", []))

    @jsii.member(jsii_name="resetRtoInMinutes")
    def reset_rto_in_minutes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRtoInMinutes", []))

    @builtins.property
    @jsii.member(jsii_name="disasterRecoveryApproachInput")
    def disaster_recovery_approach_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "disasterRecoveryApproachInput"))

    @builtins.property
    @jsii.member(jsii_name="rpoInMinutesInput")
    def rpo_in_minutes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "rpoInMinutesInput"))

    @builtins.property
    @jsii.member(jsii_name="rtoInMinutesInput")
    def rto_in_minutes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "rtoInMinutesInput"))

    @builtins.property
    @jsii.member(jsii_name="disasterRecoveryApproach")
    def disaster_recovery_approach(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "disasterRecoveryApproach"))

    @disaster_recovery_approach.setter
    def disaster_recovery_approach(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d7cf31a1d4794fd4d5d5f4cf9a46c7cb7fb06a9670138eb9ea65a1f298383b9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "disasterRecoveryApproach", value)

    @builtins.property
    @jsii.member(jsii_name="rpoInMinutes")
    def rpo_in_minutes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "rpoInMinutes"))

    @rpo_in_minutes.setter
    def rpo_in_minutes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ddb52418b6b3ef9db3957a9e6fcf7958dbd185bf812061552eb05b3f80077b3a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "rpoInMinutes", value)

    @builtins.property
    @jsii.member(jsii_name="rtoInMinutes")
    def rto_in_minutes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "rtoInMinutes"))

    @rto_in_minutes.setter
    def rto_in_minutes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f5683de4ee205078242a0888986c31a9f9a4f851d2d6cd9cfa071327ea6300de)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "rtoInMinutes", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyMultiRegion"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyMultiRegion"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2PolicyMultiRegion"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bb058a70414f84ea76e2e2edc2705108aefcebe410fae4eb43c141140636f6b5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "Resiliencehubv2Policy",
    "Resiliencehubv2PolicyAvailabilitySlo",
    "Resiliencehubv2PolicyAvailabilitySloList",
    "Resiliencehubv2PolicyAvailabilitySloOutputReference",
    "Resiliencehubv2PolicyConfig",
    "Resiliencehubv2PolicyDataRecovery",
    "Resiliencehubv2PolicyDataRecoveryList",
    "Resiliencehubv2PolicyDataRecoveryOutputReference",
    "Resiliencehubv2PolicyMultiAz",
    "Resiliencehubv2PolicyMultiAzList",
    "Resiliencehubv2PolicyMultiAzOutputReference",
    "Resiliencehubv2PolicyMultiRegion",
    "Resiliencehubv2PolicyMultiRegionList",
    "Resiliencehubv2PolicyMultiRegionOutputReference",
]

publication.publish()

def _typecheckingstub__61fcaba30febf7ebc8b75b0e68bb624dd27b407e18097298c2b21d62a0a8adee(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    name: builtins.str,
    availability_slo: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyAvailabilitySlo, typing.Dict[builtins.str, typing.Any]]]]] = None,
    data_recovery: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyDataRecovery, typing.Dict[builtins.str, typing.Any]]]]] = None,
    description: typing.Optional[builtins.str] = None,
    kms_key_id: typing.Optional[builtins.str] = None,
    multi_az: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyMultiAz, typing.Dict[builtins.str, typing.Any]]]]] = None,
    multi_region: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyMultiRegion, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    sharing_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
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

def _typecheckingstub__bb4cf3ae48d13e1ced094aa8adf36fe2e37d8c573e446402134afc6bba396958(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7e518399bd405e3e1ab94034f6da31bfdb2968d6c1f6e4ae74a07684e6c73dce(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyAvailabilitySlo, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d2d5aa16a9dfac4566fb5326db2eeb63a367399c77ce84e88101d0120250aca(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyDataRecovery, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7208bbe082408a8d84e3d8517c9919374bc8cb6dc4270c6ae5d11c95bfe4f966(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyMultiAz, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a72648d821a0dba9b243e1c648755d634ce6c8919e783258c5fada9dcd5a4cd5(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyMultiRegion, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ded35287d84680203817cfed35a1617cfa0a8654ddb25f15c38fbf7ada49009b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__45620da4972bab4f09f2c9b9503ccbdeb43b7b27b78cfc1cf3c132de9565e693(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__816b93dce695f4b21d90467a51b748301803063ff2dad4dd7dc65e34a7a18c01(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__51cac6433758ecc9fa8a5ee843c8595a2e67bfbcb53b19b3023a1306d6203936(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd44c857b37a8e079a10702a5bcfa3afbcfbd4f523e58c5267e4e3f7700c6324(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b201d5d53777374f3c2af6cb938a16e48873a62fa7725d2d3695e3d11f3c1bf(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8594e2240d533c1d5a45450b10c8443356abdb6936c24b9aa35e4d9eed819594(
    *,
    target: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c6ad22e462581269dc71d92acdcd9a84ca74e6d2985c18abbffc0a413e2dd9c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60bc0d91b265aade285b932951eed169e18a43335cefd9450a1892298d0cea87(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ac42b18ac59851464b6162b4264591147bc6137539c4f2638042dbda5da194b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Resiliencehubv2PolicyAvailabilitySlo]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa59b176658196739e1a7792cef3c320523e43fcbcfd6c106873fcbee9343afa(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ce99a7ea9381dee721ee16043f51947a55ae9babb3d033f1f5d39a2163c6bf3(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__10ab48ef6f14df0dbfcdefe5d8ae4c7fe1b20e3df49630e043271412f5be3d2d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Resiliencehubv2PolicyAvailabilitySlo]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ff36b493d9c56f814930d136eed0ee9287f957d7b6235c5f9eb7ea540197b7a(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: builtins.str,
    availability_slo: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyAvailabilitySlo, typing.Dict[builtins.str, typing.Any]]]]] = None,
    data_recovery: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyDataRecovery, typing.Dict[builtins.str, typing.Any]]]]] = None,
    description: typing.Optional[builtins.str] = None,
    kms_key_id: typing.Optional[builtins.str] = None,
    multi_az: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyMultiAz, typing.Dict[builtins.str, typing.Any]]]]] = None,
    multi_region: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2PolicyMultiRegion, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    sharing_enabled: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b6559c965167b79ad6a340f8fa996b1bf83ff5c1e70cc583bd64f83870d3520(
    *,
    time_between_backups_in_minutes: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__10d9f26de61cc0de71217edd2eb29e1dff1b1c2f83bbe10c74a7120a5f02be1a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9de4d31069f0993b2b711e934edb44439d120e38fbd6fbbef43631164c0ded37(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5310bd393e521ddaafe7db502995600468df3ea117de3f0a0ed4d4cb3da1da20(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Resiliencehubv2PolicyDataRecovery]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__474f56869c40c4885e7fd2915eddc396327b8ad8ff5f75f0c63a6da1286ff5c8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f477c4ee40aa248a57b6e1a617bd75008c41f606de879f1a79faffed5b6aebf7(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5fa0768cccaa603f9216263b33fb4d3432425a8b85317ca75e387bd57973c5b2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Resiliencehubv2PolicyDataRecovery]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eb321e3cb6ed2bfe36781b5aea1b90ea1141395438572fffef2d960e7dfdc632(
    *,
    disaster_recovery_approach: builtins.str,
    rpo_in_minutes: typing.Optional[jsii.Number] = None,
    rto_in_minutes: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a18c48ad6dcd333c25e12219c3cb1024dce13fc3b235f79fe26046f73e4940b8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__67e280a49fb6c3c5350030c11520b6df2f4e6e0cbd27d16d875a3773e2407050(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2862fd7d3ce4134d8afb49e346df55b6084c5ae7afb154d1b9d6160015e68bf(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Resiliencehubv2PolicyMultiAz]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4e65e7b45aeeef091a5c4bf546bc424f21de78e70aa29eacb33b19c441690670(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6abd5ff18a4837941509e22f9b00763e36f5399ce3cb38c07a473026b6b81774(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__06fac9fa364dcdbc2914193f030a9ba0fc27259e167946e324dda32ae948eecd(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__90d6f801e67cf904d8993808b26eb7622cd43c634bfd299bddc51546e39c3428(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__134349e87cab04e6197768da84ded1f6badc3a463d408be9f90f8d747ba8f448(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Resiliencehubv2PolicyMultiAz]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1783f8b2e8091672a1bfaac70a1ab8c62c74778b97789ce9dad4bb141088808(
    *,
    disaster_recovery_approach: builtins.str,
    rpo_in_minutes: typing.Optional[jsii.Number] = None,
    rto_in_minutes: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__838eb43536903fd8f002a527070073418019fc74e168750d58a3915f412c8916(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17fba459152f2a2bb45e6ec47d43cb4aeb6f82284bab3dae266c3ad00cdafb81(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a34c99f4e7016f41aa5eb96e4ea5efba9c3f796a07741217a538f63f468b9ebc(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Resiliencehubv2PolicyMultiRegion]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e62a2d5b1690df363694994a2a3f2f61607fbf88922a3e06eea2858d1aa9783e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d7cf31a1d4794fd4d5d5f4cf9a46c7cb7fb06a9670138eb9ea65a1f298383b9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ddb52418b6b3ef9db3957a9e6fcf7958dbd185bf812061552eb05b3f80077b3a(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f5683de4ee205078242a0888986c31a9f9a4f851d2d6cd9cfa071327ea6300de(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bb058a70414f84ea76e2e2edc2705108aefcebe410fae4eb43c141140636f6b5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Resiliencehubv2PolicyMultiRegion]],
) -> None:
    """Type checking stubs"""
    pass
