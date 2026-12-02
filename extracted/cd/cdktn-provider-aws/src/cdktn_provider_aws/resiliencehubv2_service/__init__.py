r'''
# `aws_resiliencehubv2_service`

Refer to the Terraform Registry for docs: [`aws_resiliencehubv2_service`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service).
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


class Resiliencehubv2Service(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2Service",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service aws_resiliencehubv2_service}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        name: builtins.str,
        regions: typing.Sequence[builtins.str],
        associated_system: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServiceAssociatedSystem", typing.Dict[builtins.str, typing.Any]]]]] = None,
        dependency_discovery: typing.Optional[builtins.str] = None,
        description: typing.Optional[builtins.str] = None,
        kms_key_id: typing.Optional[builtins.str] = None,
        permission_model: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServicePermissionModel", typing.Dict[builtins.str, typing.Any]]]]] = None,
        policy_arn: typing.Optional[builtins.str] = None,
        region: typing.Optional[builtins.str] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service aws_resiliencehubv2_service} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#name Resiliencehubv2Service#name}.
        :param regions: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#regions Resiliencehubv2Service#regions}.
        :param associated_system: associated_system block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#associated_system Resiliencehubv2Service#associated_system}
        :param dependency_discovery: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#dependency_discovery Resiliencehubv2Service#dependency_discovery}.
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#description Resiliencehubv2Service#description}.
        :param kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#kms_key_id Resiliencehubv2Service#kms_key_id}.
        :param permission_model: permission_model block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#permission_model Resiliencehubv2Service#permission_model}
        :param policy_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#policy_arn Resiliencehubv2Service#policy_arn}.
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#region Resiliencehubv2Service#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#tags Resiliencehubv2Service#tags}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__037715915498ff909a20bb509b42d67e5f74a50b52a1151a9d4a803c55c11507)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = Resiliencehubv2ServiceConfig(
            name=name,
            regions=regions,
            associated_system=associated_system,
            dependency_discovery=dependency_discovery,
            description=description,
            kms_key_id=kms_key_id,
            permission_model=permission_model,
            policy_arn=policy_arn,
            region=region,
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
        '''Generates CDKTN code for importing a Resiliencehubv2Service resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the Resiliencehubv2Service to import.
        :param import_from_id: The id of the existing Resiliencehubv2Service that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the Resiliencehubv2Service to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a0e59ff9d0439b54d9af33eb26ca777804908a675ff981a8c0c7d414cdf236eb)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putAssociatedSystem")
    def put_associated_system(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServiceAssociatedSystem", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__29c422d65bee56dfe2a2d3f294160dcabb867ba6b3ccd69a6b6d5e1fc8391233)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAssociatedSystem", [value]))

    @jsii.member(jsii_name="putPermissionModel")
    def put_permission_model(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServicePermissionModel", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a211b25eccff27a0ecc6cf6a36b2a85f41c2dc475500ac6487f8d3456bb26165)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPermissionModel", [value]))

    @jsii.member(jsii_name="resetAssociatedSystem")
    def reset_associated_system(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAssociatedSystem", []))

    @jsii.member(jsii_name="resetDependencyDiscovery")
    def reset_dependency_discovery(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDependencyDiscovery", []))

    @jsii.member(jsii_name="resetDescription")
    def reset_description(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDescription", []))

    @jsii.member(jsii_name="resetKmsKeyId")
    def reset_kms_key_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKmsKeyId", []))

    @jsii.member(jsii_name="resetPermissionModel")
    def reset_permission_model(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPermissionModel", []))

    @jsii.member(jsii_name="resetPolicyArn")
    def reset_policy_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPolicyArn", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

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
    @jsii.member(jsii_name="associatedSystem")
    def associated_system(self) -> "Resiliencehubv2ServiceAssociatedSystemList":
        return typing.cast("Resiliencehubv2ServiceAssociatedSystemList", jsii.get(self, "associatedSystem"))

    @builtins.property
    @jsii.member(jsii_name="permissionModel")
    def permission_model(self) -> "Resiliencehubv2ServicePermissionModelList":
        return typing.cast("Resiliencehubv2ServicePermissionModelList", jsii.get(self, "permissionModel"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="associatedSystemInput")
    def associated_system_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServiceAssociatedSystem"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServiceAssociatedSystem"]]], jsii.get(self, "associatedSystemInput"))

    @builtins.property
    @jsii.member(jsii_name="dependencyDiscoveryInput")
    def dependency_discovery_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "dependencyDiscoveryInput"))

    @builtins.property
    @jsii.member(jsii_name="descriptionInput")
    def description_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "descriptionInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyIdInput")
    def kms_key_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="permissionModelInput")
    def permission_model_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModel"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModel"]]], jsii.get(self, "permissionModelInput"))

    @builtins.property
    @jsii.member(jsii_name="policyArnInput")
    def policy_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "policyArnInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="regionsInput")
    def regions_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "regionsInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="dependencyDiscovery")
    def dependency_discovery(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "dependencyDiscovery"))

    @dependency_discovery.setter
    def dependency_discovery(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a1de4dd063e7792cef62d9ae41d364ae06b67504d5cf2bf068f36b0ba00f5eb2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dependencyDiscovery", value)

    @builtins.property
    @jsii.member(jsii_name="description")
    def description(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "description"))

    @description.setter
    def description(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3a832c2b4a4fb271daafa417e3d5c50dc8e4f57d51d7dd7851a3c2aafae148e3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "description", value)

    @builtins.property
    @jsii.member(jsii_name="kmsKeyId")
    def kms_key_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyId"))

    @kms_key_id.setter
    def kms_key_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d33167a6b6dd1eefc55040679557bd8e9dd4d7664604ed9edcb25c6f23b0509f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyId", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30bbbfba9f1d1673ae20f7f4f81af75563d885e7bc498f3bce635e2bf71125b0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="policyArn")
    def policy_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "policyArn"))

    @policy_arn.setter
    def policy_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fc7885b18ada9f96bc3164387c134d1d8465152bbd601d12f19bad9a4ba79d40)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "policyArn", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__964f1658fee656a492a50feb2b2b644167524fbb1fa87cffb526f71ab1954130)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="regions")
    def regions(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "regions"))

    @regions.setter
    def regions(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e575eb8f32096bb71b1513f9c491528dab4f3e3e8b018f71bc04bf9cd67ae959)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "regions", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93ffdb42157c881d8f2ff8c962fb86e5b5fe76ffa835c6e73d070cb7a8630468)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServiceAssociatedSystem",
    jsii_struct_bases=[],
    name_mapping={"system_arn": "systemArn", "user_journey_ids": "userJourneyIds"},
)
class Resiliencehubv2ServiceAssociatedSystem:
    def __init__(
        self,
        *,
        system_arn: builtins.str,
        user_journey_ids: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param system_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#system_arn Resiliencehubv2Service#system_arn}.
        :param user_journey_ids: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#user_journey_ids Resiliencehubv2Service#user_journey_ids}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__639adc12ee100c2f72af970f26ee689a4a0854262c73ee53e3da9603474e09ca)
            check_type(argname="argument system_arn", value=system_arn, expected_type=type_hints["system_arn"])
            check_type(argname="argument user_journey_ids", value=user_journey_ids, expected_type=type_hints["user_journey_ids"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "system_arn": system_arn,
        }
        if user_journey_ids is not None:
            self._values["user_journey_ids"] = user_journey_ids

    @builtins.property
    def system_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#system_arn Resiliencehubv2Service#system_arn}.'''
        result = self._values.get("system_arn")
        assert result is not None, "Required property 'system_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def user_journey_ids(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#user_journey_ids Resiliencehubv2Service#user_journey_ids}.'''
        result = self._values.get("user_journey_ids")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2ServiceAssociatedSystem(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Resiliencehubv2ServiceAssociatedSystemList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServiceAssociatedSystemList",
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
            type_hints = cached_type_hints(_typecheckingstub__7640264a5414eaefada90fcbfdb69a8f158feff6bf0d0a9504428e4a33110990)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Resiliencehubv2ServiceAssociatedSystemOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b2749b77b9f240fd9cc90742e99d41b553796445bf5e0163030e3026f2240d9b)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Resiliencehubv2ServiceAssociatedSystemOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServiceAssociatedSystem"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServiceAssociatedSystem"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServiceAssociatedSystem"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5e33008be9b5b0938ab5b3eb6f61d2b5746020dde7da643c7e1897d7bfcfd6ba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2ServiceAssociatedSystemOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServiceAssociatedSystemOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4b55e8553b83347cd4e5ca52acc8857f05338b97649f2a8245e06c7d739896f2)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetUserJourneyIds")
    def reset_user_journey_ids(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUserJourneyIds", []))

    @builtins.property
    @jsii.member(jsii_name="systemArnInput")
    def system_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "systemArnInput"))

    @builtins.property
    @jsii.member(jsii_name="userJourneyIdsInput")
    def user_journey_ids_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "userJourneyIdsInput"))

    @builtins.property
    @jsii.member(jsii_name="systemArn")
    def system_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "systemArn"))

    @system_arn.setter
    def system_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__18cf7fb413b2345295bf4b94b1f908951a3b603e542566e0121bbe1af302c25b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "systemArn", value)

    @builtins.property
    @jsii.member(jsii_name="userJourneyIds")
    def user_journey_ids(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "userJourneyIds"))

    @user_journey_ids.setter
    def user_journey_ids(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__590a6c77a2275ff94eae57ac486b4b897df87a6edeee0f585d4c1dff4df61fa6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "userJourneyIds", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServiceAssociatedSystem"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServiceAssociatedSystem"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServiceAssociatedSystem"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d7716f3381b5c22f298fc5e3b9beba46e3ba1b660f54f353fe25c30322bfa797)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServiceConfig",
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
        "regions": "regions",
        "associated_system": "associatedSystem",
        "dependency_discovery": "dependencyDiscovery",
        "description": "description",
        "kms_key_id": "kmsKeyId",
        "permission_model": "permissionModel",
        "policy_arn": "policyArn",
        "region": "region",
        "tags": "tags",
    },
)
class Resiliencehubv2ServiceConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        regions: typing.Sequence[builtins.str],
        associated_system: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServiceAssociatedSystem", typing.Dict[builtins.str, typing.Any]]]]] = None,
        dependency_discovery: typing.Optional[builtins.str] = None,
        description: typing.Optional[builtins.str] = None,
        kms_key_id: typing.Optional[builtins.str] = None,
        permission_model: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServicePermissionModel", typing.Dict[builtins.str, typing.Any]]]]] = None,
        policy_arn: typing.Optional[builtins.str] = None,
        region: typing.Optional[builtins.str] = None,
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
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#name Resiliencehubv2Service#name}.
        :param regions: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#regions Resiliencehubv2Service#regions}.
        :param associated_system: associated_system block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#associated_system Resiliencehubv2Service#associated_system}
        :param dependency_discovery: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#dependency_discovery Resiliencehubv2Service#dependency_discovery}.
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#description Resiliencehubv2Service#description}.
        :param kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#kms_key_id Resiliencehubv2Service#kms_key_id}.
        :param permission_model: permission_model block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#permission_model Resiliencehubv2Service#permission_model}
        :param policy_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#policy_arn Resiliencehubv2Service#policy_arn}.
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#region Resiliencehubv2Service#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#tags Resiliencehubv2Service#tags}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7c3d7f94b6e2684b69bc8ca8c22e43497c53384b72717ec2af1658f0b2bd05a9)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument regions", value=regions, expected_type=type_hints["regions"])
            check_type(argname="argument associated_system", value=associated_system, expected_type=type_hints["associated_system"])
            check_type(argname="argument dependency_discovery", value=dependency_discovery, expected_type=type_hints["dependency_discovery"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument kms_key_id", value=kms_key_id, expected_type=type_hints["kms_key_id"])
            check_type(argname="argument permission_model", value=permission_model, expected_type=type_hints["permission_model"])
            check_type(argname="argument policy_arn", value=policy_arn, expected_type=type_hints["policy_arn"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
            "regions": regions,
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
        if associated_system is not None:
            self._values["associated_system"] = associated_system
        if dependency_discovery is not None:
            self._values["dependency_discovery"] = dependency_discovery
        if description is not None:
            self._values["description"] = description
        if kms_key_id is not None:
            self._values["kms_key_id"] = kms_key_id
        if permission_model is not None:
            self._values["permission_model"] = permission_model
        if policy_arn is not None:
            self._values["policy_arn"] = policy_arn
        if region is not None:
            self._values["region"] = region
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#name Resiliencehubv2Service#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def regions(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#regions Resiliencehubv2Service#regions}.'''
        result = self._values.get("regions")
        assert result is not None, "Required property 'regions' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def associated_system(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServiceAssociatedSystem"]]]:
        '''associated_system block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#associated_system Resiliencehubv2Service#associated_system}
        '''
        result = self._values.get("associated_system")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServiceAssociatedSystem"]]], result)

    @builtins.property
    def dependency_discovery(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#dependency_discovery Resiliencehubv2Service#dependency_discovery}.'''
        result = self._values.get("dependency_discovery")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#description Resiliencehubv2Service#description}.'''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def kms_key_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#kms_key_id Resiliencehubv2Service#kms_key_id}.'''
        result = self._values.get("kms_key_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def permission_model(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModel"]]]:
        '''permission_model block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#permission_model Resiliencehubv2Service#permission_model}
        '''
        result = self._values.get("permission_model")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModel"]]], result)

    @builtins.property
    def policy_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#policy_arn Resiliencehubv2Service#policy_arn}.'''
        result = self._values.get("policy_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#region Resiliencehubv2Service#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#tags Resiliencehubv2Service#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2ServiceConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServicePermissionModel",
    jsii_struct_bases=[],
    name_mapping={
        "invoker_role_name": "invokerRoleName",
        "cross_account_role": "crossAccountRole",
    },
)
class Resiliencehubv2ServicePermissionModel:
    def __init__(
        self,
        *,
        invoker_role_name: builtins.str,
        cross_account_role: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServicePermissionModelCrossAccountRole", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param invoker_role_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#invoker_role_name Resiliencehubv2Service#invoker_role_name}.
        :param cross_account_role: cross_account_role block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#cross_account_role Resiliencehubv2Service#cross_account_role}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ed114b5e5547d9b27af511f44935c730d6474497a0024a8953b0da5a58e92a40)
            check_type(argname="argument invoker_role_name", value=invoker_role_name, expected_type=type_hints["invoker_role_name"])
            check_type(argname="argument cross_account_role", value=cross_account_role, expected_type=type_hints["cross_account_role"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "invoker_role_name": invoker_role_name,
        }
        if cross_account_role is not None:
            self._values["cross_account_role"] = cross_account_role

    @builtins.property
    def invoker_role_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#invoker_role_name Resiliencehubv2Service#invoker_role_name}.'''
        result = self._values.get("invoker_role_name")
        assert result is not None, "Required property 'invoker_role_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def cross_account_role(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModelCrossAccountRole"]]]:
        '''cross_account_role block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#cross_account_role Resiliencehubv2Service#cross_account_role}
        '''
        result = self._values.get("cross_account_role")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModelCrossAccountRole"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2ServicePermissionModel(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServicePermissionModelCrossAccountRole",
    jsii_struct_bases=[],
    name_mapping={
        "cross_account_role_arn": "crossAccountRoleArn",
        "external_id": "externalId",
    },
)
class Resiliencehubv2ServicePermissionModelCrossAccountRole:
    def __init__(
        self,
        *,
        cross_account_role_arn: builtins.str,
        external_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param cross_account_role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#cross_account_role_arn Resiliencehubv2Service#cross_account_role_arn}.
        :param external_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#external_id Resiliencehubv2Service#external_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__37597eee9f3e483ffb537920c14b3c381164c647bde1fc749b296a05126067cb)
            check_type(argname="argument cross_account_role_arn", value=cross_account_role_arn, expected_type=type_hints["cross_account_role_arn"])
            check_type(argname="argument external_id", value=external_id, expected_type=type_hints["external_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "cross_account_role_arn": cross_account_role_arn,
        }
        if external_id is not None:
            self._values["external_id"] = external_id

    @builtins.property
    def cross_account_role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#cross_account_role_arn Resiliencehubv2Service#cross_account_role_arn}.'''
        result = self._values.get("cross_account_role_arn")
        assert result is not None, "Required property 'cross_account_role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def external_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/resiliencehubv2_service#external_id Resiliencehubv2Service#external_id}.'''
        result = self._values.get("external_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Resiliencehubv2ServicePermissionModelCrossAccountRole(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Resiliencehubv2ServicePermissionModelCrossAccountRoleList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServicePermissionModelCrossAccountRoleList",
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
            type_hints = cached_type_hints(_typecheckingstub__34d37fc2bed7a8a0b4b0146288f5b9acfec5849def8b9427e163ad726dab73af)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Resiliencehubv2ServicePermissionModelCrossAccountRoleOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c07b09a882ab21e05d112ba24bae3ba21737527ad636b12db27949bdf26f2f32)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Resiliencehubv2ServicePermissionModelCrossAccountRoleOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModelCrossAccountRole"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModelCrossAccountRole"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModelCrossAccountRole"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5aaa9c0b107ca85a3a068d3200d730f9b192c28a483dd67d8bf4c0d81e6f5d77)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2ServicePermissionModelCrossAccountRoleOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServicePermissionModelCrossAccountRoleOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1babf5b105819c9e8b8dfabab2ee8ef48409f3bc5099f2b5fd2c3a7e945dc49c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetExternalId")
    def reset_external_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExternalId", []))

    @builtins.property
    @jsii.member(jsii_name="crossAccountRoleArnInput")
    def cross_account_role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "crossAccountRoleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="externalIdInput")
    def external_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "externalIdInput"))

    @builtins.property
    @jsii.member(jsii_name="crossAccountRoleArn")
    def cross_account_role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "crossAccountRoleArn"))

    @cross_account_role_arn.setter
    def cross_account_role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f213049ef70df85a0545947509e622b9ca068a0163d047d3193dc1a2db78f34d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "crossAccountRoleArn", value)

    @builtins.property
    @jsii.member(jsii_name="externalId")
    def external_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "externalId"))

    @external_id.setter
    def external_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__425f55574f827b2e6d7776ed93b0fa1c181b80da04cab3f74d7bbbc2cc6095ee)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "externalId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServicePermissionModelCrossAccountRole"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServicePermissionModelCrossAccountRole"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServicePermissionModelCrossAccountRole"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__25fea9a165c9f869d5fcae29093cda614a14a41ae20da9917b0dbf86cfe2de79)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2ServicePermissionModelList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServicePermissionModelList",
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
            type_hints = cached_type_hints(_typecheckingstub__a541baa7f95ebe7adc1dc51ed9c656b22c641243b9cf660fe65197204f1e0fd3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Resiliencehubv2ServicePermissionModelOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ea9548668dd592d0e336e0dfe1efcb8573860047dc1c91b3add0a492937b043f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Resiliencehubv2ServicePermissionModelOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModel"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModel"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModel"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__74d89e898fb996ce5cbe48142a6ab3dde5bd3c2f568da1c5c91e04c77bc57976)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Resiliencehubv2ServicePermissionModelOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.resiliencehubv2Service.Resiliencehubv2ServicePermissionModelOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__6433a3419ee4717d0d1e7acede993b9e891c8be81d542d2706e0c65a9430337e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCrossAccountRole")
    def put_cross_account_role(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Resiliencehubv2ServicePermissionModelCrossAccountRole", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1deec21a9d316f2f199594093e24dc678ed8688f915983e1c16a0efe734b1b03)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCrossAccountRole", [value]))

    @jsii.member(jsii_name="resetCrossAccountRole")
    def reset_cross_account_role(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCrossAccountRole", []))

    @builtins.property
    @jsii.member(jsii_name="crossAccountRole")
    def cross_account_role(
        self,
    ) -> "Resiliencehubv2ServicePermissionModelCrossAccountRoleList":
        return typing.cast("Resiliencehubv2ServicePermissionModelCrossAccountRoleList", jsii.get(self, "crossAccountRole"))

    @builtins.property
    @jsii.member(jsii_name="crossAccountRoleInput")
    def cross_account_role_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModelCrossAccountRole"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Resiliencehubv2ServicePermissionModelCrossAccountRole"]]], jsii.get(self, "crossAccountRoleInput"))

    @builtins.property
    @jsii.member(jsii_name="invokerRoleNameInput")
    def invoker_role_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "invokerRoleNameInput"))

    @builtins.property
    @jsii.member(jsii_name="invokerRoleName")
    def invoker_role_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "invokerRoleName"))

    @invoker_role_name.setter
    def invoker_role_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__69f91572928e1769191b4d6f57f8916bc5ce39fe60d7dca0ab58512ee3062628)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "invokerRoleName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServicePermissionModel"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServicePermissionModel"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Resiliencehubv2ServicePermissionModel"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dbcdb644315995872e05827dd5fc2046ebfb30bf423f5cf63ea8a263ed744791)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "Resiliencehubv2Service",
    "Resiliencehubv2ServiceAssociatedSystem",
    "Resiliencehubv2ServiceAssociatedSystemList",
    "Resiliencehubv2ServiceAssociatedSystemOutputReference",
    "Resiliencehubv2ServiceConfig",
    "Resiliencehubv2ServicePermissionModel",
    "Resiliencehubv2ServicePermissionModelCrossAccountRole",
    "Resiliencehubv2ServicePermissionModelCrossAccountRoleList",
    "Resiliencehubv2ServicePermissionModelCrossAccountRoleOutputReference",
    "Resiliencehubv2ServicePermissionModelList",
    "Resiliencehubv2ServicePermissionModelOutputReference",
]

