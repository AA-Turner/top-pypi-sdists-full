r'''
# `aws_glue_connection`

Refer to the Terraform Registry for docs: [`aws_glue_connection`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection).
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


class GlueConnection(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnection",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection aws_glue_connection}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id_: builtins.str,
        *,
        name: builtins.str,
        athena_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        authentication_configuration: typing.Optional[typing.Union["GlueConnectionAuthenticationConfiguration", typing.Dict[builtins.str, typing.Any]]] = None,
        catalog_id: typing.Optional[builtins.str] = None,
        connection_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        connection_type: typing.Optional[builtins.str] = None,
        description: typing.Optional[builtins.str] = None,
        id: typing.Optional[builtins.str] = None,
        match_criteria: typing.Optional[typing.Sequence[builtins.str]] = None,
        physical_connection_requirements: typing.Optional[typing.Union["GlueConnectionPhysicalConnectionRequirements", typing.Dict[builtins.str, typing.Any]]] = None,
        region: typing.Optional[builtins.str] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        tags_all: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection aws_glue_connection} Resource.

        :param scope: The scope in which to define this construct.
        :param id_: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#name GlueConnection#name}.
        :param athena_properties: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#athena_properties GlueConnection#athena_properties}.
        :param authentication_configuration: authentication_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authentication_configuration GlueConnection#authentication_configuration}
        :param catalog_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#catalog_id GlueConnection#catalog_id}.
        :param connection_properties: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#connection_properties GlueConnection#connection_properties}.
        :param connection_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#connection_type GlueConnection#connection_type}.
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#description GlueConnection#description}.
        :param id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#id GlueConnection#id}. Please be aware that the id field is automatically added to all resources in Terraform providers using a Terraform provider SDK version below 2. If you experience problems setting this value it might not be settable. Please take a look at the provider documentation to ensure it should be settable.
        :param match_criteria: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#match_criteria GlueConnection#match_criteria}.
        :param physical_connection_requirements: physical_connection_requirements block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#physical_connection_requirements GlueConnection#physical_connection_requirements}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#region GlueConnection#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#tags GlueConnection#tags}.
        :param tags_all: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#tags_all GlueConnection#tags_all}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__adbd83f7bd4192601bd1dc36cfc3721e8c2cbb6c1791d6987601662fee037286)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id_", value=id_, expected_type=type_hints["id_"])
        config = GlueConnectionConfig(
            name=name,
            athena_properties=athena_properties,
            authentication_configuration=authentication_configuration,
            catalog_id=catalog_id,
            connection_properties=connection_properties,
            connection_type=connection_type,
            description=description,
            id=id,
            match_criteria=match_criteria,
            physical_connection_requirements=physical_connection_requirements,
            region=region,
            tags=tags,
            tags_all=tags_all,
            connection=connection,
            count=count,
            depends_on=depends_on,
            for_each=for_each,
            lifecycle=lifecycle,
            provider=provider,
            provisioners=provisioners,
        )

        jsii.create(self.__class__, self, [scope, id_, config])

    @jsii.member(jsii_name="generateConfigForImport")
    @builtins.classmethod
    def generate_config_for_import(
        cls,
        scope: "_constructs_77d1e7e8.Construct",
        import_to_id: builtins.str,
        import_from_id: builtins.str,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
    ) -> "_cdktn_78ede62e.ImportableResource":
        '''Generates CDKTN code for importing a GlueConnection resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the GlueConnection to import.
        :param import_from_id: The id of the existing GlueConnection that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the GlueConnection to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc67505f2f6af787e1d403edd58ac3b2fdefbccd719f8e62aa74e36c406d2342)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putAuthenticationConfiguration")
    def put_authentication_configuration(
        self,
        *,
        authentication_type: builtins.str,
        basic_authentication_credentials: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials", typing.Dict[builtins.str, typing.Any]]] = None,
        custom_authentication_credentials: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        kms_key_arn: typing.Optional[builtins.str] = None,
        oauth2_properties: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2Properties", typing.Dict[builtins.str, typing.Any]]] = None,
        secret_arn: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param authentication_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authentication_type GlueConnection#authentication_type}.
        :param basic_authentication_credentials: basic_authentication_credentials block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#basic_authentication_credentials GlueConnection#basic_authentication_credentials}
        :param custom_authentication_credentials: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#custom_authentication_credentials GlueConnection#custom_authentication_credentials}.
        :param kms_key_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#kms_key_arn GlueConnection#kms_key_arn}.
        :param oauth2_properties: oauth2_properties block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_properties GlueConnection#oauth2_properties}
        :param secret_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#secret_arn GlueConnection#secret_arn}.
        '''
        value = GlueConnectionAuthenticationConfiguration(
            authentication_type=authentication_type,
            basic_authentication_credentials=basic_authentication_credentials,
            custom_authentication_credentials=custom_authentication_credentials,
            kms_key_arn=kms_key_arn,
            oauth2_properties=oauth2_properties,
            secret_arn=secret_arn,
        )

        return typing.cast(None, jsii.invoke(self, "putAuthenticationConfiguration", [value]))

    @jsii.member(jsii_name="putPhysicalConnectionRequirements")
    def put_physical_connection_requirements(
        self,
        *,
        availability_zone: typing.Optional[builtins.str] = None,
        security_group_id_list: typing.Optional[typing.Sequence[builtins.str]] = None,
        subnet_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param availability_zone: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#availability_zone GlueConnection#availability_zone}.
        :param security_group_id_list: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#security_group_id_list GlueConnection#security_group_id_list}.
        :param subnet_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#subnet_id GlueConnection#subnet_id}.
        '''
        value = GlueConnectionPhysicalConnectionRequirements(
            availability_zone=availability_zone,
            security_group_id_list=security_group_id_list,
            subnet_id=subnet_id,
        )

        return typing.cast(None, jsii.invoke(self, "putPhysicalConnectionRequirements", [value]))

    @jsii.member(jsii_name="resetAthenaProperties")
    def reset_athena_properties(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAthenaProperties", []))

    @jsii.member(jsii_name="resetAuthenticationConfiguration")
    def reset_authentication_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAuthenticationConfiguration", []))

    @jsii.member(jsii_name="resetCatalogId")
    def reset_catalog_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCatalogId", []))

    @jsii.member(jsii_name="resetConnectionProperties")
    def reset_connection_properties(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetConnectionProperties", []))

    @jsii.member(jsii_name="resetConnectionType")
    def reset_connection_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetConnectionType", []))

    @jsii.member(jsii_name="resetDescription")
    def reset_description(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDescription", []))

    @jsii.member(jsii_name="resetId")
    def reset_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetId", []))

    @jsii.member(jsii_name="resetMatchCriteria")
    def reset_match_criteria(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMatchCriteria", []))

    @jsii.member(jsii_name="resetPhysicalConnectionRequirements")
    def reset_physical_connection_requirements(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPhysicalConnectionRequirements", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

    @jsii.member(jsii_name="resetTagsAll")
    def reset_tags_all(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTagsAll", []))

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
    @jsii.member(jsii_name="authenticationConfiguration")
    def authentication_configuration(
        self,
    ) -> "GlueConnectionAuthenticationConfigurationOutputReference":
        return typing.cast("GlueConnectionAuthenticationConfigurationOutputReference", jsii.get(self, "authenticationConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="physicalConnectionRequirements")
    def physical_connection_requirements(
        self,
    ) -> "GlueConnectionPhysicalConnectionRequirementsOutputReference":
        return typing.cast("GlueConnectionPhysicalConnectionRequirementsOutputReference", jsii.get(self, "physicalConnectionRequirements"))

    @builtins.property
    @jsii.member(jsii_name="athenaPropertiesInput")
    def athena_properties_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "athenaPropertiesInput"))

    @builtins.property
    @jsii.member(jsii_name="authenticationConfigurationInput")
    def authentication_configuration_input(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfiguration"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfiguration"], jsii.get(self, "authenticationConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="catalogIdInput")
    def catalog_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "catalogIdInput"))

    @builtins.property
    @jsii.member(jsii_name="connectionPropertiesInput")
    def connection_properties_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "connectionPropertiesInput"))

    @builtins.property
    @jsii.member(jsii_name="connectionTypeInput")
    def connection_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "connectionTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="descriptionInput")
    def description_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "descriptionInput"))

    @builtins.property
    @jsii.member(jsii_name="idInput")
    def id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "idInput"))

    @builtins.property
    @jsii.member(jsii_name="matchCriteriaInput")
    def match_criteria_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "matchCriteriaInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="physicalConnectionRequirementsInput")
    def physical_connection_requirements_input(
        self,
    ) -> typing.Optional["GlueConnectionPhysicalConnectionRequirements"]:
        return typing.cast(typing.Optional["GlueConnectionPhysicalConnectionRequirements"], jsii.get(self, "physicalConnectionRequirementsInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsAllInput")
    def tags_all_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsAllInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="athenaProperties")
    def athena_properties(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "athenaProperties"))

    @athena_properties.setter
    def athena_properties(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b899f5914cf6bf90bc3a88a6adb223bb4cb8eb6c00a27edfc05fb0d02d513c20)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "athenaProperties", value)

    @builtins.property
    @jsii.member(jsii_name="catalogId")
    def catalog_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "catalogId"))

    @catalog_id.setter
    def catalog_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2bc2e4af587b2ee3e322766a21a7a5011bec910d6922259a8bb3d0597fcbcd46)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "catalogId", value)

    @builtins.property
    @jsii.member(jsii_name="connectionProperties")
    def connection_properties(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "connectionProperties"))

    @connection_properties.setter
    def connection_properties(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ae2706965473eec60072074bf7b6ff8b76f1fdb9aaa469a518c49af6a947bad8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "connectionProperties", value)

    @builtins.property
    @jsii.member(jsii_name="connectionType")
    def connection_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "connectionType"))

    @connection_type.setter
    def connection_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c170626540fb004af81846f5253ea0611aa4655496c42db0e11e468ea991e36)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "connectionType", value)

    @builtins.property
    @jsii.member(jsii_name="description")
    def description(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "description"))

    @description.setter
    def description(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9b8064825f8a262f232420bcd49e2ec632426147024098bedcf2f0278ceb5fab)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "description", value)

    @builtins.property
    @jsii.member(jsii_name="id")
    def id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "id"))

    @id.setter
    def id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1ace4b2fcd0c5ad623760ff95e62d21022562f8185917b28e10abb02a478c20e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "id", value)

    @builtins.property
    @jsii.member(jsii_name="matchCriteria")
    def match_criteria(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "matchCriteria"))

    @match_criteria.setter
    def match_criteria(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__12a73e2166fbaf3a7cfb118f2db90aa0b2e5d7b880f6e363220cf9d10ed76e59)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "matchCriteria", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9c9d395f299e7cf0b3138636de3d0f41c14544466f56583f1043d4e308e5b87e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3da7455be0078f30a0ce0b5cef57425a36c168453b2e7b018fb709cfbd83b30)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bdd14bda58686f221cd5f3bf74e160660d54adf76441ff06a7f2abae2203d162)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tagsAll"))

    @tags_all.setter
    def tags_all(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__10edcf62afc51b4a56595976d0b97597b098b62210119c1b5a1d2b1dd354a3ad)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tagsAll", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "authentication_type": "authenticationType",
        "basic_authentication_credentials": "basicAuthenticationCredentials",
        "custom_authentication_credentials": "customAuthenticationCredentials",
        "kms_key_arn": "kmsKeyArn",
        "oauth2_properties": "oauth2Properties",
        "secret_arn": "secretArn",
    },
)
class GlueConnectionAuthenticationConfiguration:
    def __init__(
        self,
        *,
        authentication_type: builtins.str,
        basic_authentication_credentials: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials", typing.Dict[builtins.str, typing.Any]]] = None,
        custom_authentication_credentials: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        kms_key_arn: typing.Optional[builtins.str] = None,
        oauth2_properties: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2Properties", typing.Dict[builtins.str, typing.Any]]] = None,
        secret_arn: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param authentication_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authentication_type GlueConnection#authentication_type}.
        :param basic_authentication_credentials: basic_authentication_credentials block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#basic_authentication_credentials GlueConnection#basic_authentication_credentials}
        :param custom_authentication_credentials: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#custom_authentication_credentials GlueConnection#custom_authentication_credentials}.
        :param kms_key_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#kms_key_arn GlueConnection#kms_key_arn}.
        :param oauth2_properties: oauth2_properties block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_properties GlueConnection#oauth2_properties}
        :param secret_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#secret_arn GlueConnection#secret_arn}.
        '''
        if isinstance(basic_authentication_credentials, dict):
            basic_authentication_credentials = GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials(**basic_authentication_credentials)
        if isinstance(oauth2_properties, dict):
            oauth2_properties = GlueConnectionAuthenticationConfigurationOauth2Properties(**oauth2_properties)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6b057a845a01fc83034cbd6398402ffa5938aaad6e576d64e8052db95c9df793)
            check_type(argname="argument authentication_type", value=authentication_type, expected_type=type_hints["authentication_type"])
            check_type(argname="argument basic_authentication_credentials", value=basic_authentication_credentials, expected_type=type_hints["basic_authentication_credentials"])
            check_type(argname="argument custom_authentication_credentials", value=custom_authentication_credentials, expected_type=type_hints["custom_authentication_credentials"])
            check_type(argname="argument kms_key_arn", value=kms_key_arn, expected_type=type_hints["kms_key_arn"])
            check_type(argname="argument oauth2_properties", value=oauth2_properties, expected_type=type_hints["oauth2_properties"])
            check_type(argname="argument secret_arn", value=secret_arn, expected_type=type_hints["secret_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "authentication_type": authentication_type,
        }
        if basic_authentication_credentials is not None:
            self._values["basic_authentication_credentials"] = basic_authentication_credentials
        if custom_authentication_credentials is not None:
            self._values["custom_authentication_credentials"] = custom_authentication_credentials
        if kms_key_arn is not None:
            self._values["kms_key_arn"] = kms_key_arn
        if oauth2_properties is not None:
            self._values["oauth2_properties"] = oauth2_properties
        if secret_arn is not None:
            self._values["secret_arn"] = secret_arn

    @builtins.property
    def authentication_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authentication_type GlueConnection#authentication_type}.'''
        result = self._values.get("authentication_type")
        assert result is not None, "Required property 'authentication_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def basic_authentication_credentials(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials"]:
        '''basic_authentication_credentials block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#basic_authentication_credentials GlueConnection#basic_authentication_credentials}
        '''
        result = self._values.get("basic_authentication_credentials")
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials"], result)

    @builtins.property
    def custom_authentication_credentials(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#custom_authentication_credentials GlueConnection#custom_authentication_credentials}.'''
        result = self._values.get("custom_authentication_credentials")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def kms_key_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#kms_key_arn GlueConnection#kms_key_arn}.'''
        result = self._values.get("kms_key_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def oauth2_properties(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2Properties"]:
        '''oauth2_properties block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_properties GlueConnection#oauth2_properties}
        '''
        result = self._values.get("oauth2_properties")
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2Properties"], result)

    @builtins.property
    def secret_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#secret_arn GlueConnection#secret_arn}.'''
        result = self._values.get("secret_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionAuthenticationConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials",
    jsii_struct_bases=[],
    name_mapping={"password": "password", "username": "username"},
)
class GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials:
    def __init__(self, *, password: builtins.str, username: builtins.str) -> None:
        '''
        :param password: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#password GlueConnection#password}.
        :param username: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#username GlueConnection#username}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1cf47cac53d4c7b29924092aec7f57e2bed031b407abb183555a8be18862464a)
            check_type(argname="argument password", value=password, expected_type=type_hints["password"])
            check_type(argname="argument username", value=username, expected_type=type_hints["username"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "password": password,
            "username": username,
        }

    @builtins.property
    def password(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#password GlueConnection#password}.'''
        result = self._values.get("password")
        assert result is not None, "Required property 'password' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def username(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#username GlueConnection#username}.'''
        result = self._values.get("username")
        assert result is not None, "Required property 'username' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentialsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentialsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f4e7553aa55303781057d27bd2eae78df3918582d04604fdf9292a1aba544d2f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @builtins.property
    @jsii.member(jsii_name="passwordInput")
    def password_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "passwordInput"))

    @builtins.property
    @jsii.member(jsii_name="usernameInput")
    def username_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "usernameInput"))

    @builtins.property
    @jsii.member(jsii_name="password")
    def password(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "password"))

    @password.setter
    def password(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__400141b2d4796da4760a64018e9f1b7bb2e24b8946c57b66b7eaab9ccdd6ad3a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "password", value)

    @builtins.property
    @jsii.member(jsii_name="username")
    def username(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "username"))

    @username.setter
    def username(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b17a932c651d1a3ccb8c0a89b45a277ac849fe2b88b5dacc8156f792c070c7fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "username", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bb6c8a016507f84e637759813cc1f810f1c23eec10b63e8fcf94f6cefbb4587e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2Properties",
    jsii_struct_bases=[],
    name_mapping={
        "authorization_code_properties": "authorizationCodeProperties",
        "oauth2_client_application": "oauth2ClientApplication",
        "oauth2_credentials": "oauth2Credentials",
        "oauth2_grant_type": "oauth2GrantType",
        "token_url": "tokenUrl",
        "token_url_parameters_map": "tokenUrlParametersMap",
    },
)
class GlueConnectionAuthenticationConfigurationOauth2Properties:
    def __init__(
        self,
        *,
        authorization_code_properties: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties", typing.Dict[builtins.str, typing.Any]]] = None,
        oauth2_client_application: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication", typing.Dict[builtins.str, typing.Any]]] = None,
        oauth2_credentials: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials", typing.Dict[builtins.str, typing.Any]]] = None,
        oauth2_grant_type: typing.Optional[builtins.str] = None,
        token_url: typing.Optional[builtins.str] = None,
        token_url_parameters_map: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    ) -> None:
        '''
        :param authorization_code_properties: authorization_code_properties block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authorization_code_properties GlueConnection#authorization_code_properties}
        :param oauth2_client_application: oauth2_client_application block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_client_application GlueConnection#oauth2_client_application}
        :param oauth2_credentials: oauth2_credentials block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_credentials GlueConnection#oauth2_credentials}
        :param oauth2_grant_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_grant_type GlueConnection#oauth2_grant_type}.
        :param token_url: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#token_url GlueConnection#token_url}.
        :param token_url_parameters_map: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#token_url_parameters_map GlueConnection#token_url_parameters_map}.
        '''
        if isinstance(authorization_code_properties, dict):
            authorization_code_properties = GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties(**authorization_code_properties)
        if isinstance(oauth2_client_application, dict):
            oauth2_client_application = GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication(**oauth2_client_application)
        if isinstance(oauth2_credentials, dict):
            oauth2_credentials = GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials(**oauth2_credentials)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4352f8df1dedce1103d8aceb2182a93e1606acedf00848783e073c28a05325e7)
            check_type(argname="argument authorization_code_properties", value=authorization_code_properties, expected_type=type_hints["authorization_code_properties"])
            check_type(argname="argument oauth2_client_application", value=oauth2_client_application, expected_type=type_hints["oauth2_client_application"])
            check_type(argname="argument oauth2_credentials", value=oauth2_credentials, expected_type=type_hints["oauth2_credentials"])
            check_type(argname="argument oauth2_grant_type", value=oauth2_grant_type, expected_type=type_hints["oauth2_grant_type"])
            check_type(argname="argument token_url", value=token_url, expected_type=type_hints["token_url"])
            check_type(argname="argument token_url_parameters_map", value=token_url_parameters_map, expected_type=type_hints["token_url_parameters_map"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if authorization_code_properties is not None:
            self._values["authorization_code_properties"] = authorization_code_properties
        if oauth2_client_application is not None:
            self._values["oauth2_client_application"] = oauth2_client_application
        if oauth2_credentials is not None:
            self._values["oauth2_credentials"] = oauth2_credentials
        if oauth2_grant_type is not None:
            self._values["oauth2_grant_type"] = oauth2_grant_type
        if token_url is not None:
            self._values["token_url"] = token_url
        if token_url_parameters_map is not None:
            self._values["token_url_parameters_map"] = token_url_parameters_map

    @builtins.property
    def authorization_code_properties(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties"]:
        '''authorization_code_properties block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authorization_code_properties GlueConnection#authorization_code_properties}
        '''
        result = self._values.get("authorization_code_properties")
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties"], result)

    @builtins.property
    def oauth2_client_application(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication"]:
        '''oauth2_client_application block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_client_application GlueConnection#oauth2_client_application}
        '''
        result = self._values.get("oauth2_client_application")
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication"], result)

    @builtins.property
    def oauth2_credentials(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials"]:
        '''oauth2_credentials block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_credentials GlueConnection#oauth2_credentials}
        '''
        result = self._values.get("oauth2_credentials")
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials"], result)

    @builtins.property
    def oauth2_grant_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_grant_type GlueConnection#oauth2_grant_type}.'''
        result = self._values.get("oauth2_grant_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def token_url(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#token_url GlueConnection#token_url}.'''
        result = self._values.get("token_url")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def token_url_parameters_map(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#token_url_parameters_map GlueConnection#token_url_parameters_map}.'''
        result = self._values.get("token_url_parameters_map")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionAuthenticationConfigurationOauth2Properties(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties",
    jsii_struct_bases=[],
    name_mapping={
        "authorization_code": "authorizationCode",
        "redirect_uri": "redirectUri",
    },
)
class GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties:
    def __init__(
        self,
        *,
        authorization_code: builtins.str,
        redirect_uri: builtins.str,
    ) -> None:
        '''
        :param authorization_code: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authorization_code GlueConnection#authorization_code}.
        :param redirect_uri: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#redirect_uri GlueConnection#redirect_uri}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9d63d7b3403c43fd2cb53fc9a624810de329a2e01dc1a14255865ed0e0f592a7)
            check_type(argname="argument authorization_code", value=authorization_code, expected_type=type_hints["authorization_code"])
            check_type(argname="argument redirect_uri", value=redirect_uri, expected_type=type_hints["redirect_uri"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "authorization_code": authorization_code,
            "redirect_uri": redirect_uri,
        }

    @builtins.property
    def authorization_code(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authorization_code GlueConnection#authorization_code}.'''
        result = self._values.get("authorization_code")
        assert result is not None, "Required property 'authorization_code' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def redirect_uri(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#redirect_uri GlueConnection#redirect_uri}.'''
        result = self._values.get("redirect_uri")
        assert result is not None, "Required property 'redirect_uri' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodePropertiesOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodePropertiesOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d741075e3d150579860f53f2a3c9818a599bc6c72a804726de8453d770f97d23)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @builtins.property
    @jsii.member(jsii_name="authorizationCodeInput")
    def authorization_code_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "authorizationCodeInput"))

    @builtins.property
    @jsii.member(jsii_name="redirectUriInput")
    def redirect_uri_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "redirectUriInput"))

    @builtins.property
    @jsii.member(jsii_name="authorizationCode")
    def authorization_code(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "authorizationCode"))

    @authorization_code.setter
    def authorization_code(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8fe9c9dbce3e6f36858fa3c338f6100f9bdef2309832132e29ddf5ba5d62a662)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "authorizationCode", value)

    @builtins.property
    @jsii.member(jsii_name="redirectUri")
    def redirect_uri(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "redirectUri"))

    @redirect_uri.setter
    def redirect_uri(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1601e8109fda390147d32654ee6d87cb98217d05cec6cf4705ab0aef1b88b0fb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "redirectUri", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f99303228d43961a3915aa1bc2bcd3d8252923c2e20b00aad61831516620baf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication",
    jsii_struct_bases=[],
    name_mapping={
        "aws_managed_client_application_reference": "awsManagedClientApplicationReference",
        "user_managed_client_application_client_id": "userManagedClientApplicationClientId",
    },
)
class GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication:
    def __init__(
        self,
        *,
        aws_managed_client_application_reference: typing.Optional[builtins.str] = None,
        user_managed_client_application_client_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param aws_managed_client_application_reference: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#aws_managed_client_application_reference GlueConnection#aws_managed_client_application_reference}.
        :param user_managed_client_application_client_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#user_managed_client_application_client_id GlueConnection#user_managed_client_application_client_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e52884f47f30d75d0cbb57534f39a89eb14cfaa9c45357c1d638c755decc9a47)
            check_type(argname="argument aws_managed_client_application_reference", value=aws_managed_client_application_reference, expected_type=type_hints["aws_managed_client_application_reference"])
            check_type(argname="argument user_managed_client_application_client_id", value=user_managed_client_application_client_id, expected_type=type_hints["user_managed_client_application_client_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if aws_managed_client_application_reference is not None:
            self._values["aws_managed_client_application_reference"] = aws_managed_client_application_reference
        if user_managed_client_application_client_id is not None:
            self._values["user_managed_client_application_client_id"] = user_managed_client_application_client_id

    @builtins.property
    def aws_managed_client_application_reference(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#aws_managed_client_application_reference GlueConnection#aws_managed_client_application_reference}.'''
        result = self._values.get("aws_managed_client_application_reference")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def user_managed_client_application_client_id(
        self,
    ) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#user_managed_client_application_client_id GlueConnection#user_managed_client_application_client_id}.'''
        result = self._values.get("user_managed_client_application_client_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplicationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplicationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d015d3cde19e411c3d67fb346514184f76fb33b0433c0d9b6476e2b864330a5b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @jsii.member(jsii_name="resetAwsManagedClientApplicationReference")
    def reset_aws_managed_client_application_reference(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAwsManagedClientApplicationReference", []))

    @jsii.member(jsii_name="resetUserManagedClientApplicationClientId")
    def reset_user_managed_client_application_client_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUserManagedClientApplicationClientId", []))

    @builtins.property
    @jsii.member(jsii_name="awsManagedClientApplicationReferenceInput")
    def aws_managed_client_application_reference_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "awsManagedClientApplicationReferenceInput"))

    @builtins.property
    @jsii.member(jsii_name="userManagedClientApplicationClientIdInput")
    def user_managed_client_application_client_id_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "userManagedClientApplicationClientIdInput"))

    @builtins.property
    @jsii.member(jsii_name="awsManagedClientApplicationReference")
    def aws_managed_client_application_reference(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "awsManagedClientApplicationReference"))

    @aws_managed_client_application_reference.setter
    def aws_managed_client_application_reference(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26e059a397ff586abb295f5ff47c4cdf1cbdb400a08a8ed6d2e5e5279122480e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "awsManagedClientApplicationReference", value)

    @builtins.property
    @jsii.member(jsii_name="userManagedClientApplicationClientId")
    def user_managed_client_application_client_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "userManagedClientApplicationClientId"))

    @user_managed_client_application_client_id.setter
    def user_managed_client_application_client_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cbb5effc8f17f3461b116184a45e6d1c11206e5958aa876182cbe34258d70ffe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "userManagedClientApplicationClientId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__debcdda3f98be01ccaec42067b8b4b2579522b8b6347e3e12f6494b3271ce98c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials",
    jsii_struct_bases=[],
    name_mapping={
        "access_token": "accessToken",
        "jwt_token": "jwtToken",
        "refresh_token": "refreshToken",
        "user_managed_client_application_client_secret": "userManagedClientApplicationClientSecret",
    },
)
class GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials:
    def __init__(
        self,
        *,
        access_token: typing.Optional[builtins.str] = None,
        jwt_token: typing.Optional[builtins.str] = None,
        refresh_token: typing.Optional[builtins.str] = None,
        user_managed_client_application_client_secret: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param access_token: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#access_token GlueConnection#access_token}.
        :param jwt_token: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#jwt_token GlueConnection#jwt_token}.
        :param refresh_token: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#refresh_token GlueConnection#refresh_token}.
        :param user_managed_client_application_client_secret: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#user_managed_client_application_client_secret GlueConnection#user_managed_client_application_client_secret}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__63f0a072fe0ec16ecd89d38f9634017bf719bb552efa588df50a549d6243c645)
            check_type(argname="argument access_token", value=access_token, expected_type=type_hints["access_token"])
            check_type(argname="argument jwt_token", value=jwt_token, expected_type=type_hints["jwt_token"])
            check_type(argname="argument refresh_token", value=refresh_token, expected_type=type_hints["refresh_token"])
            check_type(argname="argument user_managed_client_application_client_secret", value=user_managed_client_application_client_secret, expected_type=type_hints["user_managed_client_application_client_secret"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if access_token is not None:
            self._values["access_token"] = access_token
        if jwt_token is not None:
            self._values["jwt_token"] = jwt_token
        if refresh_token is not None:
            self._values["refresh_token"] = refresh_token
        if user_managed_client_application_client_secret is not None:
            self._values["user_managed_client_application_client_secret"] = user_managed_client_application_client_secret

    @builtins.property
    def access_token(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#access_token GlueConnection#access_token}.'''
        result = self._values.get("access_token")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def jwt_token(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#jwt_token GlueConnection#jwt_token}.'''
        result = self._values.get("jwt_token")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def refresh_token(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#refresh_token GlueConnection#refresh_token}.'''
        result = self._values.get("refresh_token")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def user_managed_client_application_client_secret(
        self,
    ) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#user_managed_client_application_client_secret GlueConnection#user_managed_client_application_client_secret}.'''
        result = self._values.get("user_managed_client_application_client_secret")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2CredentialsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2CredentialsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f25521f14398983b4ee9659eb3977801a30e749042c4e9bfc2755e6718b1ff10)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @jsii.member(jsii_name="resetAccessToken")
    def reset_access_token(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAccessToken", []))

    @jsii.member(jsii_name="resetJwtToken")
    def reset_jwt_token(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetJwtToken", []))

    @jsii.member(jsii_name="resetRefreshToken")
    def reset_refresh_token(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRefreshToken", []))

    @jsii.member(jsii_name="resetUserManagedClientApplicationClientSecret")
    def reset_user_managed_client_application_client_secret(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUserManagedClientApplicationClientSecret", []))

    @builtins.property
    @jsii.member(jsii_name="accessTokenInput")
    def access_token_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "accessTokenInput"))

    @builtins.property
    @jsii.member(jsii_name="jwtTokenInput")
    def jwt_token_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "jwtTokenInput"))

    @builtins.property
    @jsii.member(jsii_name="refreshTokenInput")
    def refresh_token_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "refreshTokenInput"))

    @builtins.property
    @jsii.member(jsii_name="userManagedClientApplicationClientSecretInput")
    def user_managed_client_application_client_secret_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "userManagedClientApplicationClientSecretInput"))

    @builtins.property
    @jsii.member(jsii_name="accessToken")
    def access_token(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "accessToken"))

    @access_token.setter
    def access_token(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e98cab6d5be56424cb2de99702314c58b1b9279bb9b2477bd3b20da1be58fff0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "accessToken", value)

    @builtins.property
    @jsii.member(jsii_name="jwtToken")
    def jwt_token(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "jwtToken"))

    @jwt_token.setter
    def jwt_token(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__057eaf7a4ee58fccbf288aef8808b0e3a08fd86d3cbcd7f868e911cfe9f87898)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "jwtToken", value)

    @builtins.property
    @jsii.member(jsii_name="refreshToken")
    def refresh_token(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "refreshToken"))

    @refresh_token.setter
    def refresh_token(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9d89320735c2fb68921a11db1d52c7e2a5c2bc78c7931d93380dd0398446c747)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "refreshToken", value)

    @builtins.property
    @jsii.member(jsii_name="userManagedClientApplicationClientSecret")
    def user_managed_client_application_client_secret(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "userManagedClientApplicationClientSecret"))

    @user_managed_client_application_client_secret.setter
    def user_managed_client_application_client_secret(
        self,
        value: builtins.str,
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__05f096dc6dba8158b71d750e5315c1a7451caa8650b67f3a6bb65c8e1f0d7255)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "userManagedClientApplicationClientSecret", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__47c3cad3ee65e719b309f8d67adff11f868908e482219cfc57d6ef9533528783)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class GlueConnectionAuthenticationConfigurationOauth2PropertiesOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOauth2PropertiesOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__97b2e79ed87d83b74177d12edeb3660d1b8725c9322f377c273d571b90d129f7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @jsii.member(jsii_name="putAuthorizationCodeProperties")
    def put_authorization_code_properties(
        self,
        *,
        authorization_code: builtins.str,
        redirect_uri: builtins.str,
    ) -> None:
        '''
        :param authorization_code: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authorization_code GlueConnection#authorization_code}.
        :param redirect_uri: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#redirect_uri GlueConnection#redirect_uri}.
        '''
        value = GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties(
            authorization_code=authorization_code, redirect_uri=redirect_uri
        )

        return typing.cast(None, jsii.invoke(self, "putAuthorizationCodeProperties", [value]))

    @jsii.member(jsii_name="putOauth2ClientApplication")
    def put_oauth2_client_application(
        self,
        *,
        aws_managed_client_application_reference: typing.Optional[builtins.str] = None,
        user_managed_client_application_client_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param aws_managed_client_application_reference: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#aws_managed_client_application_reference GlueConnection#aws_managed_client_application_reference}.
        :param user_managed_client_application_client_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#user_managed_client_application_client_id GlueConnection#user_managed_client_application_client_id}.
        '''
        value = GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication(
            aws_managed_client_application_reference=aws_managed_client_application_reference,
            user_managed_client_application_client_id=user_managed_client_application_client_id,
        )

        return typing.cast(None, jsii.invoke(self, "putOauth2ClientApplication", [value]))

    @jsii.member(jsii_name="putOauth2Credentials")
    def put_oauth2_credentials(
        self,
        *,
        access_token: typing.Optional[builtins.str] = None,
        jwt_token: typing.Optional[builtins.str] = None,
        refresh_token: typing.Optional[builtins.str] = None,
        user_managed_client_application_client_secret: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param access_token: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#access_token GlueConnection#access_token}.
        :param jwt_token: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#jwt_token GlueConnection#jwt_token}.
        :param refresh_token: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#refresh_token GlueConnection#refresh_token}.
        :param user_managed_client_application_client_secret: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#user_managed_client_application_client_secret GlueConnection#user_managed_client_application_client_secret}.
        '''
        value = GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials(
            access_token=access_token,
            jwt_token=jwt_token,
            refresh_token=refresh_token,
            user_managed_client_application_client_secret=user_managed_client_application_client_secret,
        )

        return typing.cast(None, jsii.invoke(self, "putOauth2Credentials", [value]))

    @jsii.member(jsii_name="resetAuthorizationCodeProperties")
    def reset_authorization_code_properties(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAuthorizationCodeProperties", []))

    @jsii.member(jsii_name="resetOauth2ClientApplication")
    def reset_oauth2_client_application(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOauth2ClientApplication", []))

    @jsii.member(jsii_name="resetOauth2Credentials")
    def reset_oauth2_credentials(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOauth2Credentials", []))

    @jsii.member(jsii_name="resetOauth2GrantType")
    def reset_oauth2_grant_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOauth2GrantType", []))

    @jsii.member(jsii_name="resetTokenUrl")
    def reset_token_url(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTokenUrl", []))

    @jsii.member(jsii_name="resetTokenUrlParametersMap")
    def reset_token_url_parameters_map(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTokenUrlParametersMap", []))

    @builtins.property
    @jsii.member(jsii_name="authorizationCodeProperties")
    def authorization_code_properties(
        self,
    ) -> "GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodePropertiesOutputReference":
        return typing.cast("GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodePropertiesOutputReference", jsii.get(self, "authorizationCodeProperties"))

    @builtins.property
    @jsii.member(jsii_name="oauth2ClientApplication")
    def oauth2_client_application(
        self,
    ) -> "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplicationOutputReference":
        return typing.cast("GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplicationOutputReference", jsii.get(self, "oauth2ClientApplication"))

    @builtins.property
    @jsii.member(jsii_name="oauth2Credentials")
    def oauth2_credentials(
        self,
    ) -> "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2CredentialsOutputReference":
        return typing.cast("GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2CredentialsOutputReference", jsii.get(self, "oauth2Credentials"))

    @builtins.property
    @jsii.member(jsii_name="authorizationCodePropertiesInput")
    def authorization_code_properties_input(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties"], jsii.get(self, "authorizationCodePropertiesInput"))

    @builtins.property
    @jsii.member(jsii_name="oauth2ClientApplicationInput")
    def oauth2_client_application_input(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication"], jsii.get(self, "oauth2ClientApplicationInput"))

    @builtins.property
    @jsii.member(jsii_name="oauth2CredentialsInput")
    def oauth2_credentials_input(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials"], jsii.get(self, "oauth2CredentialsInput"))

    @builtins.property
    @jsii.member(jsii_name="oauth2GrantTypeInput")
    def oauth2_grant_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "oauth2GrantTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="tokenUrlInput")
    def token_url_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "tokenUrlInput"))

    @builtins.property
    @jsii.member(jsii_name="tokenUrlParametersMapInput")
    def token_url_parameters_map_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tokenUrlParametersMapInput"))

    @builtins.property
    @jsii.member(jsii_name="oauth2GrantType")
    def oauth2_grant_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "oauth2GrantType"))

    @oauth2_grant_type.setter
    def oauth2_grant_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__33ec20adc8dff76ee1fa361072320f5579ecd7681a184583a890ca26bc9a4745)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "oauth2GrantType", value)

    @builtins.property
    @jsii.member(jsii_name="tokenUrl")
    def token_url(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "tokenUrl"))

    @token_url.setter
    def token_url(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__27fdbfa3248b711a7e010e671e7d8a4d376f8c4dcd066fa3877cf3cf53a95fea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tokenUrl", value)

    @builtins.property
    @jsii.member(jsii_name="tokenUrlParametersMap")
    def token_url_parameters_map(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tokenUrlParametersMap"))

    @token_url_parameters_map.setter
    def token_url_parameters_map(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2bab11b66e2b1acd7b01ffba3038dc140b2e59363f2db1610bc8643d8fb7004d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tokenUrlParametersMap", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2Properties"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2Properties"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["GlueConnectionAuthenticationConfigurationOauth2Properties"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0135dd0d8f97a70f2b3147b049710e6e2242c3a1a7ef64387591d59333692969)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class GlueConnectionAuthenticationConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionAuthenticationConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d9c9761387f066c8e57ce518970d094b8ca11b40cd027a4eb5673880f66c17e9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @jsii.member(jsii_name="putBasicAuthenticationCredentials")
    def put_basic_authentication_credentials(
        self,
        *,
        password: builtins.str,
        username: builtins.str,
    ) -> None:
        '''
        :param password: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#password GlueConnection#password}.
        :param username: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#username GlueConnection#username}.
        '''
        value = GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials(
            password=password, username=username
        )

        return typing.cast(None, jsii.invoke(self, "putBasicAuthenticationCredentials", [value]))

    @jsii.member(jsii_name="putOauth2Properties")
    def put_oauth2_properties(
        self,
        *,
        authorization_code_properties: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties", typing.Dict[builtins.str, typing.Any]]] = None,
        oauth2_client_application: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication", typing.Dict[builtins.str, typing.Any]]] = None,
        oauth2_credentials: typing.Optional[typing.Union["GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials", typing.Dict[builtins.str, typing.Any]]] = None,
        oauth2_grant_type: typing.Optional[builtins.str] = None,
        token_url: typing.Optional[builtins.str] = None,
        token_url_parameters_map: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    ) -> None:
        '''
        :param authorization_code_properties: authorization_code_properties block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authorization_code_properties GlueConnection#authorization_code_properties}
        :param oauth2_client_application: oauth2_client_application block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_client_application GlueConnection#oauth2_client_application}
        :param oauth2_credentials: oauth2_credentials block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_credentials GlueConnection#oauth2_credentials}
        :param oauth2_grant_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#oauth2_grant_type GlueConnection#oauth2_grant_type}.
        :param token_url: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#token_url GlueConnection#token_url}.
        :param token_url_parameters_map: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#token_url_parameters_map GlueConnection#token_url_parameters_map}.
        '''
        value = GlueConnectionAuthenticationConfigurationOauth2Properties(
            authorization_code_properties=authorization_code_properties,
            oauth2_client_application=oauth2_client_application,
            oauth2_credentials=oauth2_credentials,
            oauth2_grant_type=oauth2_grant_type,
            token_url=token_url,
            token_url_parameters_map=token_url_parameters_map,
        )

        return typing.cast(None, jsii.invoke(self, "putOauth2Properties", [value]))

    @jsii.member(jsii_name="resetBasicAuthenticationCredentials")
    def reset_basic_authentication_credentials(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBasicAuthenticationCredentials", []))

    @jsii.member(jsii_name="resetCustomAuthenticationCredentials")
    def reset_custom_authentication_credentials(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCustomAuthenticationCredentials", []))

    @jsii.member(jsii_name="resetKmsKeyArn")
    def reset_kms_key_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKmsKeyArn", []))

    @jsii.member(jsii_name="resetOauth2Properties")
    def reset_oauth2_properties(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOauth2Properties", []))

    @jsii.member(jsii_name="resetSecretArn")
    def reset_secret_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSecretArn", []))

    @builtins.property
    @jsii.member(jsii_name="basicAuthenticationCredentials")
    def basic_authentication_credentials(
        self,
    ) -> "GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentialsOutputReference":
        return typing.cast("GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentialsOutputReference", jsii.get(self, "basicAuthenticationCredentials"))

    @builtins.property
    @jsii.member(jsii_name="oauth2Properties")
    def oauth2_properties(
        self,
    ) -> "GlueConnectionAuthenticationConfigurationOauth2PropertiesOutputReference":
        return typing.cast("GlueConnectionAuthenticationConfigurationOauth2PropertiesOutputReference", jsii.get(self, "oauth2Properties"))

    @builtins.property
    @jsii.member(jsii_name="authenticationTypeInput")
    def authentication_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "authenticationTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="basicAuthenticationCredentialsInput")
    def basic_authentication_credentials_input(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials"], jsii.get(self, "basicAuthenticationCredentialsInput"))

    @builtins.property
    @jsii.member(jsii_name="customAuthenticationCredentialsInput")
    def custom_authentication_credentials_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "customAuthenticationCredentialsInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyArnInput")
    def kms_key_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyArnInput"))

    @builtins.property
    @jsii.member(jsii_name="oauth2PropertiesInput")
    def oauth2_properties_input(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfigurationOauth2Properties"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfigurationOauth2Properties"], jsii.get(self, "oauth2PropertiesInput"))

    @builtins.property
    @jsii.member(jsii_name="secretArnInput")
    def secret_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "secretArnInput"))

    @builtins.property
    @jsii.member(jsii_name="authenticationType")
    def authentication_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "authenticationType"))

    @authentication_type.setter
    def authentication_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ca60aaef5c837ef536e03b79e87a7dfd9b902f2a9a4474174643ec6666d24986)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "authenticationType", value)

    @builtins.property
    @jsii.member(jsii_name="customAuthenticationCredentials")
    def custom_authentication_credentials(
        self,
    ) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "customAuthenticationCredentials"))

    @custom_authentication_credentials.setter
    def custom_authentication_credentials(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e5d745f70293acefd597aa4271fe598399098a5c2eb13082c34be18501b30a15)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "customAuthenticationCredentials", value)

    @builtins.property
    @jsii.member(jsii_name="kmsKeyArn")
    def kms_key_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyArn"))

    @kms_key_arn.setter
    def kms_key_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7737d527b3a7d99e6bbaa87658c85fd4120e00ec251cbd669b16d7f2e92b36af)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyArn", value)

    @builtins.property
    @jsii.member(jsii_name="secretArn")
    def secret_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "secretArn"))

    @secret_arn.setter
    def secret_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fc2e3d01991c19b216156f83a965d95ef975e45c293823b23a190ed0f6e80ca0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "secretArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfiguration"]:
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfiguration"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["GlueConnectionAuthenticationConfiguration"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ea7b80c9f726069b1800022977728e5a49f977ab42f749749f8337aba254072)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionConfig",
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
        "athena_properties": "athenaProperties",
        "authentication_configuration": "authenticationConfiguration",
        "catalog_id": "catalogId",
        "connection_properties": "connectionProperties",
        "connection_type": "connectionType",
        "description": "description",
        "id": "id",
        "match_criteria": "matchCriteria",
        "physical_connection_requirements": "physicalConnectionRequirements",
        "region": "region",
        "tags": "tags",
        "tags_all": "tagsAll",
    },
)
class GlueConnectionConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        athena_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        authentication_configuration: typing.Optional[typing.Union["GlueConnectionAuthenticationConfiguration", typing.Dict[builtins.str, typing.Any]]] = None,
        catalog_id: typing.Optional[builtins.str] = None,
        connection_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        connection_type: typing.Optional[builtins.str] = None,
        description: typing.Optional[builtins.str] = None,
        id: typing.Optional[builtins.str] = None,
        match_criteria: typing.Optional[typing.Sequence[builtins.str]] = None,
        physical_connection_requirements: typing.Optional[typing.Union["GlueConnectionPhysicalConnectionRequirements", typing.Dict[builtins.str, typing.Any]]] = None,
        region: typing.Optional[builtins.str] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        tags_all: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#name GlueConnection#name}.
        :param athena_properties: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#athena_properties GlueConnection#athena_properties}.
        :param authentication_configuration: authentication_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authentication_configuration GlueConnection#authentication_configuration}
        :param catalog_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#catalog_id GlueConnection#catalog_id}.
        :param connection_properties: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#connection_properties GlueConnection#connection_properties}.
        :param connection_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#connection_type GlueConnection#connection_type}.
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#description GlueConnection#description}.
        :param id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#id GlueConnection#id}. Please be aware that the id field is automatically added to all resources in Terraform providers using a Terraform provider SDK version below 2. If you experience problems setting this value it might not be settable. Please take a look at the provider documentation to ensure it should be settable.
        :param match_criteria: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#match_criteria GlueConnection#match_criteria}.
        :param physical_connection_requirements: physical_connection_requirements block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#physical_connection_requirements GlueConnection#physical_connection_requirements}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#region GlueConnection#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#tags GlueConnection#tags}.
        :param tags_all: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#tags_all GlueConnection#tags_all}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if isinstance(authentication_configuration, dict):
            authentication_configuration = GlueConnectionAuthenticationConfiguration(**authentication_configuration)
        if isinstance(physical_connection_requirements, dict):
            physical_connection_requirements = GlueConnectionPhysicalConnectionRequirements(**physical_connection_requirements)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0d5a87b1f81874cd8914f8f5786fb769368d1e9edb4d46a5edd4d7ecb828a3be)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument athena_properties", value=athena_properties, expected_type=type_hints["athena_properties"])
            check_type(argname="argument authentication_configuration", value=authentication_configuration, expected_type=type_hints["authentication_configuration"])
            check_type(argname="argument catalog_id", value=catalog_id, expected_type=type_hints["catalog_id"])
            check_type(argname="argument connection_properties", value=connection_properties, expected_type=type_hints["connection_properties"])
            check_type(argname="argument connection_type", value=connection_type, expected_type=type_hints["connection_type"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
            check_type(argname="argument match_criteria", value=match_criteria, expected_type=type_hints["match_criteria"])
            check_type(argname="argument physical_connection_requirements", value=physical_connection_requirements, expected_type=type_hints["physical_connection_requirements"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
            check_type(argname="argument tags_all", value=tags_all, expected_type=type_hints["tags_all"])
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
        if athena_properties is not None:
            self._values["athena_properties"] = athena_properties
        if authentication_configuration is not None:
            self._values["authentication_configuration"] = authentication_configuration
        if catalog_id is not None:
            self._values["catalog_id"] = catalog_id
        if connection_properties is not None:
            self._values["connection_properties"] = connection_properties
        if connection_type is not None:
            self._values["connection_type"] = connection_type
        if description is not None:
            self._values["description"] = description
        if id is not None:
            self._values["id"] = id
        if match_criteria is not None:
            self._values["match_criteria"] = match_criteria
        if physical_connection_requirements is not None:
            self._values["physical_connection_requirements"] = physical_connection_requirements
        if region is not None:
            self._values["region"] = region
        if tags is not None:
            self._values["tags"] = tags
        if tags_all is not None:
            self._values["tags_all"] = tags_all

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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#name GlueConnection#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def athena_properties(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#athena_properties GlueConnection#athena_properties}.'''
        result = self._values.get("athena_properties")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def authentication_configuration(
        self,
    ) -> typing.Optional["GlueConnectionAuthenticationConfiguration"]:
        '''authentication_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#authentication_configuration GlueConnection#authentication_configuration}
        '''
        result = self._values.get("authentication_configuration")
        return typing.cast(typing.Optional["GlueConnectionAuthenticationConfiguration"], result)

    @builtins.property
    def catalog_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#catalog_id GlueConnection#catalog_id}.'''
        result = self._values.get("catalog_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def connection_properties(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#connection_properties GlueConnection#connection_properties}.'''
        result = self._values.get("connection_properties")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def connection_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#connection_type GlueConnection#connection_type}.'''
        result = self._values.get("connection_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#description GlueConnection#description}.'''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#id GlueConnection#id}.

        Please be aware that the id field is automatically added to all resources in Terraform providers using a Terraform provider SDK version below 2.
        If you experience problems setting this value it might not be settable. Please take a look at the provider documentation to ensure it should be settable.
        '''
        result = self._values.get("id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def match_criteria(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#match_criteria GlueConnection#match_criteria}.'''
        result = self._values.get("match_criteria")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def physical_connection_requirements(
        self,
    ) -> typing.Optional["GlueConnectionPhysicalConnectionRequirements"]:
        '''physical_connection_requirements block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#physical_connection_requirements GlueConnection#physical_connection_requirements}
        '''
        result = self._values.get("physical_connection_requirements")
        return typing.cast(typing.Optional["GlueConnectionPhysicalConnectionRequirements"], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#region GlueConnection#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#tags GlueConnection#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def tags_all(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#tags_all GlueConnection#tags_all}.'''
        result = self._values.get("tags_all")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionPhysicalConnectionRequirements",
    jsii_struct_bases=[],
    name_mapping={
        "availability_zone": "availabilityZone",
        "security_group_id_list": "securityGroupIdList",
        "subnet_id": "subnetId",
    },
)
class GlueConnectionPhysicalConnectionRequirements:
    def __init__(
        self,
        *,
        availability_zone: typing.Optional[builtins.str] = None,
        security_group_id_list: typing.Optional[typing.Sequence[builtins.str]] = None,
        subnet_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param availability_zone: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#availability_zone GlueConnection#availability_zone}.
        :param security_group_id_list: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#security_group_id_list GlueConnection#security_group_id_list}.
        :param subnet_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#subnet_id GlueConnection#subnet_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c389247ed1da60f63e126bdc58a1bbdf34d486e86c501a0ca06025def4bc458)
            check_type(argname="argument availability_zone", value=availability_zone, expected_type=type_hints["availability_zone"])
            check_type(argname="argument security_group_id_list", value=security_group_id_list, expected_type=type_hints["security_group_id_list"])
            check_type(argname="argument subnet_id", value=subnet_id, expected_type=type_hints["subnet_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if availability_zone is not None:
            self._values["availability_zone"] = availability_zone
        if security_group_id_list is not None:
            self._values["security_group_id_list"] = security_group_id_list
        if subnet_id is not None:
            self._values["subnet_id"] = subnet_id

    @builtins.property
    def availability_zone(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#availability_zone GlueConnection#availability_zone}.'''
        result = self._values.get("availability_zone")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def security_group_id_list(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#security_group_id_list GlueConnection#security_group_id_list}.'''
        result = self._values.get("security_group_id_list")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def subnet_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/glue_connection#subnet_id GlueConnection#subnet_id}.'''
        result = self._values.get("subnet_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "GlueConnectionPhysicalConnectionRequirements(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class GlueConnectionPhysicalConnectionRequirementsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.glueConnection.GlueConnectionPhysicalConnectionRequirementsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__819b2449bd14464e31ca2606e91742d55c25743e9d0d850ecebd4c96c8a9bf82)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute])

    @jsii.member(jsii_name="resetAvailabilityZone")
    def reset_availability_zone(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAvailabilityZone", []))

    @jsii.member(jsii_name="resetSecurityGroupIdList")
    def reset_security_group_id_list(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSecurityGroupIdList", []))

    @jsii.member(jsii_name="resetSubnetId")
    def reset_subnet_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSubnetId", []))

    @builtins.property
    @jsii.member(jsii_name="availabilityZoneInput")
    def availability_zone_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "availabilityZoneInput"))

    @builtins.property
    @jsii.member(jsii_name="securityGroupIdListInput")
    def security_group_id_list_input(
        self,
    ) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "securityGroupIdListInput"))

    @builtins.property
    @jsii.member(jsii_name="subnetIdInput")
    def subnet_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "subnetIdInput"))

    @builtins.property
    @jsii.member(jsii_name="availabilityZone")
    def availability_zone(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "availabilityZone"))

    @availability_zone.setter
    def availability_zone(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__330bda31993445ad2740cc12a8d05b97f73591ebdcbe52c68c41e7fcc0ae15a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "availabilityZone", value)

    @builtins.property
    @jsii.member(jsii_name="securityGroupIdList")
    def security_group_id_list(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "securityGroupIdList"))

    @security_group_id_list.setter
    def security_group_id_list(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__81faafbc18040ba769eb7e48e3dde62b833f1111fd3bea59a889b947bd4d4f88)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "securityGroupIdList", value)

    @builtins.property
    @jsii.member(jsii_name="subnetId")
    def subnet_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "subnetId"))

    @subnet_id.setter
    def subnet_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__74bfbec722a180dad655da7b46dd648c504168d753286d9d3f3f8ef4dc4ff0e8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "subnetId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["GlueConnectionPhysicalConnectionRequirements"]:
        return typing.cast(typing.Optional["GlueConnectionPhysicalConnectionRequirements"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["GlueConnectionPhysicalConnectionRequirements"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b5e47ba247702d38a7bfdf87fb65d499449f921f509a582b314d0b71110ceae4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "GlueConnection",
    "GlueConnectionAuthenticationConfiguration",
    "GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials",
    "GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentialsOutputReference",
    "GlueConnectionAuthenticationConfigurationOauth2Properties",
    "GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties",
    "GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodePropertiesOutputReference",
    "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication",
    "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplicationOutputReference",
    "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials",
    "GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2CredentialsOutputReference",
    "GlueConnectionAuthenticationConfigurationOauth2PropertiesOutputReference",
    "GlueConnectionAuthenticationConfigurationOutputReference",
    "GlueConnectionConfig",
    "GlueConnectionPhysicalConnectionRequirements",
    "GlueConnectionPhysicalConnectionRequirementsOutputReference",
]

publication.publish()

def _typecheckingstub__adbd83f7bd4192601bd1dc36cfc3721e8c2cbb6c1791d6987601662fee037286(
    scope: _constructs_77d1e7e8.Construct,
    id_: builtins.str,
    *,
    name: builtins.str,
    athena_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    authentication_configuration: typing.Optional[typing.Union[GlueConnectionAuthenticationConfiguration, typing.Dict[builtins.str, typing.Any]]] = None,
    catalog_id: typing.Optional[builtins.str] = None,
    connection_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    connection_type: typing.Optional[builtins.str] = None,
    description: typing.Optional[builtins.str] = None,
    id: typing.Optional[builtins.str] = None,
    match_criteria: typing.Optional[typing.Sequence[builtins.str]] = None,
    physical_connection_requirements: typing.Optional[typing.Union[GlueConnectionPhysicalConnectionRequirements, typing.Dict[builtins.str, typing.Any]]] = None,
    region: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    tags_all: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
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

def _typecheckingstub__dc67505f2f6af787e1d403edd58ac3b2fdefbccd719f8e62aa74e36c406d2342(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b899f5914cf6bf90bc3a88a6adb223bb4cb8eb6c00a27edfc05fb0d02d513c20(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2bc2e4af587b2ee3e322766a21a7a5011bec910d6922259a8bb3d0597fcbcd46(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ae2706965473eec60072074bf7b6ff8b76f1fdb9aaa469a518c49af6a947bad8(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c170626540fb004af81846f5253ea0611aa4655496c42db0e11e468ea991e36(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9b8064825f8a262f232420bcd49e2ec632426147024098bedcf2f0278ceb5fab(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ace4b2fcd0c5ad623760ff95e62d21022562f8185917b28e10abb02a478c20e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__12a73e2166fbaf3a7cfb118f2db90aa0b2e5d7b880f6e363220cf9d10ed76e59(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c9d395f299e7cf0b3138636de3d0f41c14544466f56583f1043d4e308e5b87e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3da7455be0078f30a0ce0b5cef57425a36c168453b2e7b018fb709cfbd83b30(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bdd14bda58686f221cd5f3bf74e160660d54adf76441ff06a7f2abae2203d162(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__10edcf62afc51b4a56595976d0b97597b098b62210119c1b5a1d2b1dd354a3ad(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6b057a845a01fc83034cbd6398402ffa5938aaad6e576d64e8052db95c9df793(
    *,
    authentication_type: builtins.str,
    basic_authentication_credentials: typing.Optional[typing.Union[GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials, typing.Dict[builtins.str, typing.Any]]] = None,
    custom_authentication_credentials: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    kms_key_arn: typing.Optional[builtins.str] = None,
    oauth2_properties: typing.Optional[typing.Union[GlueConnectionAuthenticationConfigurationOauth2Properties, typing.Dict[builtins.str, typing.Any]]] = None,
    secret_arn: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1cf47cac53d4c7b29924092aec7f57e2bed031b407abb183555a8be18862464a(
    *,
    password: builtins.str,
    username: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f4e7553aa55303781057d27bd2eae78df3918582d04604fdf9292a1aba544d2f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__400141b2d4796da4760a64018e9f1b7bb2e24b8946c57b66b7eaab9ccdd6ad3a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b17a932c651d1a3ccb8c0a89b45a277ac849fe2b88b5dacc8156f792c070c7fd(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bb6c8a016507f84e637759813cc1f810f1c23eec10b63e8fcf94f6cefbb4587e(
    value: typing.Optional[GlueConnectionAuthenticationConfigurationBasicAuthenticationCredentials],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4352f8df1dedce1103d8aceb2182a93e1606acedf00848783e073c28a05325e7(
    *,
    authorization_code_properties: typing.Optional[typing.Union[GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties, typing.Dict[builtins.str, typing.Any]]] = None,
    oauth2_client_application: typing.Optional[typing.Union[GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication, typing.Dict[builtins.str, typing.Any]]] = None,
    oauth2_credentials: typing.Optional[typing.Union[GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials, typing.Dict[builtins.str, typing.Any]]] = None,
    oauth2_grant_type: typing.Optional[builtins.str] = None,
    token_url: typing.Optional[builtins.str] = None,
    token_url_parameters_map: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9d63d7b3403c43fd2cb53fc9a624810de329a2e01dc1a14255865ed0e0f592a7(
    *,
    authorization_code: builtins.str,
    redirect_uri: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d741075e3d150579860f53f2a3c9818a599bc6c72a804726de8453d770f97d23(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8fe9c9dbce3e6f36858fa3c338f6100f9bdef2309832132e29ddf5ba5d62a662(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1601e8109fda390147d32654ee6d87cb98217d05cec6cf4705ab0aef1b88b0fb(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f99303228d43961a3915aa1bc2bcd3d8252923c2e20b00aad61831516620baf(
    value: typing.Optional[GlueConnectionAuthenticationConfigurationOauth2PropertiesAuthorizationCodeProperties],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e52884f47f30d75d0cbb57534f39a89eb14cfaa9c45357c1d638c755decc9a47(
    *,
    aws_managed_client_application_reference: typing.Optional[builtins.str] = None,
    user_managed_client_application_client_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d015d3cde19e411c3d67fb346514184f76fb33b0433c0d9b6476e2b864330a5b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26e059a397ff586abb295f5ff47c4cdf1cbdb400a08a8ed6d2e5e5279122480e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cbb5effc8f17f3461b116184a45e6d1c11206e5958aa876182cbe34258d70ffe(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__debcdda3f98be01ccaec42067b8b4b2579522b8b6347e3e12f6494b3271ce98c(
    value: typing.Optional[GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2ClientApplication],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63f0a072fe0ec16ecd89d38f9634017bf719bb552efa588df50a549d6243c645(
    *,
    access_token: typing.Optional[builtins.str] = None,
    jwt_token: typing.Optional[builtins.str] = None,
    refresh_token: typing.Optional[builtins.str] = None,
    user_managed_client_application_client_secret: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f25521f14398983b4ee9659eb3977801a30e749042c4e9bfc2755e6718b1ff10(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e98cab6d5be56424cb2de99702314c58b1b9279bb9b2477bd3b20da1be58fff0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__057eaf7a4ee58fccbf288aef8808b0e3a08fd86d3cbcd7f868e911cfe9f87898(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9d89320735c2fb68921a11db1d52c7e2a5c2bc78c7931d93380dd0398446c747(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__05f096dc6dba8158b71d750e5315c1a7451caa8650b67f3a6bb65c8e1f0d7255(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__47c3cad3ee65e719b309f8d67adff11f868908e482219cfc57d6ef9533528783(
    value: typing.Optional[GlueConnectionAuthenticationConfigurationOauth2PropertiesOauth2Credentials],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__97b2e79ed87d83b74177d12edeb3660d1b8725c9322f377c273d571b90d129f7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__33ec20adc8dff76ee1fa361072320f5579ecd7681a184583a890ca26bc9a4745(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__27fdbfa3248b711a7e010e671e7d8a4d376f8c4dcd066fa3877cf3cf53a95fea(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2bab11b66e2b1acd7b01ffba3038dc140b2e59363f2db1610bc8643d8fb7004d(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0135dd0d8f97a70f2b3147b049710e6e2242c3a1a7ef64387591d59333692969(
    value: typing.Optional[GlueConnectionAuthenticationConfigurationOauth2Properties],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9c9761387f066c8e57ce518970d094b8ca11b40cd027a4eb5673880f66c17e9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca60aaef5c837ef536e03b79e87a7dfd9b902f2a9a4474174643ec6666d24986(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e5d745f70293acefd597aa4271fe598399098a5c2eb13082c34be18501b30a15(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7737d527b3a7d99e6bbaa87658c85fd4120e00ec251cbd669b16d7f2e92b36af(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fc2e3d01991c19b216156f83a965d95ef975e45c293823b23a190ed0f6e80ca0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ea7b80c9f726069b1800022977728e5a49f977ab42f749749f8337aba254072(
    value: typing.Optional[GlueConnectionAuthenticationConfiguration],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0d5a87b1f81874cd8914f8f5786fb769368d1e9edb4d46a5edd4d7ecb828a3be(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: builtins.str,
    athena_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    authentication_configuration: typing.Optional[typing.Union[GlueConnectionAuthenticationConfiguration, typing.Dict[builtins.str, typing.Any]]] = None,
    catalog_id: typing.Optional[builtins.str] = None,
    connection_properties: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    connection_type: typing.Optional[builtins.str] = None,
    description: typing.Optional[builtins.str] = None,
    id: typing.Optional[builtins.str] = None,
    match_criteria: typing.Optional[typing.Sequence[builtins.str]] = None,
    physical_connection_requirements: typing.Optional[typing.Union[GlueConnectionPhysicalConnectionRequirements, typing.Dict[builtins.str, typing.Any]]] = None,
    region: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    tags_all: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8c389247ed1da60f63e126bdc58a1bbdf34d486e86c501a0ca06025def4bc458(
    *,
    availability_zone: typing.Optional[builtins.str] = None,
    security_group_id_list: typing.Optional[typing.Sequence[builtins.str]] = None,
    subnet_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__819b2449bd14464e31ca2606e91742d55c25743e9d0d850ecebd4c96c8a9bf82(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__330bda31993445ad2740cc12a8d05b97f73591ebdcbe52c68c41e7fcc0ae15a4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__81faafbc18040ba769eb7e48e3dde62b833f1111fd3bea59a889b947bd4d4f88(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__74bfbec722a180dad655da7b46dd648c504168d753286d9d3f3f8ef4dc4ff0e8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b5e47ba247702d38a7bfdf87fb65d499449f921f509a582b314d0b71110ceae4(
    value: typing.Optional[GlueConnectionPhysicalConnectionRequirements],
) -> None:
    """Type checking stubs"""
    pass