publication.publish()

def _typecheckingstub__037715915498ff909a20bb509b42d67e5f74a50b52a1151a9d4a803c55c11507(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    name: builtins.str,
    regions: typing.Sequence[builtins.str],
    associated_system: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServiceAssociatedSystem, typing.Dict[builtins.str, typing.Any]]]]] = None,
    dependency_discovery: typing.Optional[builtins.str] = None,
    description: typing.Optional[builtins.str] = None,
    kms_key_id: typing.Optional[builtins.str] = None,
    permission_model: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServicePermissionModel, typing.Dict[builtins.str, typing.Any]]]]] = None,
    policy_arn: typing.Optional[builtins.str] = None,
    region: typing.Optional[builtins.str] = None,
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

def _typecheckingstub__a0e59ff9d0439b54d9af33eb26ca777804908a675ff981a8c0c7d414cdf236eb(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__29c422d65bee56dfe2a2d3f294160dcabb867ba6b3ccd69a6b6d5e1fc8391233(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServiceAssociatedSystem, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a211b25eccff27a0ecc6cf6a36b2a85f41c2dc475500ac6487f8d3456bb26165(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServicePermissionModel, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a1de4dd063e7792cef62d9ae41d364ae06b67504d5cf2bf068f36b0ba00f5eb2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a832c2b4a4fb271daafa417e3d5c50dc8e4f57d51d7dd7851a3c2aafae148e3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d33167a6b6dd1eefc55040679557bd8e9dd4d7664604ed9edcb25c6f23b0509f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30bbbfba9f1d1673ae20f7f4f81af75563d885e7bc498f3bce635e2bf71125b0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fc7885b18ada9f96bc3164387c134d1d8465152bbd601d12f19bad9a4ba79d40(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__964f1658fee656a492a50feb2b2b644167524fbb1fa87cffb526f71ab1954130(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e575eb8f32096bb71b1513f9c491528dab4f3e3e8b018f71bc04bf9cd67ae959(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93ffdb42157c881d8f2ff8c962fb86e5b5fe76ffa835c6e73d070cb7a8630468(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__639adc12ee100c2f72af970f26ee689a4a0854262c73ee53e3da9603474e09ca(
    *,
    system_arn: builtins.str,
    user_journey_ids: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7640264a5414eaefada90fcbfdb69a8f158feff6bf0d0a9504428e4a33110990(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b2749b77b9f240fd9cc90742e99d41b553796445bf5e0163030e3026f2240d9b(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5e33008be9b5b0938ab5b3eb6f61d2b5746020dde7da643c7e1897d7bfcfd6ba(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Resiliencehubv2ServiceAssociatedSystem]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4b55e8553b83347cd4e5ca52acc8857f05338b97649f2a8245e06c7d739896f2(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__18cf7fb413b2345295bf4b94b1f908951a3b603e542566e0121bbe1af302c25b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__590a6c77a2275ff94eae57ac486b4b897df87a6edeee0f585d4c1dff4df61fa6(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d7716f3381b5c22f298fc5e3b9beba46e3ba1b660f54f353fe25c30322bfa797(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Resiliencehubv2ServiceAssociatedSystem]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7c3d7f94b6e2684b69bc8ca8c22e43497c53384b72717ec2af1658f0b2bd05a9(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: builtins.str,
    regions: typing.Sequence[builtins.str],
    associated_system: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServiceAssociatedSystem, typing.Dict[builtins.str, typing.Any]]]]] = None,
    dependency_discovery: typing.Optional[builtins.str] = None,
    description: typing.Optional[builtins.str] = None,
    kms_key_id: typing.Optional[builtins.str] = None,
    permission_model: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServicePermissionModel, typing.Dict[builtins.str, typing.Any]]]]] = None,
    policy_arn: typing.Optional[builtins.str] = None,
    region: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ed114b5e5547d9b27af511f44935c730d6474497a0024a8953b0da5a58e92a40(
    *,
    invoker_role_name: builtins.str,
    cross_account_role: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServicePermissionModelCrossAccountRole, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__37597eee9f3e483ffb537920c14b3c381164c647bde1fc749b296a05126067cb(
    *,
    cross_account_role_arn: builtins.str,
    external_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__34d37fc2bed7a8a0b4b0146288f5b9acfec5849def8b9427e163ad726dab73af(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c07b09a882ab21e05d112ba24bae3ba21737527ad636b12db27949bdf26f2f32(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5aaa9c0b107ca85a3a068d3200d730f9b192c28a483dd67d8bf4c0d81e6f5d77(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Resiliencehubv2ServicePermissionModelCrossAccountRole]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1babf5b105819c9e8b8dfabab2ee8ef48409f3bc5099f2b5fd2c3a7e945dc49c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f213049ef70df85a0545947509e622b9ca068a0163d047d3193dc1a2db78f34d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__425f55574f827b2e6d7776ed93b0fa1c181b80da04cab3f74d7bbbc2cc6095ee(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25fea9a165c9f869d5fcae29093cda614a14a41ae20da9917b0dbf86cfe2de79(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Resiliencehubv2ServicePermissionModelCrossAccountRole]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a541baa7f95ebe7adc1dc51ed9c656b22c641243b9cf660fe65197204f1e0fd3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ea9548668dd592d0e336e0dfe1efcb8573860047dc1c91b3add0a492937b043f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__74d89e898fb996ce5cbe48142a6ab3dde5bd3c2f568da1c5c91e04c77bc57976(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Resiliencehubv2ServicePermissionModel]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6433a3419ee4717d0d1e7acede993b9e891c8be81d542d2706e0c65a9430337e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1deec21a9d316f2f199594093e24dc678ed8688f915983e1c16a0efe734b1b03(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Resiliencehubv2ServicePermissionModelCrossAccountRole, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__69f91572928e1769191b4d6f57f8916bc5ce39fe60d7dca0ab58512ee3062628(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dbcdb644315995872e05827dd5fc2046ebfb30bf423f5cf63ea8a263ed744791(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Resiliencehubv2ServicePermissionModel]],
) -> None:
    """Type checking stubs"""
    pass
