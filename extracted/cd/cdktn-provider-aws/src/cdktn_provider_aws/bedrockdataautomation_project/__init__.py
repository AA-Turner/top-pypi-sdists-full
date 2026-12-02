r'''
# `aws_bedrockdataautomation_project`

Refer to the Terraform Registry for docs: [`aws_bedrockdataautomation_project`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project).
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


class BedrockdataautomationProject(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProject",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project aws_bedrockdataautomation_project}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        name: builtins.str,
        custom_output_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        data_automation_library_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectDataAutomationLibraryConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        description: typing.Optional[builtins.str] = None,
        encryption_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectEncryptionConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        override_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        standard_output_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["BedrockdataautomationProjectTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        type: typing.Optional[builtins.str] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project aws_bedrockdataautomation_project} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#name BedrockdataautomationProject#name}.
        :param custom_output_configuration: custom_output_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#custom_output_configuration BedrockdataautomationProject#custom_output_configuration}
        :param data_automation_library_configuration: data_automation_library_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#data_automation_library_configuration BedrockdataautomationProject#data_automation_library_configuration}
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#description BedrockdataautomationProject#description}.
        :param encryption_configuration: encryption_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#encryption_configuration BedrockdataautomationProject#encryption_configuration}
        :param override_configuration: override_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#override_configuration BedrockdataautomationProject#override_configuration}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#region BedrockdataautomationProject#region}
        :param standard_output_configuration: standard_output_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#standard_output_configuration BedrockdataautomationProject#standard_output_configuration}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#tags BedrockdataautomationProject#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#timeouts BedrockdataautomationProject#timeouts}
        :param type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#type BedrockdataautomationProject#type}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__511013a025e746b58a2b6bc644a25bc74ebca22a894915e84a8f93d45ba74ffc)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = BedrockdataautomationProjectConfig(
            name=name,
            custom_output_configuration=custom_output_configuration,
            data_automation_library_configuration=data_automation_library_configuration,
            description=description,
            encryption_configuration=encryption_configuration,
            override_configuration=override_configuration,
            region=region,
            standard_output_configuration=standard_output_configuration,
            tags=tags,
            timeouts=timeouts,
            type=type,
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
        '''Generates CDKTN code for importing a BedrockdataautomationProject resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the BedrockdataautomationProject to import.
        :param import_from_id: The id of the existing BedrockdataautomationProject that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the BedrockdataautomationProject to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7cc3c5183735c7758058fadaa4fb16b2ac953fb06e2cca3cf761d97833496c87)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putCustomOutputConfiguration")
    def put_custom_output_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__106caefdb33c19a0f6307b5c80ee55f6bfe27bfbfb45984e157b05737c128d48)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCustomOutputConfiguration", [value]))

    @jsii.member(jsii_name="putDataAutomationLibraryConfiguration")
    def put_data_automation_library_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectDataAutomationLibraryConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a7e743811e0bde6fc3dd91aa770bed2656da0fa9f96d2b84bcf9add0db332a67)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDataAutomationLibraryConfiguration", [value]))

    @jsii.member(jsii_name="putEncryptionConfiguration")
    def put_encryption_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectEncryptionConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6c500fc1939f4c617910f117f9fc1ddd5711a517010e8645831c4c9a3c77474d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEncryptionConfiguration", [value]))

    @jsii.member(jsii_name="putOverrideConfiguration")
    def put_override_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2c5ca082d3e844ed655c90c7dd07315360971f6cb2e4ba235309172d462bd6f8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putOverrideConfiguration", [value]))

    @jsii.member(jsii_name="putStandardOutputConfiguration")
    def put_standard_output_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5f3020aef2f96bd55bf1894df254b69a69068e76eb30f42589afbdb65309ab7c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStandardOutputConfiguration", [value]))

    @jsii.member(jsii_name="putTimeouts")
    def put_timeouts(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#create BedrockdataautomationProject#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#delete BedrockdataautomationProject#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#update BedrockdataautomationProject#update}
        '''
        value = BedrockdataautomationProjectTimeouts(
            create=create, delete=delete, update=update
        )

        return typing.cast(None, jsii.invoke(self, "putTimeouts", [value]))

    @jsii.member(jsii_name="resetCustomOutputConfiguration")
    def reset_custom_output_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCustomOutputConfiguration", []))

    @jsii.member(jsii_name="resetDataAutomationLibraryConfiguration")
    def reset_data_automation_library_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataAutomationLibraryConfiguration", []))

    @jsii.member(jsii_name="resetDescription")
    def reset_description(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDescription", []))

    @jsii.member(jsii_name="resetEncryptionConfiguration")
    def reset_encryption_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEncryptionConfiguration", []))

    @jsii.member(jsii_name="resetOverrideConfiguration")
    def reset_override_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOverrideConfiguration", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetStandardOutputConfiguration")
    def reset_standard_output_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStandardOutputConfiguration", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

    @jsii.member(jsii_name="resetTimeouts")
    def reset_timeouts(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeouts", []))

    @jsii.member(jsii_name="resetType")
    def reset_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetType", []))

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
    @jsii.member(jsii_name="creationTime")
    def creation_time(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "creationTime"))

    @builtins.property
    @jsii.member(jsii_name="customOutputConfiguration")
    def custom_output_configuration(
        self,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationList":
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationList", jsii.get(self, "customOutputConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="dataAutomationLibraryConfiguration")
    def data_automation_library_configuration(
        self,
    ) -> "BedrockdataautomationProjectDataAutomationLibraryConfigurationList":
        return typing.cast("BedrockdataautomationProjectDataAutomationLibraryConfigurationList", jsii.get(self, "dataAutomationLibraryConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="encryptionConfiguration")
    def encryption_configuration(
        self,
    ) -> "BedrockdataautomationProjectEncryptionConfigurationList":
        return typing.cast("BedrockdataautomationProjectEncryptionConfigurationList", jsii.get(self, "encryptionConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="lastModifiedTime")
    def last_modified_time(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "lastModifiedTime"))

    @builtins.property
    @jsii.member(jsii_name="overrideConfiguration")
    def override_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationList", jsii.get(self, "overrideConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="projectStage")
    def project_stage(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "projectStage"))

    @builtins.property
    @jsii.member(jsii_name="standardOutputConfiguration")
    def standard_output_configuration(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationList", jsii.get(self, "standardOutputConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="status")
    def status(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "status"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="timeouts")
    def timeouts(self) -> "BedrockdataautomationProjectTimeoutsOutputReference":
        return typing.cast("BedrockdataautomationProjectTimeoutsOutputReference", jsii.get(self, "timeouts"))

    @builtins.property
    @jsii.member(jsii_name="customOutputConfigurationInput")
    def custom_output_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfiguration"]]], jsii.get(self, "customOutputConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="dataAutomationLibraryConfigurationInput")
    def data_automation_library_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]], jsii.get(self, "dataAutomationLibraryConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="descriptionInput")
    def description_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "descriptionInput"))

    @builtins.property
    @jsii.member(jsii_name="encryptionConfigurationInput")
    def encryption_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectEncryptionConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectEncryptionConfiguration"]]], jsii.get(self, "encryptionConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="overrideConfigurationInput")
    def override_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfiguration"]]], jsii.get(self, "overrideConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="standardOutputConfigurationInput")
    def standard_output_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfiguration"]]], jsii.get(self, "standardOutputConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="timeoutsInput")
    def timeouts_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectTimeouts"]], jsii.get(self, "timeoutsInput"))

    @builtins.property
    @jsii.member(jsii_name="typeInput")
    def type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "typeInput"))

    @builtins.property
    @jsii.member(jsii_name="description")
    def description(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "description"))

    @description.setter
    def description(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93a7539b2b7948af85303f5abd2b36067023c7c48cb5b7ad486dd4bb655a26b4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "description", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6803eec6ebb8a3fe598fbf4e54ad0e7245e3fa414a9bc64868b0c118b07dc32e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__19d43bd5750090171c79ff8cd200fc7e8b2e20857534cebe53bf480de352854e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__019b6265510e62c50e514a997b2d3c80b2eb3e5a264455c4159cb6aaf6d3c606)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)

    @builtins.property
    @jsii.member(jsii_name="type")
    def type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "type"))

    @type.setter
    def type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__322d4cf5905d15e41a16d53607c1cedf258d4aa712d259019cadea4723270b9f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "type", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectConfig",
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
        "custom_output_configuration": "customOutputConfiguration",
        "data_automation_library_configuration": "dataAutomationLibraryConfiguration",
        "description": "description",
        "encryption_configuration": "encryptionConfiguration",
        "override_configuration": "overrideConfiguration",
        "region": "region",
        "standard_output_configuration": "standardOutputConfiguration",
        "tags": "tags",
        "timeouts": "timeouts",
        "type": "type",
    },
)
class BedrockdataautomationProjectConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        custom_output_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        data_automation_library_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectDataAutomationLibraryConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        description: typing.Optional[builtins.str] = None,
        encryption_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectEncryptionConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        override_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        standard_output_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["BedrockdataautomationProjectTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        type: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#name BedrockdataautomationProject#name}.
        :param custom_output_configuration: custom_output_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#custom_output_configuration BedrockdataautomationProject#custom_output_configuration}
        :param data_automation_library_configuration: data_automation_library_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#data_automation_library_configuration BedrockdataautomationProject#data_automation_library_configuration}
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#description BedrockdataautomationProject#description}.
        :param encryption_configuration: encryption_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#encryption_configuration BedrockdataautomationProject#encryption_configuration}
        :param override_configuration: override_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#override_configuration BedrockdataautomationProject#override_configuration}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#region BedrockdataautomationProject#region}
        :param standard_output_configuration: standard_output_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#standard_output_configuration BedrockdataautomationProject#standard_output_configuration}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#tags BedrockdataautomationProject#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#timeouts BedrockdataautomationProject#timeouts}
        :param type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#type BedrockdataautomationProject#type}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if isinstance(timeouts, dict):
            timeouts = BedrockdataautomationProjectTimeouts(**timeouts)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__191c125902581efe1cbe67f4f979d179897f8c4b4dd819a2acabfc56e05aa870)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument custom_output_configuration", value=custom_output_configuration, expected_type=type_hints["custom_output_configuration"])
            check_type(argname="argument data_automation_library_configuration", value=data_automation_library_configuration, expected_type=type_hints["data_automation_library_configuration"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument encryption_configuration", value=encryption_configuration, expected_type=type_hints["encryption_configuration"])
            check_type(argname="argument override_configuration", value=override_configuration, expected_type=type_hints["override_configuration"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument standard_output_configuration", value=standard_output_configuration, expected_type=type_hints["standard_output_configuration"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
            check_type(argname="argument timeouts", value=timeouts, expected_type=type_hints["timeouts"])
            check_type(argname="argument type", value=type, expected_type=type_hints["type"])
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
        if custom_output_configuration is not None:
            self._values["custom_output_configuration"] = custom_output_configuration
        if data_automation_library_configuration is not None:
            self._values["data_automation_library_configuration"] = data_automation_library_configuration
        if description is not None:
            self._values["description"] = description
        if encryption_configuration is not None:
            self._values["encryption_configuration"] = encryption_configuration
        if override_configuration is not None:
            self._values["override_configuration"] = override_configuration
        if region is not None:
            self._values["region"] = region
        if standard_output_configuration is not None:
            self._values["standard_output_configuration"] = standard_output_configuration
        if tags is not None:
            self._values["tags"] = tags
        if timeouts is not None:
            self._values["timeouts"] = timeouts
        if type is not None:
            self._values["type"] = type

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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#name BedrockdataautomationProject#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def custom_output_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfiguration"]]]:
        '''custom_output_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#custom_output_configuration BedrockdataautomationProject#custom_output_configuration}
        '''
        result = self._values.get("custom_output_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfiguration"]]], result)

    @builtins.property
    def data_automation_library_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]]:
        '''data_automation_library_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#data_automation_library_configuration BedrockdataautomationProject#data_automation_library_configuration}
        '''
        result = self._values.get("data_automation_library_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]], result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#description BedrockdataautomationProject#description}.'''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def encryption_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectEncryptionConfiguration"]]]:
        '''encryption_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#encryption_configuration BedrockdataautomationProject#encryption_configuration}
        '''
        result = self._values.get("encryption_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectEncryptionConfiguration"]]], result)

    @builtins.property
    def override_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfiguration"]]]:
        '''override_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#override_configuration BedrockdataautomationProject#override_configuration}
        '''
        result = self._values.get("override_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfiguration"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#region BedrockdataautomationProject#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def standard_output_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfiguration"]]]:
        '''standard_output_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#standard_output_configuration BedrockdataautomationProject#standard_output_configuration}
        '''
        result = self._values.get("standard_output_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfiguration"]]], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#tags BedrockdataautomationProject#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def timeouts(self) -> typing.Optional["BedrockdataautomationProjectTimeouts"]:
        '''timeouts block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#timeouts BedrockdataautomationProject#timeouts}
        '''
        result = self._values.get("timeouts")
        return typing.cast(typing.Optional["BedrockdataautomationProjectTimeouts"], result)

    @builtins.property
    def type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#type BedrockdataautomationProject#type}.'''
        result = self._values.get("type")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfiguration",
    jsii_struct_bases=[],
    name_mapping={"blueprint": "blueprint", "document": "document"},
)
class BedrockdataautomationProjectCustomOutputConfiguration:
    def __init__(
        self,
        *,
        blueprint: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfigurationBlueprint", typing.Dict[builtins.str, typing.Any]]]]] = None,
        document: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfigurationDocument", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param blueprint: blueprint block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint BedrockdataautomationProject#blueprint}
        :param document: document block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#document BedrockdataautomationProject#document}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__af567581967effb22f70d66a0ec375f6e22fc18089b607f5ed87c92fb9b26700)
            check_type(argname="argument blueprint", value=blueprint, expected_type=type_hints["blueprint"])
            check_type(argname="argument document", value=document, expected_type=type_hints["document"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if blueprint is not None:
            self._values["blueprint"] = blueprint
        if document is not None:
            self._values["document"] = document

    @builtins.property
    def blueprint(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]]:
        '''blueprint block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint BedrockdataautomationProject#blueprint}
        '''
        result = self._values.get("blueprint")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]], result)

    @builtins.property
    def document(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocument"]]]:
        '''document block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#document BedrockdataautomationProject#document}
        '''
        result = self._values.get("document")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocument"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectCustomOutputConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationBlueprint",
    jsii_struct_bases=[],
    name_mapping={
        "blueprint_arn": "blueprintArn",
        "blueprint_stage": "blueprintStage",
        "blueprint_version": "blueprintVersion",
    },
)
class BedrockdataautomationProjectCustomOutputConfigurationBlueprint:
    def __init__(
        self,
        *,
        blueprint_arn: builtins.str,
        blueprint_stage: typing.Optional[builtins.str] = None,
        blueprint_version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param blueprint_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_arn BedrockdataautomationProject#blueprint_arn}.
        :param blueprint_stage: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_stage BedrockdataautomationProject#blueprint_stage}.
        :param blueprint_version: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_version BedrockdataautomationProject#blueprint_version}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7a4714bb3a0dda8e57c122e969a7c3372813b555af28e9351a6552c111def7ec)
            check_type(argname="argument blueprint_arn", value=blueprint_arn, expected_type=type_hints["blueprint_arn"])
            check_type(argname="argument blueprint_stage", value=blueprint_stage, expected_type=type_hints["blueprint_stage"])
            check_type(argname="argument blueprint_version", value=blueprint_version, expected_type=type_hints["blueprint_version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "blueprint_arn": blueprint_arn,
        }
        if blueprint_stage is not None:
            self._values["blueprint_stage"] = blueprint_stage
        if blueprint_version is not None:
            self._values["blueprint_version"] = blueprint_version

    @builtins.property
    def blueprint_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_arn BedrockdataautomationProject#blueprint_arn}.'''
        result = self._values.get("blueprint_arn")
        assert result is not None, "Required property 'blueprint_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def blueprint_stage(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_stage BedrockdataautomationProject#blueprint_stage}.'''
        result = self._values.get("blueprint_stage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def blueprint_version(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_version BedrockdataautomationProject#blueprint_version}.'''
        result = self._values.get("blueprint_version")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectCustomOutputConfigurationBlueprint(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectCustomOutputConfigurationBlueprintList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationBlueprintList",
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
            type_hints = cached_type_hints(_typecheckingstub__edd713c0c354164c365339f62703b747f2187f7865dba80ea4b500ab5dc3b88e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationBlueprintOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__671f961074334e5d072df6cada80eb3ec61153b3a5c2ed5cc38f9a3e31b572ed)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationBlueprintOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3daaef6f5b6ded13bd4c2457b603dda47246105bd181bd5a56039a106e0a8810)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectCustomOutputConfigurationBlueprintOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationBlueprintOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d68c396dd8af3f1354295beb29efdc5bb9d88f9443ce9aa364a917f50c89559c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetBlueprintStage")
    def reset_blueprint_stage(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBlueprintStage", []))

    @jsii.member(jsii_name="resetBlueprintVersion")
    def reset_blueprint_version(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBlueprintVersion", []))

    @builtins.property
    @jsii.member(jsii_name="blueprintArnInput")
    def blueprint_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "blueprintArnInput"))

    @builtins.property
    @jsii.member(jsii_name="blueprintStageInput")
    def blueprint_stage_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "blueprintStageInput"))

    @builtins.property
    @jsii.member(jsii_name="blueprintVersionInput")
    def blueprint_version_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "blueprintVersionInput"))

    @builtins.property
    @jsii.member(jsii_name="blueprintArn")
    def blueprint_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "blueprintArn"))

    @blueprint_arn.setter
    def blueprint_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__903f70e5c1bd670cc331a558eccfdc05bb3e4aecdf3e40c2ce7ba67081aef830)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "blueprintArn", value)

    @builtins.property
    @jsii.member(jsii_name="blueprintStage")
    def blueprint_stage(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "blueprintStage"))

    @blueprint_stage.setter
    def blueprint_stage(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__40a2f4e7a3c0abf99e9ec12b6ed0d1b47d05db9af3f7222e82ca195643194314)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "blueprintStage", value)

    @builtins.property
    @jsii.member(jsii_name="blueprintVersion")
    def blueprint_version(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "blueprintVersion"))

    @blueprint_version.setter
    def blueprint_version(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__795871a0216baf973b8b230ac25fb7f641df10ceb8233ddeeb5bf81f92a36174)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "blueprintVersion", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f693c24c7f858089b1e2e6da1ae0b352916275c5ade759381e4c3f82a77cd1ab)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationDocument",
    jsii_struct_bases=[],
    name_mapping={"fallback_blueprint": "fallbackBlueprint"},
)
class BedrockdataautomationProjectCustomOutputConfigurationDocument:
    def __init__(
        self,
        *,
        fallback_blueprint: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param fallback_blueprint: fallback_blueprint block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#fallback_blueprint BedrockdataautomationProject#fallback_blueprint}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__430ba208c14f5980d368bfa3ce09c1e40d4c97eff4b7215a74563dc6d7ba76c6)
            check_type(argname="argument fallback_blueprint", value=fallback_blueprint, expected_type=type_hints["fallback_blueprint"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if fallback_blueprint is not None:
            self._values["fallback_blueprint"] = fallback_blueprint

    @builtins.property
    def fallback_blueprint(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]]:
        '''fallback_blueprint block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#fallback_blueprint BedrockdataautomationProject#fallback_blueprint}
        '''
        result = self._values.get("fallback_blueprint")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectCustomOutputConfigurationDocument(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint",
    jsii_struct_bases=[],
    name_mapping={
        "blueprint_arn": "blueprintArn",
        "blueprint_stage": "blueprintStage",
        "blueprint_version": "blueprintVersion",
    },
)
class BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint:
    def __init__(
        self,
        *,
        blueprint_arn: builtins.str,
        blueprint_stage: typing.Optional[builtins.str] = None,
        blueprint_version: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param blueprint_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_arn BedrockdataautomationProject#blueprint_arn}.
        :param blueprint_stage: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_stage BedrockdataautomationProject#blueprint_stage}.
        :param blueprint_version: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_version BedrockdataautomationProject#blueprint_version}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ca98cf83f054cd234b403290705b0e2ef6fbb7737d6369bc8c389e72179b831a)
            check_type(argname="argument blueprint_arn", value=blueprint_arn, expected_type=type_hints["blueprint_arn"])
            check_type(argname="argument blueprint_stage", value=blueprint_stage, expected_type=type_hints["blueprint_stage"])
            check_type(argname="argument blueprint_version", value=blueprint_version, expected_type=type_hints["blueprint_version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "blueprint_arn": blueprint_arn,
        }
        if blueprint_stage is not None:
            self._values["blueprint_stage"] = blueprint_stage
        if blueprint_version is not None:
            self._values["blueprint_version"] = blueprint_version

    @builtins.property
    def blueprint_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_arn BedrockdataautomationProject#blueprint_arn}.'''
        result = self._values.get("blueprint_arn")
        assert result is not None, "Required property 'blueprint_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def blueprint_stage(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_stage BedrockdataautomationProject#blueprint_stage}.'''
        result = self._values.get("blueprint_stage")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def blueprint_version(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#blueprint_version BedrockdataautomationProject#blueprint_version}.'''
        result = self._values.get("blueprint_version")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintList",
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
            type_hints = cached_type_hints(_typecheckingstub__71aec7f6560b5c74ad63e67ed2b258d1b2479d54cb07e429bec0ad1d812f0a63)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9736f9927f45d51d8e8e0ee647bc5fe41e185d0d84e054ea9818e3cd5bdeaeae)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d463bbe22f8df67cfa721cac693b3b64fb32ea9268e103597cf2f896f6fd6fc1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4d2c743ec98c3bcb250db2760cdec0c7b2e377a11590395914405a33f4227537)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetBlueprintStage")
    def reset_blueprint_stage(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBlueprintStage", []))

    @jsii.member(jsii_name="resetBlueprintVersion")
    def reset_blueprint_version(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBlueprintVersion", []))

    @builtins.property
    @jsii.member(jsii_name="blueprintArnInput")
    def blueprint_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "blueprintArnInput"))

    @builtins.property
    @jsii.member(jsii_name="blueprintStageInput")
    def blueprint_stage_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "blueprintStageInput"))

    @builtins.property
    @jsii.member(jsii_name="blueprintVersionInput")
    def blueprint_version_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "blueprintVersionInput"))

    @builtins.property
    @jsii.member(jsii_name="blueprintArn")
    def blueprint_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "blueprintArn"))

    @blueprint_arn.setter
    def blueprint_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0f16f0f8f503b58759d6bf15821eda0b734e3f2b5d52a15318aca83408f72bb7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "blueprintArn", value)

    @builtins.property
    @jsii.member(jsii_name="blueprintStage")
    def blueprint_stage(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "blueprintStage"))

    @blueprint_stage.setter
    def blueprint_stage(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0246e22391db7fa7a9c563c8da59ffb6db7bb1f5a73c9a52bb16e2f7a0e122fe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "blueprintStage", value)

    @builtins.property
    @jsii.member(jsii_name="blueprintVersion")
    def blueprint_version(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "blueprintVersion"))

    @blueprint_version.setter
    def blueprint_version(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e4fe6bbb8d3965c86effc6fcc41941101839448a5714ab15b79f667b7d6f1b32)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "blueprintVersion", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__40f60d423262d0e780a32d876bb98d30627d2b9c09c9aff3d854517f300e8397)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectCustomOutputConfigurationDocumentList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationDocumentList",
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
            type_hints = cached_type_hints(_typecheckingstub__c90816e7c86a87a62b6d1a7626175f7652d9306649b57e60abe22e51d8f78de3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationDocumentOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5d6db1a7c7866e07c5b8b8b673731362bbe8e1d7793a039a8de5ca1bcd06d484)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationDocumentOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocument"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocument"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocument"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__174e49742c3c4a9c4ebe877ae3efe9ce6b315f9153f514327730ecd40f15973f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectCustomOutputConfigurationDocumentOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationDocumentOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b6ad44cc2e85588b327b4b5a24d922b3f4851572cf8fb98ec80e6349c0eff718)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putFallbackBlueprint")
    def put_fallback_blueprint(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e8822d6b3bb2d9b082f9eeeae7ddd4133d06c788c29522ff90d7f0a082b1a469)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFallbackBlueprint", [value]))

    @jsii.member(jsii_name="resetFallbackBlueprint")
    def reset_fallback_blueprint(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFallbackBlueprint", []))

    @builtins.property
    @jsii.member(jsii_name="fallbackBlueprint")
    def fallback_blueprint(
        self,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintList":
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintList", jsii.get(self, "fallbackBlueprint"))

    @builtins.property
    @jsii.member(jsii_name="fallbackBlueprintInput")
    def fallback_blueprint_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint"]]], jsii.get(self, "fallbackBlueprintInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationDocument"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationDocument"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfigurationDocument"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b8f074ff9bb4ad195f6f39146c55fcd2defd98abf88d5545398c2abdf993fc31)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectCustomOutputConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__f296493ed93f7f2aa815c92e4b9190fe1acc509c34ba5261f5744c6ca4ecb486)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d584c1ad09523d90e988e8b94c990e469348cb3e330fc2bd4d4e7df535d7bf51)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5d2aa80e03119edfe4be7bc10978d865e77c63e4a633db5f626f6de55d9d760e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectCustomOutputConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectCustomOutputConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__aab4d081fe64dcbab5ed6a1774deb0ba58e17e6ae75de400866b464be4361bf5)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putBlueprint")
    def put_blueprint(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfigurationBlueprint", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fe2cca6dcd0425d1fb6a7cabfe14c32cd1d62e9e5a7c15cfeca68b3e69718fb3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBlueprint", [value]))

    @jsii.member(jsii_name="putDocument")
    def put_document(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectCustomOutputConfigurationDocument", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02a03cd1b914a15d3ef851e33c042afaa674d3c2bf164d83e231418188779f5f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDocument", [value]))

    @jsii.member(jsii_name="resetBlueprint")
    def reset_blueprint(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBlueprint", []))

    @jsii.member(jsii_name="resetDocument")
    def reset_document(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDocument", []))

    @builtins.property
    @jsii.member(jsii_name="blueprint")
    def blueprint(
        self,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationBlueprintList":
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationBlueprintList", jsii.get(self, "blueprint"))

    @builtins.property
    @jsii.member(jsii_name="document")
    def document(
        self,
    ) -> "BedrockdataautomationProjectCustomOutputConfigurationDocumentList":
        return typing.cast("BedrockdataautomationProjectCustomOutputConfigurationDocumentList", jsii.get(self, "document"))

    @builtins.property
    @jsii.member(jsii_name="blueprintInput")
    def blueprint_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationBlueprint"]]], jsii.get(self, "blueprintInput"))

    @builtins.property
    @jsii.member(jsii_name="documentInput")
    def document_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocument"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectCustomOutputConfigurationDocument"]]], jsii.get(self, "documentInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectCustomOutputConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9532c829ca76284a585757b6ffe77e72972ce5a22546ac24ac322aea3d8ccea6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectDataAutomationLibraryConfiguration",
    jsii_struct_bases=[],
    name_mapping={"library": "library"},
)
class BedrockdataautomationProjectDataAutomationLibraryConfiguration:
    def __init__(
        self,
        *,
        library: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param library: library block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#library BedrockdataautomationProject#library}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__353675ac564ff896b315ffa23592db50cbe92204eb5bcf5b15a7b8422cd967d3)
            check_type(argname="argument library", value=library, expected_type=type_hints["library"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if library is not None:
            self._values["library"] = library

    @builtins.property
    def library(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]]:
        '''library block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#library BedrockdataautomationProject#library}
        '''
        result = self._values.get("library")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectDataAutomationLibraryConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary",
    jsii_struct_bases=[],
    name_mapping={"library_arn": "libraryArn"},
)
class BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary:
    def __init__(self, *, library_arn: builtins.str) -> None:
        '''
        :param library_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#library_arn BedrockdataautomationProject#library_arn}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__36a68f2125ff4cba220ca0ca0eb170b654ba377f9d3ec70a9db6a27ced7e5b6e)
            check_type(argname="argument library_arn", value=library_arn, expected_type=type_hints["library_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "library_arn": library_arn,
        }

    @builtins.property
    def library_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#library_arn BedrockdataautomationProject#library_arn}.'''
        result = self._values.get("library_arn")
        assert result is not None, "Required property 'library_arn' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryList",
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
            type_hints = cached_type_hints(_typecheckingstub__4f20dc0fee335864563d2cb6cba0bc955274db758851de0289b47879ee9e9de4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4d173af3a6911f013a503d99c6128431ef90f450fb9b8f47a1594287bfcfc07f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__40a11f448e0c31152249c80115a2f8947e50b8d06db179c82b65fec40fd08b10)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__29f20cd00e5463ca9848f65ec08ed97eee340fd7960eaaf06226697f517ad70d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="libraryArnInput")
    def library_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "libraryArnInput"))

    @builtins.property
    @jsii.member(jsii_name="libraryArn")
    def library_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "libraryArn"))

    @library_arn.setter
    def library_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5f1023dee9f3d9cb3ce8ffd8c8c51dd029991ec4396e9d3640f3e2f87970e9a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "libraryArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26c4c4659d15bfd6dc076bd690b7df23814a15446fad07ee23f4e444c6ed87d6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectDataAutomationLibraryConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectDataAutomationLibraryConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__bbb145d7e4b658c06d619df3cd68604621e30fa3619587f0cfd987fedbe1865c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectDataAutomationLibraryConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6a8793d0fc39db98b9c65c7d6fb64f9bf08fd084a59adf521f2a636aa466e967)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectDataAutomationLibraryConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f778ccb0217f161dbd80bfcc8021dd1150fc7c254d51e2870ab96abc9d0129e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectDataAutomationLibraryConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectDataAutomationLibraryConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__040bcf39c0fb338431d9ee2565cb70cc3f3941d29f534671c53419bf3bdba614)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putLibrary")
    def put_library(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bb9d49285f9da3ccdfbeb8907232a01f73fc2e84b76a121e65b92a62b471a9c2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLibrary", [value]))

    @jsii.member(jsii_name="resetLibrary")
    def reset_library(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLibrary", []))

    @builtins.property
    @jsii.member(jsii_name="library")
    def library(
        self,
    ) -> "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryList":
        return typing.cast("BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryList", jsii.get(self, "library"))

    @builtins.property
    @jsii.member(jsii_name="libraryInput")
    def library_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary"]]], jsii.get(self, "libraryInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectDataAutomationLibraryConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectDataAutomationLibraryConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectDataAutomationLibraryConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cc91da2b9a2ddeb95004892a9279ddb7daebbf8c4ed10220145adb555d516954)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectEncryptionConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "kms_key_id": "kmsKeyId",
        "kms_encryption_context": "kmsEncryptionContext",
    },
)
class BedrockdataautomationProjectEncryptionConfiguration:
    def __init__(
        self,
        *,
        kms_key_id: builtins.str,
        kms_encryption_context: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    ) -> None:
        '''
        :param kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#kms_key_id BedrockdataautomationProject#kms_key_id}.
        :param kms_encryption_context: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#kms_encryption_context BedrockdataautomationProject#kms_encryption_context}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ae67f13406e9f165a01cbae36f37ea363e0717d66d071e75be34495f5bf6701c)
            check_type(argname="argument kms_key_id", value=kms_key_id, expected_type=type_hints["kms_key_id"])
            check_type(argname="argument kms_encryption_context", value=kms_encryption_context, expected_type=type_hints["kms_encryption_context"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "kms_key_id": kms_key_id,
        }
        if kms_encryption_context is not None:
            self._values["kms_encryption_context"] = kms_encryption_context

    @builtins.property
    def kms_key_id(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#kms_key_id BedrockdataautomationProject#kms_key_id}.'''
        result = self._values.get("kms_key_id")
        assert result is not None, "Required property 'kms_key_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def kms_encryption_context(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#kms_encryption_context BedrockdataautomationProject#kms_encryption_context}.'''
        result = self._values.get("kms_encryption_context")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectEncryptionConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectEncryptionConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectEncryptionConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__16fc128af6050b1f0f2910dbcd1ebcfbbf5390fc76e5b12de1f349b3220ec30b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectEncryptionConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4da548a56d7e3689a536ac10bb2c8261125b8cda7913c3190ff60dd0b5ef3807)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectEncryptionConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectEncryptionConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectEncryptionConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectEncryptionConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fbcdc929a29713696eaadc102f44c97a47ec62821c4eb493f4e1e6244c289b23)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectEncryptionConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectEncryptionConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c8e3a4839ed2b96b889127d523cad65ff55f6aa5a5a4d053d4eead291d714cb6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetKmsEncryptionContext")
    def reset_kms_encryption_context(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKmsEncryptionContext", []))

    @builtins.property
    @jsii.member(jsii_name="kmsEncryptionContextInput")
    def kms_encryption_context_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "kmsEncryptionContextInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyIdInput")
    def kms_key_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsEncryptionContext")
    def kms_encryption_context(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "kmsEncryptionContext"))

    @kms_encryption_context.setter
    def kms_encryption_context(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3ea5cc22c1740f40524ab0fb9146c8c7c520b979a9013cd371b9aef5217da8f2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsEncryptionContext", value)

    @builtins.property
    @jsii.member(jsii_name="kmsKeyId")
    def kms_key_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyId"))

    @kms_key_id.setter
    def kms_key_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ce24fcf00f40af735c03d8edc5d6768983f4c7b621d346b0c08816b1aa21faa8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectEncryptionConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectEncryptionConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectEncryptionConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1bf42fc5004e64e4efb48db4e8c65b56426c754cdb4744c77508ac7d601ed91a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "audio": "audio",
        "document": "document",
        "image": "image",
        "modality_routing": "modalityRouting",
        "video": "video",
    },
)
class BedrockdataautomationProjectOverrideConfiguration:
    def __init__(
        self,
        *,
        audio: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudio", typing.Dict[builtins.str, typing.Any]]]]] = None,
        document: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocument", typing.Dict[builtins.str, typing.Any]]]]] = None,
        image: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImage", typing.Dict[builtins.str, typing.Any]]]]] = None,
        modality_routing: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationModalityRouting", typing.Dict[builtins.str, typing.Any]]]]] = None,
        video: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideo", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param audio: audio block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#audio BedrockdataautomationProject#audio}
        :param document: document block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#document BedrockdataautomationProject#document}
        :param image: image block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#image BedrockdataautomationProject#image}
        :param modality_routing: modality_routing block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_routing BedrockdataautomationProject#modality_routing}
        :param video: video block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#video BedrockdataautomationProject#video}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__520e5fe3268213e9acec8566efbd7601bdc71837ce43d3f10d7dd3f385ef54fe)
            check_type(argname="argument audio", value=audio, expected_type=type_hints["audio"])
            check_type(argname="argument document", value=document, expected_type=type_hints["document"])
            check_type(argname="argument image", value=image, expected_type=type_hints["image"])
            check_type(argname="argument modality_routing", value=modality_routing, expected_type=type_hints["modality_routing"])
            check_type(argname="argument video", value=video, expected_type=type_hints["video"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if audio is not None:
            self._values["audio"] = audio
        if document is not None:
            self._values["document"] = document
        if image is not None:
            self._values["image"] = image
        if modality_routing is not None:
            self._values["modality_routing"] = modality_routing
        if video is not None:
            self._values["video"] = video

    @builtins.property
    def audio(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudio"]]]:
        '''audio block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#audio BedrockdataautomationProject#audio}
        '''
        result = self._values.get("audio")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudio"]]], result)

    @builtins.property
    def document(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocument"]]]:
        '''document block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#document BedrockdataautomationProject#document}
        '''
        result = self._values.get("document")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocument"]]], result)

    @builtins.property
    def image(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImage"]]]:
        '''image block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#image BedrockdataautomationProject#image}
        '''
        result = self._values.get("image")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImage"]]], result)

    @builtins.property
    def modality_routing(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]]:
        '''modality_routing block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_routing BedrockdataautomationProject#modality_routing}
        '''
        result = self._values.get("modality_routing")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]], result)

    @builtins.property
    def video(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideo"]]]:
        '''video block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#video BedrockdataautomationProject#video}
        '''
        result = self._values.get("video")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideo"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudio",
    jsii_struct_bases=[],
    name_mapping={
        "language_configuration": "languageConfiguration",
        "modality_processing": "modalityProcessing",
        "sensitive_data_configuration": "sensitiveDataConfiguration",
    },
)
class BedrockdataautomationProjectOverrideConfigurationAudio:
    def __init__(
        self,
        *,
        language_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        modality_processing: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing", typing.Dict[builtins.str, typing.Any]]]]] = None,
        sensitive_data_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param language_configuration: language_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#language_configuration BedrockdataautomationProject#language_configuration}
        :param modality_processing: modality_processing block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        :param sensitive_data_configuration: sensitive_data_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8f4706f7ff168638e158116c9baa7e8ca7a9102843cc7e6a26880d513d4bd496)
            check_type(argname="argument language_configuration", value=language_configuration, expected_type=type_hints["language_configuration"])
            check_type(argname="argument modality_processing", value=modality_processing, expected_type=type_hints["modality_processing"])
            check_type(argname="argument sensitive_data_configuration", value=sensitive_data_configuration, expected_type=type_hints["sensitive_data_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if language_configuration is not None:
            self._values["language_configuration"] = language_configuration
        if modality_processing is not None:
            self._values["modality_processing"] = modality_processing
        if sensitive_data_configuration is not None:
            self._values["sensitive_data_configuration"] = sensitive_data_configuration

    @builtins.property
    def language_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]]:
        '''language_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#language_configuration BedrockdataautomationProject#language_configuration}
        '''
        result = self._values.get("language_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]], result)

    @builtins.property
    def modality_processing(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]]:
        '''modality_processing block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        '''
        result = self._values.get("modality_processing")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]], result)

    @builtins.property
    def sensitive_data_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]]:
        '''sensitive_data_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        '''
        result = self._values.get("sensitive_data_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationAudio(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "generative_output_language": "generativeOutputLanguage",
        "identify_multiple_languages": "identifyMultipleLanguages",
        "input_languages": "inputLanguages",
    },
)
class BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration:
    def __init__(
        self,
        *,
        generative_output_language: typing.Optional[builtins.str] = None,
        identify_multiple_languages: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        input_languages: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param generative_output_language: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_output_language BedrockdataautomationProject#generative_output_language}.
        :param identify_multiple_languages: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#identify_multiple_languages BedrockdataautomationProject#identify_multiple_languages}.
        :param input_languages: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#input_languages BedrockdataautomationProject#input_languages}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c426ac20d9b58ab681d6cf40eb14c2791fb317b16ad13069621dcf014bac8e7)
            check_type(argname="argument generative_output_language", value=generative_output_language, expected_type=type_hints["generative_output_language"])
            check_type(argname="argument identify_multiple_languages", value=identify_multiple_languages, expected_type=type_hints["identify_multiple_languages"])
            check_type(argname="argument input_languages", value=input_languages, expected_type=type_hints["input_languages"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if generative_output_language is not None:
            self._values["generative_output_language"] = generative_output_language
        if identify_multiple_languages is not None:
            self._values["identify_multiple_languages"] = identify_multiple_languages
        if input_languages is not None:
            self._values["input_languages"] = input_languages

    @builtins.property
    def generative_output_language(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_output_language BedrockdataautomationProject#generative_output_language}.'''
        result = self._values.get("generative_output_language")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def identify_multiple_languages(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#identify_multiple_languages BedrockdataautomationProject#identify_multiple_languages}.'''
        result = self._values.get("identify_multiple_languages")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def input_languages(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#input_languages BedrockdataautomationProject#input_languages}.'''
        result = self._values.get("input_languages")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__c8d0264a43750a18778a4b4019693c10993caa7f5b25e39cea679767e2ed3c99)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c25f8796281f437f6d28e637ea4c9758bafc19450988210ac575dbba87fa6364)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ab9e12d2669ac518401308ee0a2a3e1fbdef0ef69560ebbd32d4f9fb4381713)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__6236040b97ffe7d25509ba71c07c788bdc64e700295cebc3d40259f6b93a7b57)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetGenerativeOutputLanguage")
    def reset_generative_output_language(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetGenerativeOutputLanguage", []))

    @jsii.member(jsii_name="resetIdentifyMultipleLanguages")
    def reset_identify_multiple_languages(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIdentifyMultipleLanguages", []))

    @jsii.member(jsii_name="resetInputLanguages")
    def reset_input_languages(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInputLanguages", []))

    @builtins.property
    @jsii.member(jsii_name="generativeOutputLanguageInput")
    def generative_output_language_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "generativeOutputLanguageInput"))

    @builtins.property
    @jsii.member(jsii_name="identifyMultipleLanguagesInput")
    def identify_multiple_languages_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "identifyMultipleLanguagesInput"))

    @builtins.property
    @jsii.member(jsii_name="inputLanguagesInput")
    def input_languages_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "inputLanguagesInput"))

    @builtins.property
    @jsii.member(jsii_name="generativeOutputLanguage")
    def generative_output_language(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "generativeOutputLanguage"))

    @generative_output_language.setter
    def generative_output_language(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__835b9331fd4610364a6220eb76cafe7c05e586b7b010f82ac467547f73c998a3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "generativeOutputLanguage", value)

    @builtins.property
    @jsii.member(jsii_name="identifyMultipleLanguages")
    def identify_multiple_languages(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "identifyMultipleLanguages"))

    @identify_multiple_languages.setter
    def identify_multiple_languages(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2fe9873fef315bf013f0c81ccf0637f3ea6813e4cd266e16e046987ca1523245)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "identifyMultipleLanguages", value)

    @builtins.property
    @jsii.member(jsii_name="inputLanguages")
    def input_languages(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "inputLanguages"))

    @input_languages.setter
    def input_languages(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5452301e4dcf1ea0adec255dc23301c4b7914f7837dad6136f0054f4df011a08)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "inputLanguages", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__20c8ca0fd9fbd4f7c79a1da63e01711ae76946e053e0c913befca7b5beb34524)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationAudioList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioList",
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
            type_hints = cached_type_hints(_typecheckingstub__5b4c9ab0cf6bf8f35e7dcc06319a0ef7ed02560bcceb896ee30c86890c8ffd55)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ce4a62973ee195e38b0ead31943daf018ff155dcd2dd3af6357c2621eec07295)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudio"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudio"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudio"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__012440a19570640b5b97d8c5ad49a9e4b59f787a06d74f7a32201f86ccac45b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9c5eef0f878b374c0ff92f22815f20912fd9bb3128bd94f1489efeae53129e63)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingList",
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
            type_hints = cached_type_hints(_typecheckingstub__3e8e015864599917005d08f695875dfcd37a3d657bdde0015b05c67159993949)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aaacf5dc895b1a5b3206d3bd7e7eaeeb94e51bf372e7bf6fba4f2d40bae2b452)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c722ec1303790b90959e59aee5151602a2b55b0dee0562b25fff260d4c7c599)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__67a6c4c4c03eebc7f8e338089bacd05bb6bf8a3ba3e7b1d2bf395cbd1dcc22ef)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__822cae31c63710478a3f1fd41f15f0110a155bec5b796680282ff5c4a7cdbc68)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__adcf12f1bb63fa848876a02e0b847bda730e5246b9e9222ac31c64fd7e51afe7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationAudioOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__9c5ed6506117497142565fcbcfc19061afeba53f47f6f632d90cb42098a432fe)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putLanguageConfiguration")
    def put_language_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1e58d37a1d07ac0f049a995db06f54c9260afd7af6e35c9de2efef6de7d74c58)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLanguageConfiguration", [value]))

    @jsii.member(jsii_name="putModalityProcessing")
    def put_modality_processing(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bc6754a0885a3892975362011c27adee3f017ee8c93ecaec73c4909aa480b045)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putModalityProcessing", [value]))

    @jsii.member(jsii_name="putSensitiveDataConfiguration")
    def put_sensitive_data_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f0f65e0cb9f11b9a9f80a316431304512fe8c9bd3148e514acc85e47a8981d86)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSensitiveDataConfiguration", [value]))

    @jsii.member(jsii_name="resetLanguageConfiguration")
    def reset_language_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLanguageConfiguration", []))

    @jsii.member(jsii_name="resetModalityProcessing")
    def reset_modality_processing(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModalityProcessing", []))

    @jsii.member(jsii_name="resetSensitiveDataConfiguration")
    def reset_sensitive_data_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSensitiveDataConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="languageConfiguration")
    def language_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationList", jsii.get(self, "languageConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessing")
    def modality_processing(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingList", jsii.get(self, "modalityProcessing"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfiguration")
    def sensitive_data_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationList", jsii.get(self, "sensitiveDataConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="languageConfigurationInput")
    def language_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration"]]], jsii.get(self, "languageConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessingInput")
    def modality_processing_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing"]]], jsii.get(self, "modalityProcessingInput"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfigurationInput")
    def sensitive_data_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]], jsii.get(self, "sensitiveDataConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudio"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudio"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudio"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e198558fb37212d075b033b5c4c14fefbf699c99bbe57aef8173b9cfa09589ff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "detection_mode": "detectionMode",
        "detection_scope": "detectionScope",
        "pii_entities_configuration": "piiEntitiesConfiguration",
    },
)
class BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration:
    def __init__(
        self,
        *,
        detection_mode: builtins.str,
        detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
        pii_entities_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param detection_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.
        :param detection_scope: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.
        :param pii_entities_configuration: pii_entities_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2f0e3557ae2e515b1b282b4b072d039b9597a4d92c19f68202d001be0e92f610)
            check_type(argname="argument detection_mode", value=detection_mode, expected_type=type_hints["detection_mode"])
            check_type(argname="argument detection_scope", value=detection_scope, expected_type=type_hints["detection_scope"])
            check_type(argname="argument pii_entities_configuration", value=pii_entities_configuration, expected_type=type_hints["pii_entities_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "detection_mode": detection_mode,
        }
        if detection_scope is not None:
            self._values["detection_scope"] = detection_scope
        if pii_entities_configuration is not None:
            self._values["pii_entities_configuration"] = pii_entities_configuration

    @builtins.property
    def detection_mode(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.'''
        result = self._values.get("detection_mode")
        assert result is not None, "Required property 'detection_mode' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def detection_scope(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.'''
        result = self._values.get("detection_scope")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def pii_entities_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        '''pii_entities_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        result = self._values.get("pii_entities_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__823ce96ec104f87fcc75051a0491c20c627ad638bb53ebd429b08cac0090c8aa)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ed950c416324879adb0b8f8958041cead3959ea895af4c591159c13adfd713cd)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__35dbf84294ba750532c07e0bf71ade1d0f633d0670cfbf11bff418a5d0fe28cd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__ddbe26f8003aa21523af42783ec5460fe2fd30dee40a663ca66661706144c671)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putPiiEntitiesConfiguration")
    def put_pii_entities_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__03367225a70150062e48cd9fe6bc3e104620eeb1f75ef4549fa08f2490fe402b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPiiEntitiesConfiguration", [value]))

    @jsii.member(jsii_name="resetDetectionScope")
    def reset_detection_scope(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDetectionScope", []))

    @jsii.member(jsii_name="resetPiiEntitiesConfiguration")
    def reset_pii_entities_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntitiesConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfiguration")
    def pii_entities_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationList", jsii.get(self, "piiEntitiesConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="detectionModeInput")
    def detection_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "detectionModeInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionScopeInput")
    def detection_scope_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "detectionScopeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfigurationInput")
    def pii_entities_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "piiEntitiesConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionMode")
    def detection_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "detectionMode"))

    @detection_mode.setter
    def detection_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3caccdfad2c0266398db62c0c0fb533ddf7cbd71ffe52617e774fb43996ec00e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionMode", value)

    @builtins.property
    @jsii.member(jsii_name="detectionScope")
    def detection_scope(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "detectionScope"))

    @detection_scope.setter
    def detection_scope(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d4be984f45d705ac638dd0a1c0c934c7bdac0336d911c36733ee2221e08a25a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionScope", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d3a85fc5bb748af3dfb170ee6a87c51c21356378385f350c5445f7aa82ea30f4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "pii_entity_types": "piiEntityTypes",
        "redaction_mask_mode": "redactionMaskMode",
    },
)
class BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration:
    def __init__(
        self,
        *,
        pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
        redaction_mask_mode: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param pii_entity_types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.
        :param redaction_mask_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0ccdcd44df54a536c83b042227f34f48d1cd3e7391728c454c677f40c5c08df7)
            check_type(argname="argument pii_entity_types", value=pii_entity_types, expected_type=type_hints["pii_entity_types"])
            check_type(argname="argument redaction_mask_mode", value=redaction_mask_mode, expected_type=type_hints["redaction_mask_mode"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if pii_entity_types is not None:
            self._values["pii_entity_types"] = pii_entity_types
        if redaction_mask_mode is not None:
            self._values["redaction_mask_mode"] = redaction_mask_mode

    @builtins.property
    def pii_entity_types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.'''
        result = self._values.get("pii_entity_types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def redaction_mask_mode(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.'''
        result = self._values.get("redaction_mask_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__ef50e5c4848c1388dde20f2e00eb10847eaf0d893fcb3198e072aa82d92c7f92)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b155861cebb1161d5801b97bd8eac9ac423a2490ee918020b65e6220158c833)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__35d7e7b5e3e2df1229030556b8bd0698554468c1cc05c76fe1a24a38ca4c8da7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5a447290ced1ed6449fe41776c7598debc6387c758ace19179d489697d4f7187)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetPiiEntityTypes")
    def reset_pii_entity_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntityTypes", []))

    @jsii.member(jsii_name="resetRedactionMaskMode")
    def reset_redaction_mask_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRedactionMaskMode", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypesInput")
    def pii_entity_types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "piiEntityTypesInput"))

    @builtins.property
    @jsii.member(jsii_name="redactionMaskModeInput")
    def redaction_mask_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "redactionMaskModeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypes")
    def pii_entity_types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "piiEntityTypes"))

    @pii_entity_types.setter
    def pii_entity_types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b35836817be4efec0fc25a480367bd7a1c2170ef012cbd69e5f5afaa3d6eeebb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "piiEntityTypes", value)

    @builtins.property
    @jsii.member(jsii_name="redactionMaskMode")
    def redaction_mask_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "redactionMaskMode"))

    @redaction_mask_mode.setter
    def redaction_mask_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bedb56f4479f688bab87f97653ae14cb6e7f7526e1068ae449a91dcaa1e2757b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "redactionMaskMode", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__77c5fa8ec29b62f1e182936f84c176a73745fcf3e200291d5b0061411457d17f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocument",
    jsii_struct_bases=[],
    name_mapping={
        "modality_processing": "modalityProcessing",
        "sensitive_data_configuration": "sensitiveDataConfiguration",
        "splitter": "splitter",
    },
)
class BedrockdataautomationProjectOverrideConfigurationDocument:
    def __init__(
        self,
        *,
        modality_processing: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing", typing.Dict[builtins.str, typing.Any]]]]] = None,
        sensitive_data_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        splitter: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param modality_processing: modality_processing block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        :param sensitive_data_configuration: sensitive_data_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        :param splitter: splitter block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#splitter BedrockdataautomationProject#splitter}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cabe691299fcb16286ce5fcd1fc976f280a3e51771b6e2237c46a65d68412b00)
            check_type(argname="argument modality_processing", value=modality_processing, expected_type=type_hints["modality_processing"])
            check_type(argname="argument sensitive_data_configuration", value=sensitive_data_configuration, expected_type=type_hints["sensitive_data_configuration"])
            check_type(argname="argument splitter", value=splitter, expected_type=type_hints["splitter"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if modality_processing is not None:
            self._values["modality_processing"] = modality_processing
        if sensitive_data_configuration is not None:
            self._values["sensitive_data_configuration"] = sensitive_data_configuration
        if splitter is not None:
            self._values["splitter"] = splitter

    @builtins.property
    def modality_processing(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]]:
        '''modality_processing block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        '''
        result = self._values.get("modality_processing")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]], result)

    @builtins.property
    def sensitive_data_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]]:
        '''sensitive_data_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        '''
        result = self._values.get("sensitive_data_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]], result)

    @builtins.property
    def splitter(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]]:
        '''splitter block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#splitter BedrockdataautomationProject#splitter}
        '''
        result = self._values.get("splitter")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationDocument(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationDocumentList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentList",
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
            type_hints = cached_type_hints(_typecheckingstub__acab666a97f2d71a67d68576dadda0d2a87ffb5ee2b875b59d7e00fca91fe482)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5e3990cb66bc64e366c869ce0a823bb612b1a10538204ba9a41ba99664e274ff)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocument"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocument"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocument"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__63835547ce3952c205cc689120864769969a086c0acffb8d42bb608ae8fce603)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aef508f51d06bd6bff8f3c61a83ae151ec85c5e4c3455ef1b12631a74fc424ae)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingList",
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
            type_hints = cached_type_hints(_typecheckingstub__b3bbc8ea7f1aa71b923ea3cfe8e7d157d65bb343c9e677dee09887c7d30913c5)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1103b3e23e714c8e2d6c46a74759813272e4f455ceff5fb75a6e71e5ea2f7159)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__48289f9ead2f6134732431c6b59ab6cd3b971cf2f0fd77b64f49abd0046b88af)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4272830e656384cf1c931e4cefbb8f4a7d6f5dd270296c19e116195c542b5ae4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__090cc64b49f64788b95493d31d650b638dfb8321529e379b660ba243e60d3167)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6e9d15d1563722d8c66a209f1fec0d311d065e6890c0a0c6ebf751cb1c02a1ad)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationDocumentOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__ab3ce9ecf3cb6ff460b97f0580578c7fe837718a5a394170a75e137179535a07)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putModalityProcessing")
    def put_modality_processing(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4cf9d9a1cbc6da85059d053d007333c36b38917fc99fb4a0a5c09a0775ca167a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putModalityProcessing", [value]))

    @jsii.member(jsii_name="putSensitiveDataConfiguration")
    def put_sensitive_data_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5ece12a1efb4a75aed37ef032ed18d062ee4dc2abfea30afd8ce558a84686d55)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSensitiveDataConfiguration", [value]))

    @jsii.member(jsii_name="putSplitter")
    def put_splitter(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e56ffeafedda05e7579077441dc19094a107027dc02c05f8e014d1f6fc23958d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSplitter", [value]))

    @jsii.member(jsii_name="resetModalityProcessing")
    def reset_modality_processing(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModalityProcessing", []))

    @jsii.member(jsii_name="resetSensitiveDataConfiguration")
    def reset_sensitive_data_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSensitiveDataConfiguration", []))

    @jsii.member(jsii_name="resetSplitter")
    def reset_splitter(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSplitter", []))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessing")
    def modality_processing(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingList", jsii.get(self, "modalityProcessing"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfiguration")
    def sensitive_data_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationList", jsii.get(self, "sensitiveDataConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="splitter")
    def splitter(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentSplitterList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentSplitterList", jsii.get(self, "splitter"))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessingInput")
    def modality_processing_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing"]]], jsii.get(self, "modalityProcessingInput"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfigurationInput")
    def sensitive_data_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]], jsii.get(self, "sensitiveDataConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="splitterInput")
    def splitter_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]], jsii.get(self, "splitterInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocument"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocument"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocument"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e8837684f16f347f726f5ddc01b1034f81caec5384bae5eeb3ee12b37d1eaea6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "detection_mode": "detectionMode",
        "detection_scope": "detectionScope",
        "pii_entities_configuration": "piiEntitiesConfiguration",
    },
)
class BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration:
    def __init__(
        self,
        *,
        detection_mode: builtins.str,
        detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
        pii_entities_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param detection_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.
        :param detection_scope: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.
        :param pii_entities_configuration: pii_entities_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dbf4877dfbb78841e9645f203b2c19509378cd5740b6da5c72efde7deb8de319)
            check_type(argname="argument detection_mode", value=detection_mode, expected_type=type_hints["detection_mode"])
            check_type(argname="argument detection_scope", value=detection_scope, expected_type=type_hints["detection_scope"])
            check_type(argname="argument pii_entities_configuration", value=pii_entities_configuration, expected_type=type_hints["pii_entities_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "detection_mode": detection_mode,
        }
        if detection_scope is not None:
            self._values["detection_scope"] = detection_scope
        if pii_entities_configuration is not None:
            self._values["pii_entities_configuration"] = pii_entities_configuration

    @builtins.property
    def detection_mode(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.'''
        result = self._values.get("detection_mode")
        assert result is not None, "Required property 'detection_mode' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def detection_scope(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.'''
        result = self._values.get("detection_scope")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def pii_entities_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        '''pii_entities_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        result = self._values.get("pii_entities_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__d21ddb64ca194bf69b1d7cb327d8639f56b7f629c4878c4c04f8a33429a2876d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a54480fa396dd178eadb4ff521a28acd6a0eb144523527fc058aeea681b7f04a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2087ff441afc389cb226e10896fa09b8a46bd332ac8a5a6e77378de458872982)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f7e9d9f8cf7e7dfdac5ff724e693d093c8937f2568e08c02bf46780cb9d40a68)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putPiiEntitiesConfiguration")
    def put_pii_entities_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d1a8acda6766541f4f5fa2ffbd19dd98baf5b67614bedc4983cee20a88738890)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPiiEntitiesConfiguration", [value]))

    @jsii.member(jsii_name="resetDetectionScope")
    def reset_detection_scope(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDetectionScope", []))

    @jsii.member(jsii_name="resetPiiEntitiesConfiguration")
    def reset_pii_entities_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntitiesConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfiguration")
    def pii_entities_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationList", jsii.get(self, "piiEntitiesConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="detectionModeInput")
    def detection_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "detectionModeInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionScopeInput")
    def detection_scope_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "detectionScopeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfigurationInput")
    def pii_entities_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "piiEntitiesConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionMode")
    def detection_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "detectionMode"))

    @detection_mode.setter
    def detection_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f442b86d1fa6f8d942e9a37e546f52d93b12fad75f16ddc9cc0f347dd1523e72)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionMode", value)

    @builtins.property
    @jsii.member(jsii_name="detectionScope")
    def detection_scope(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "detectionScope"))

    @detection_scope.setter
    def detection_scope(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a13a4efc15baf3fad464d093e17fd35d7b8b42ae07e94a57e9611f82e2cd0937)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionScope", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17386b83ccf8c9a7f602d153aedbde13a468a6cb206edb2659a7716211bd2c14)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "pii_entity_types": "piiEntityTypes",
        "redaction_mask_mode": "redactionMaskMode",
    },
)
class BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration:
    def __init__(
        self,
        *,
        pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
        redaction_mask_mode: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param pii_entity_types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.
        :param redaction_mask_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3a102c737e91c343f5aed22f4217184aac3fe8edb233aed5fb59d99f3e410ff4)
            check_type(argname="argument pii_entity_types", value=pii_entity_types, expected_type=type_hints["pii_entity_types"])
            check_type(argname="argument redaction_mask_mode", value=redaction_mask_mode, expected_type=type_hints["redaction_mask_mode"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if pii_entity_types is not None:
            self._values["pii_entity_types"] = pii_entity_types
        if redaction_mask_mode is not None:
            self._values["redaction_mask_mode"] = redaction_mask_mode

    @builtins.property
    def pii_entity_types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.'''
        result = self._values.get("pii_entity_types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def redaction_mask_mode(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.'''
        result = self._values.get("redaction_mask_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__f1388fe7afb7ff3034f14fb3fb173fd52dce438f408cbf3e5e98b60bca176573)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6b7a98d5ea0bf30d39ecdfda78f368acc8676f5aa572c4ecc3d908ebc4583009)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a939d30a2b65cc2b4779956e974f39c551635f43e3b74888c0ced198d71095b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5c440a9182ad292065cf9086e4203d5872eb2af1847c2fb5e70ac8a617f75a4d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetPiiEntityTypes")
    def reset_pii_entity_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntityTypes", []))

    @jsii.member(jsii_name="resetRedactionMaskMode")
    def reset_redaction_mask_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRedactionMaskMode", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypesInput")
    def pii_entity_types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "piiEntityTypesInput"))

    @builtins.property
    @jsii.member(jsii_name="redactionMaskModeInput")
    def redaction_mask_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "redactionMaskModeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypes")
    def pii_entity_types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "piiEntityTypes"))

    @pii_entity_types.setter
    def pii_entity_types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e284d8c584aff9c7334edb0f0e44f5c011dfbe6d4fb763677a10b4512c8d70e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "piiEntityTypes", value)

    @builtins.property
    @jsii.member(jsii_name="redactionMaskMode")
    def redaction_mask_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "redactionMaskMode"))

    @redaction_mask_mode.setter
    def redaction_mask_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__92d2cd307251ba75855e42fe933fb0063c81806202974ba9acff77f3c6be3e1f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "redactionMaskMode", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__324bae7e5d64f94ea743f6cef17dd693a1b0e4890af5557bfface858a63a75b7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSplitter",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectOverrideConfigurationDocumentSplitter:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4ef15b6f34fe33148c4028243f7a09cbb3d7f5b3726045cb81f54d3653b1ae91)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationDocumentSplitter(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationDocumentSplitterList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSplitterList",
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
            type_hints = cached_type_hints(_typecheckingstub__0c526da6fcad1c872a00503e6c96f52f6615e144cd999eb86bbd12522b1d614e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentSplitterOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__67e43825d51ecb8d7e2f4be8101794da33783c0982201456305d63f0fe5f557a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentSplitterOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f9714fb30d200bb1c4bf3c70efc6de079c58a6406b4fe2f1ae13b8b2e7acb938)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationDocumentSplitterOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationDocumentSplitterOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__bc3cf3ef21e314e2453bb114d9689401c18961d67ba372bccf00c94fe27ab906)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__60342ec22ecdc5f54fbe083752a1b0aeaf0bb6d3387da76ac5dff89edfabe99b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationDocumentSplitter"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__253128cc5bb39c8ace4119a4e1dcfc5fdae71c74f51359b17f91757d50e59a71)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImage",
    jsii_struct_bases=[],
    name_mapping={
        "modality_processing": "modalityProcessing",
        "sensitive_data_configuration": "sensitiveDataConfiguration",
    },
)
class BedrockdataautomationProjectOverrideConfigurationImage:
    def __init__(
        self,
        *,
        modality_processing: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing", typing.Dict[builtins.str, typing.Any]]]]] = None,
        sensitive_data_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param modality_processing: modality_processing block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        :param sensitive_data_configuration: sensitive_data_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b17d043c7d72a81c15e3e5244989a7b8376b109c44ce067342b614a32109f439)
            check_type(argname="argument modality_processing", value=modality_processing, expected_type=type_hints["modality_processing"])
            check_type(argname="argument sensitive_data_configuration", value=sensitive_data_configuration, expected_type=type_hints["sensitive_data_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if modality_processing is not None:
            self._values["modality_processing"] = modality_processing
        if sensitive_data_configuration is not None:
            self._values["sensitive_data_configuration"] = sensitive_data_configuration

    @builtins.property
    def modality_processing(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]]:
        '''modality_processing block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        '''
        result = self._values.get("modality_processing")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]], result)

    @builtins.property
    def sensitive_data_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]]:
        '''sensitive_data_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        '''
        result = self._values.get("sensitive_data_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationImage(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationImageList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageList",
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
            type_hints = cached_type_hints(_typecheckingstub__f2a2144df010b6ae109fce6206f2c891b5adf728ec5db51f0587cb72074bc4b5)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationImageOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2a030b12fb71f01e9aab6084e55abb68f2159259afad2ecee08debdec0a6e1ed)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImage"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImage"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImage"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__728c61e3588741e273f55fb6c0500a271ee0c1e836881f092ded3b3ca0fc1b72)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__da1b18a4cfad86b852ca0318f7459b1b1809e49952adf665e965bc16edf5fb31)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingList",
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
            type_hints = cached_type_hints(_typecheckingstub__a70226b34ff04dc88aa77496f41dc9176990b7a05a1435897af638700241d5de)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b694ed1b5697f84149035c0c1ca1b353afe9c771d97226cd97b9eedad0b286cc)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b4d0e7d845065f9f71151a9f884db7f865e0ae9e8bf902d5a71c5357a04bd29e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__ba3bc035e9048054747a3c8f4744cc554c6351cb4386b79046f522afc99aec78)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11e69e8b59bd366b3ee723df0db68322585245d240a1fe777dbb642238b7f216)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__268bdd1167ead6c77e9e7baf0f0bdb20d25a3f3bde714fa31ceceae1e9fe97aa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationImageOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2a459f59acd77fd790ec0be8199d04537fb4947f779e48aedf1c1e9f8313659c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putModalityProcessing")
    def put_modality_processing(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b5bf98d688e5b474e4292ab5d26e6cbcd1e9a1608ddb17b08af88e053e2eba52)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putModalityProcessing", [value]))

    @jsii.member(jsii_name="putSensitiveDataConfiguration")
    def put_sensitive_data_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ae6a1a73064b310c51577ab64b641075fc4ceac6bd50b89026f8194df78ea327)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSensitiveDataConfiguration", [value]))

    @jsii.member(jsii_name="resetModalityProcessing")
    def reset_modality_processing(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModalityProcessing", []))

    @jsii.member(jsii_name="resetSensitiveDataConfiguration")
    def reset_sensitive_data_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSensitiveDataConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessing")
    def modality_processing(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingList", jsii.get(self, "modalityProcessing"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfiguration")
    def sensitive_data_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationList", jsii.get(self, "sensitiveDataConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessingInput")
    def modality_processing_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing"]]], jsii.get(self, "modalityProcessingInput"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfigurationInput")
    def sensitive_data_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]], jsii.get(self, "sensitiveDataConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImage"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImage"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImage"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d1b02dea41f1a874e91363f7c313e99a4d56a7d0f6ad9b66a1b30a62827f9a0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "detection_mode": "detectionMode",
        "detection_scope": "detectionScope",
        "pii_entities_configuration": "piiEntitiesConfiguration",
    },
)
class BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration:
    def __init__(
        self,
        *,
        detection_mode: builtins.str,
        detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
        pii_entities_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param detection_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.
        :param detection_scope: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.
        :param pii_entities_configuration: pii_entities_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1dcc95c12641a447ab6ce757d7962ebdb0a4497a519033306f9c0817e3422a77)
            check_type(argname="argument detection_mode", value=detection_mode, expected_type=type_hints["detection_mode"])
            check_type(argname="argument detection_scope", value=detection_scope, expected_type=type_hints["detection_scope"])
            check_type(argname="argument pii_entities_configuration", value=pii_entities_configuration, expected_type=type_hints["pii_entities_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "detection_mode": detection_mode,
        }
        if detection_scope is not None:
            self._values["detection_scope"] = detection_scope
        if pii_entities_configuration is not None:
            self._values["pii_entities_configuration"] = pii_entities_configuration

    @builtins.property
    def detection_mode(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.'''
        result = self._values.get("detection_mode")
        assert result is not None, "Required property 'detection_mode' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def detection_scope(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.'''
        result = self._values.get("detection_scope")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def pii_entities_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        '''pii_entities_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        result = self._values.get("pii_entities_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__4ed444a2650baa178509b5f3aef1b9597147a2539a52acc912f1ef3c24a887ea)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d5ac2e6c2d6a19f6d10e12373fa04527c52f4c694f056b06da76fc3d6fdd7e1)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6895e626c7b1318c4101c8368c93e088ee7308a583e698fd5fb4f777a265337e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e9c869dab92bdde9e7dab94e915499e3cbae7a50a1a951db37f35e313bdb1d21)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putPiiEntitiesConfiguration")
    def put_pii_entities_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bab8eed10a1b724633480fb0739cdbe1739eaa8b734e821849576d80b9e07055)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPiiEntitiesConfiguration", [value]))

    @jsii.member(jsii_name="resetDetectionScope")
    def reset_detection_scope(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDetectionScope", []))

    @jsii.member(jsii_name="resetPiiEntitiesConfiguration")
    def reset_pii_entities_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntitiesConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfiguration")
    def pii_entities_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationList", jsii.get(self, "piiEntitiesConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="detectionModeInput")
    def detection_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "detectionModeInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionScopeInput")
    def detection_scope_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "detectionScopeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfigurationInput")
    def pii_entities_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "piiEntitiesConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionMode")
    def detection_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "detectionMode"))

    @detection_mode.setter
    def detection_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__885b852932f49df505b6b6682ba86595bbb739d9616d25ecf014445c3c57fd4c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionMode", value)

    @builtins.property
    @jsii.member(jsii_name="detectionScope")
    def detection_scope(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "detectionScope"))

    @detection_scope.setter
    def detection_scope(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83fb4e1b4a7426e76b97335ece499820e2785daa3ec3975eec258bd713c9353f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionScope", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__65bc7882a5a94205fba8bb94e51ac5c1152a23b4baa2189932b809194d568ae4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "pii_entity_types": "piiEntityTypes",
        "redaction_mask_mode": "redactionMaskMode",
    },
)
class BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration:
    def __init__(
        self,
        *,
        pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
        redaction_mask_mode: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param pii_entity_types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.
        :param redaction_mask_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3923a1109a8061ade8846c82ab3719d3028af818821f2421b678ad5bc2fd8e74)
            check_type(argname="argument pii_entity_types", value=pii_entity_types, expected_type=type_hints["pii_entity_types"])
            check_type(argname="argument redaction_mask_mode", value=redaction_mask_mode, expected_type=type_hints["redaction_mask_mode"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if pii_entity_types is not None:
            self._values["pii_entity_types"] = pii_entity_types
        if redaction_mask_mode is not None:
            self._values["redaction_mask_mode"] = redaction_mask_mode

    @builtins.property
    def pii_entity_types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.'''
        result = self._values.get("pii_entity_types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def redaction_mask_mode(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.'''
        result = self._values.get("redaction_mask_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__f3e228f64c4f2551d2244c5346d2c011fb6984a052642d2b6a19c1e78a2e513f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__180f832c357443e1d12b9eed6cc01bd82a26286097c6bb78fe66c9aa456b1e9f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4fbefa2466a77ac1fb8c20001c0e9e20f9793b61efad6f10470ac49235f93ad1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__55fce593d510c6cbf5c6b1228f820a2bb81d11d1f8b8485d509c2b7d18a09287)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetPiiEntityTypes")
    def reset_pii_entity_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntityTypes", []))

    @jsii.member(jsii_name="resetRedactionMaskMode")
    def reset_redaction_mask_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRedactionMaskMode", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypesInput")
    def pii_entity_types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "piiEntityTypesInput"))

    @builtins.property
    @jsii.member(jsii_name="redactionMaskModeInput")
    def redaction_mask_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "redactionMaskModeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypes")
    def pii_entity_types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "piiEntityTypes"))

    @pii_entity_types.setter
    def pii_entity_types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e24ed40b62c1da5ec5936193720f7bcfa1dfbaf4092d0916a86878617787a5b8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "piiEntityTypes", value)

    @builtins.property
    @jsii.member(jsii_name="redactionMaskMode")
    def redaction_mask_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "redactionMaskMode"))

    @redaction_mask_mode.setter
    def redaction_mask_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d28b7ff8de82573efc80337e529b55d8f849186a4d8d0601c5f376b41ec9050d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "redactionMaskMode", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__80e597edf76409fc3f8cf388db62eaf96469be4f3135ca1a7e67da1e74c94447)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__1f10db31a7d1bcaee282d34b3994d175824a9e96a92f855d585269c223f899fc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d940c73a7afc2f10221574de96cdcf1111342c2befe9cb111a4801b1414961c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dbab19ca5c933eaddc6df0e091856e53b08e946aa40f488f80674d848750d030)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationModalityRouting",
    jsii_struct_bases=[],
    name_mapping={"jpeg": "jpeg", "mov": "mov", "mp4": "mp4", "png": "png"},
)
class BedrockdataautomationProjectOverrideConfigurationModalityRouting:
    def __init__(
        self,
        *,
        jpeg: typing.Optional[builtins.str] = None,
        mov: typing.Optional[builtins.str] = None,
        mp4: typing.Optional[builtins.str] = None,
        png: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param jpeg: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#jpeg BedrockdataautomationProject#jpeg}.
        :param mov: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#mov BedrockdataautomationProject#mov}.
        :param mp4: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#mp4 BedrockdataautomationProject#mp4}.
        :param png: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#png BedrockdataautomationProject#png}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ec492fae028e7a76f98be86dff602cb2b39cb4db98be82bf5cd2d2119d122db1)
            check_type(argname="argument jpeg", value=jpeg, expected_type=type_hints["jpeg"])
            check_type(argname="argument mov", value=mov, expected_type=type_hints["mov"])
            check_type(argname="argument mp4", value=mp4, expected_type=type_hints["mp4"])
            check_type(argname="argument png", value=png, expected_type=type_hints["png"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if jpeg is not None:
            self._values["jpeg"] = jpeg
        if mov is not None:
            self._values["mov"] = mov
        if mp4 is not None:
            self._values["mp4"] = mp4
        if png is not None:
            self._values["png"] = png

    @builtins.property
    def jpeg(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#jpeg BedrockdataautomationProject#jpeg}.'''
        result = self._values.get("jpeg")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def mov(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#mov BedrockdataautomationProject#mov}.'''
        result = self._values.get("mov")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def mp4(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#mp4 BedrockdataautomationProject#mp4}.'''
        result = self._values.get("mp4")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def png(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#png BedrockdataautomationProject#png}.'''
        result = self._values.get("png")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationModalityRouting(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationModalityRoutingList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationModalityRoutingList",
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
            type_hints = cached_type_hints(_typecheckingstub__edc772c70f605d24ba4e4065bd477eacba1d6938ddd5c664253ca7ec209f90b6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationModalityRoutingOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4108ae5eb718b914e4054126aececf249a67f97d9c94b67b6b0c3f1be4981049)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationModalityRoutingOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__818f50d3a9725f6e0a9af362e94015ba7aa295e404509fa5827db3aa4434d61f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationModalityRoutingOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationModalityRoutingOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__cb74a06c02955bf0ff14840d46d6fbabcaa206eefe1b3ef6e322b51a18c43eaf)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetJpeg")
    def reset_jpeg(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetJpeg", []))

    @jsii.member(jsii_name="resetMov")
    def reset_mov(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMov", []))

    @jsii.member(jsii_name="resetMp4")
    def reset_mp4(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMp4", []))

    @jsii.member(jsii_name="resetPng")
    def reset_png(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPng", []))

    @builtins.property
    @jsii.member(jsii_name="jpegInput")
    def jpeg_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "jpegInput"))

    @builtins.property
    @jsii.member(jsii_name="movInput")
    def mov_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "movInput"))

    @builtins.property
    @jsii.member(jsii_name="mp4Input")
    def mp4_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mp4Input"))

    @builtins.property
    @jsii.member(jsii_name="pngInput")
    def png_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "pngInput"))

    @builtins.property
    @jsii.member(jsii_name="jpeg")
    def jpeg(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "jpeg"))

    @jpeg.setter
    def jpeg(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c992ffc275bb862cdacfc52b90ad844a8931c7878dd29dbb77760099bcca152)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "jpeg", value)

    @builtins.property
    @jsii.member(jsii_name="mov")
    def mov(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mov"))

    @mov.setter
    def mov(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5fcdc6c26c43ff1be7d8d9984f71a10705be66f02ea4d8b59d13bd21907f361d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mov", value)

    @builtins.property
    @jsii.member(jsii_name="mp4")
    def mp4(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mp4"))

    @mp4.setter
    def mp4(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f8c7bc01f776afacae401404ec60a38d2c218798e0b505bd91a90b17c8f03e3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mp4", value)

    @builtins.property
    @jsii.member(jsii_name="png")
    def png(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "png"))

    @png.setter
    def png(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c2c4a0b3dbd8fc905897de1f6ff2c2b005c3c57310e9adbfd04efd39ab0d792)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "png", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationModalityRouting"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationModalityRouting"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3eb4161fd4eebc3d8d8b9858c548e32376de7243acb6e2dbc8deac0e061e2618)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c050a046e57af71efda124a9b22c79b6b25cb66feeec99a26e0d9ebd8656431b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAudio")
    def put_audio(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationAudio", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f28c2aabe336b16144fa60b0a040ddf1692804b3faabb4245e33973c66c24402)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAudio", [value]))

    @jsii.member(jsii_name="putDocument")
    def put_document(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationDocument", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a1146a51fc13147034b7d822bf67712ad26b6fcfb7ba79d918045e0a6410fb6e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDocument", [value]))

    @jsii.member(jsii_name="putImage")
    def put_image(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationImage", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__57878497b395c2794932469c43868390a4c4f09c565bc169c444beecb0883c83)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putImage", [value]))

    @jsii.member(jsii_name="putModalityRouting")
    def put_modality_routing(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationModalityRouting", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__60b42a57d80208bc03e1623a03eca1d0a45c8ab553799768e067a94bb4f57ea9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putModalityRouting", [value]))

    @jsii.member(jsii_name="putVideo")
    def put_video(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideo", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e468023c7ddc501ef41499bae1244eaed123d7e0a0e65991145fb4e5a7ae798d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVideo", [value]))

    @jsii.member(jsii_name="resetAudio")
    def reset_audio(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAudio", []))

    @jsii.member(jsii_name="resetDocument")
    def reset_document(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDocument", []))

    @jsii.member(jsii_name="resetImage")
    def reset_image(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetImage", []))

    @jsii.member(jsii_name="resetModalityRouting")
    def reset_modality_routing(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModalityRouting", []))

    @jsii.member(jsii_name="resetVideo")
    def reset_video(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVideo", []))

    @builtins.property
    @jsii.member(jsii_name="audio")
    def audio(self) -> "BedrockdataautomationProjectOverrideConfigurationAudioList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationAudioList", jsii.get(self, "audio"))

    @builtins.property
    @jsii.member(jsii_name="document")
    def document(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationDocumentList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationDocumentList", jsii.get(self, "document"))

    @builtins.property
    @jsii.member(jsii_name="image")
    def image(self) -> "BedrockdataautomationProjectOverrideConfigurationImageList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationImageList", jsii.get(self, "image"))

    @builtins.property
    @jsii.member(jsii_name="modalityRouting")
    def modality_routing(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationModalityRoutingList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationModalityRoutingList", jsii.get(self, "modalityRouting"))

    @builtins.property
    @jsii.member(jsii_name="video")
    def video(self) -> "BedrockdataautomationProjectOverrideConfigurationVideoList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoList", jsii.get(self, "video"))

    @builtins.property
    @jsii.member(jsii_name="audioInput")
    def audio_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudio"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationAudio"]]], jsii.get(self, "audioInput"))

    @builtins.property
    @jsii.member(jsii_name="documentInput")
    def document_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocument"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationDocument"]]], jsii.get(self, "documentInput"))

    @builtins.property
    @jsii.member(jsii_name="imageInput")
    def image_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImage"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationImage"]]], jsii.get(self, "imageInput"))

    @builtins.property
    @jsii.member(jsii_name="modalityRoutingInput")
    def modality_routing_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationModalityRouting"]]], jsii.get(self, "modalityRoutingInput"))

    @builtins.property
    @jsii.member(jsii_name="videoInput")
    def video_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideo"]]], jsii.get(self, "videoInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d8d6b9ce603b6a47f5cac0b73406bb2b6a0bbf3dea096ef57142bb3463ba9a2f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideo",
    jsii_struct_bases=[],
    name_mapping={
        "modality_processing": "modalityProcessing",
        "sensitive_data_configuration": "sensitiveDataConfiguration",
    },
)
class BedrockdataautomationProjectOverrideConfigurationVideo:
    def __init__(
        self,
        *,
        modality_processing: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing", typing.Dict[builtins.str, typing.Any]]]]] = None,
        sensitive_data_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param modality_processing: modality_processing block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        :param sensitive_data_configuration: sensitive_data_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4ed7dfbea6c6fb129bea3bd14230152c06ed931e02fdea2ff5af5977e6f6446f)
            check_type(argname="argument modality_processing", value=modality_processing, expected_type=type_hints["modality_processing"])
            check_type(argname="argument sensitive_data_configuration", value=sensitive_data_configuration, expected_type=type_hints["sensitive_data_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if modality_processing is not None:
            self._values["modality_processing"] = modality_processing
        if sensitive_data_configuration is not None:
            self._values["sensitive_data_configuration"] = sensitive_data_configuration

    @builtins.property
    def modality_processing(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]]:
        '''modality_processing block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#modality_processing BedrockdataautomationProject#modality_processing}
        '''
        result = self._values.get("modality_processing")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]], result)

    @builtins.property
    def sensitive_data_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]]:
        '''sensitive_data_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#sensitive_data_configuration BedrockdataautomationProject#sensitive_data_configuration}
        '''
        result = self._values.get("sensitive_data_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationVideo(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationVideoList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoList",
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
            type_hints = cached_type_hints(_typecheckingstub__5642ca92f8faeeac492eb7a77b8e79088e2a14c6d6019286e71e90838d7a099b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationVideoOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__391dca46f149f2330e012e68013b4eac47bc9914a799fd737796cf620718ab51)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideo"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideo"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1fb6ce9c4fe050c197d2e0bccfeb88dbd44982513b980b2d0d9de6370310669e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__34c312bb80d48261fe0ab56e3137a8f9ec1da475ccbd2d3c2baad20268242ce0)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingList",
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
            type_hints = cached_type_hints(_typecheckingstub__6d5a1e669142c81e527d7d2ff759c8a9ddacef6f37bc4b39154a0bce101fc21f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f7ccf2fc8f655c1c6cb6b234218aeb273b519f46f0a46f4a7bd5da271969bd41)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cd8af1d1ed406c0e3383bfc54bbe830a0fd4fc7c128406cc3dd3da4a85c535a6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__771fb3386264f676c65acf03e3490a2b1ab8535e3caf868a08174749022b4b65)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ea59dff83032a55b5ba21f094a71294965130e43f6727a8ff2d4cac04495368)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d6fee448e2d112bfaff30fddc83c3be33fc6e05c023fd14d5a719e9c44a77b3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationVideoOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__55c0e4f63eab4474ea630045d1a1bc0ae7d6fd0657dc69a50a027080ff4ed800)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putModalityProcessing")
    def put_modality_processing(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f98a9ddbd1d7c69cee446211ab2435faa1b9a50777796ae6d1b0dbbd68f0c836)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putModalityProcessing", [value]))

    @jsii.member(jsii_name="putSensitiveDataConfiguration")
    def put_sensitive_data_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a99b38cccbe264a8325c2ab5224ee28e06b78e37e324228f3f2838f939fc92c1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSensitiveDataConfiguration", [value]))

    @jsii.member(jsii_name="resetModalityProcessing")
    def reset_modality_processing(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModalityProcessing", []))

    @jsii.member(jsii_name="resetSensitiveDataConfiguration")
    def reset_sensitive_data_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSensitiveDataConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessing")
    def modality_processing(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingList", jsii.get(self, "modalityProcessing"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfiguration")
    def sensitive_data_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationList", jsii.get(self, "sensitiveDataConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="modalityProcessingInput")
    def modality_processing_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing"]]], jsii.get(self, "modalityProcessingInput"))

    @builtins.property
    @jsii.member(jsii_name="sensitiveDataConfigurationInput")
    def sensitive_data_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]], jsii.get(self, "sensitiveDataConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideo"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideo"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideo"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__22b021d28c254a5bbe4973c80b94cb11949fc057adf3cb77c1e0b8bccd326978)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "detection_mode": "detectionMode",
        "detection_scope": "detectionScope",
        "pii_entities_configuration": "piiEntitiesConfiguration",
    },
)
class BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration:
    def __init__(
        self,
        *,
        detection_mode: builtins.str,
        detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
        pii_entities_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param detection_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.
        :param detection_scope: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.
        :param pii_entities_configuration: pii_entities_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__90830e17aa4d7ede832a82f287a132e16e4bd93ec9e09683846662a4041ec357)
            check_type(argname="argument detection_mode", value=detection_mode, expected_type=type_hints["detection_mode"])
            check_type(argname="argument detection_scope", value=detection_scope, expected_type=type_hints["detection_scope"])
            check_type(argname="argument pii_entities_configuration", value=pii_entities_configuration, expected_type=type_hints["pii_entities_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "detection_mode": detection_mode,
        }
        if detection_scope is not None:
            self._values["detection_scope"] = detection_scope
        if pii_entities_configuration is not None:
            self._values["pii_entities_configuration"] = pii_entities_configuration

    @builtins.property
    def detection_mode(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_mode BedrockdataautomationProject#detection_mode}.'''
        result = self._values.get("detection_mode")
        assert result is not None, "Required property 'detection_mode' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def detection_scope(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#detection_scope BedrockdataautomationProject#detection_scope}.'''
        result = self._values.get("detection_scope")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def pii_entities_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        '''pii_entities_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entities_configuration BedrockdataautomationProject#pii_entities_configuration}
        '''
        result = self._values.get("pii_entities_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__f8e8fd10683ca11c1ffe6425248a9ffde77e76c3037b301ac92a068e0fdcf478)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d57de657fce4b833fe65cb359c8d60288cb4c1bb019909fd4c89daa093362ae)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1a0fa26293a02ed5b4e4b8d39b03ed0dd40834bfc6c27b388b1c32c014284e9b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__07b0f7ed62c380e677e88d026b72e577a223209e14ca811c21b5e2c27f814025)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putPiiEntitiesConfiguration")
    def put_pii_entities_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2b627701e9775c2fc456a8120365b1fff589709dc093b8bc33e77b6daaad0aa0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPiiEntitiesConfiguration", [value]))

    @jsii.member(jsii_name="resetDetectionScope")
    def reset_detection_scope(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDetectionScope", []))

    @jsii.member(jsii_name="resetPiiEntitiesConfiguration")
    def reset_pii_entities_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntitiesConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfiguration")
    def pii_entities_configuration(
        self,
    ) -> "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationList":
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationList", jsii.get(self, "piiEntitiesConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="detectionModeInput")
    def detection_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "detectionModeInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionScopeInput")
    def detection_scope_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "detectionScopeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntitiesConfigurationInput")
    def pii_entities_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "piiEntitiesConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="detectionMode")
    def detection_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "detectionMode"))

    @detection_mode.setter
    def detection_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f582ba2efd815d49a8098b4062d28757b1ed14f3d43fc688decb15e0b1c72e7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionMode", value)

    @builtins.property
    @jsii.member(jsii_name="detectionScope")
    def detection_scope(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "detectionScope"))

    @detection_scope.setter
    def detection_scope(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a0614c840551e6c94944ac4d6a1280d113fa57287d56e3593cd58a5d9117c027)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "detectionScope", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__54b60e56e1a63b97746eee07cc52339391872ed5fddcb92e0736ab839a7deca5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "pii_entity_types": "piiEntityTypes",
        "redaction_mask_mode": "redactionMaskMode",
    },
)
class BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration:
    def __init__(
        self,
        *,
        pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
        redaction_mask_mode: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param pii_entity_types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.
        :param redaction_mask_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__63ce000ed17d37ad8c41b1894aa5632a2cc2085abcf13309f7bc5d67765b3faf)
            check_type(argname="argument pii_entity_types", value=pii_entity_types, expected_type=type_hints["pii_entity_types"])
            check_type(argname="argument redaction_mask_mode", value=redaction_mask_mode, expected_type=type_hints["redaction_mask_mode"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if pii_entity_types is not None:
            self._values["pii_entity_types"] = pii_entity_types
        if redaction_mask_mode is not None:
            self._values["redaction_mask_mode"] = redaction_mask_mode

    @builtins.property
    def pii_entity_types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#pii_entity_types BedrockdataautomationProject#pii_entity_types}.'''
        result = self._values.get("pii_entity_types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def redaction_mask_mode(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#redaction_mask_mode BedrockdataautomationProject#redaction_mask_mode}.'''
        result = self._values.get("redaction_mask_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__cfebe0c37db8214e396b298bb12a701e97466735b20abe71c082b63daa3e59a4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7a940ef32168994c5023fb86620aab9b7025f5ecd1dfa7838f53976987933a99)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__91a6cbcb22503bc63ecffbc3e1360d5a7a53ff525abad3f70dc8e6abec7a6abf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__90c4d091771402a6e41e3bc6c8fc5105a4c139f745a49860e8f63afabde3b8cc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetPiiEntityTypes")
    def reset_pii_entity_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPiiEntityTypes", []))

    @jsii.member(jsii_name="resetRedactionMaskMode")
    def reset_redaction_mask_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRedactionMaskMode", []))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypesInput")
    def pii_entity_types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "piiEntityTypesInput"))

    @builtins.property
    @jsii.member(jsii_name="redactionMaskModeInput")
    def redaction_mask_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "redactionMaskModeInput"))

    @builtins.property
    @jsii.member(jsii_name="piiEntityTypes")
    def pii_entity_types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "piiEntityTypes"))

    @pii_entity_types.setter
    def pii_entity_types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e83023fbfe6c08bdd43c9cddeb60631d410f6da0cc47270d9f1878b94448676b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "piiEntityTypes", value)

    @builtins.property
    @jsii.member(jsii_name="redactionMaskMode")
    def redaction_mask_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "redactionMaskMode"))

    @redaction_mask_mode.setter
    def redaction_mask_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fd5d1c0d31a0143e72f10d6635917d61c4e48c8136ffaff3748f6e734580c6fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "redactionMaskMode", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__33d59c49d368f925d5d4a404ad87781a60eb3737fc668caf63dd0168215cad1b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "audio": "audio",
        "document": "document",
        "image": "image",
        "video": "video",
    },
)
class BedrockdataautomationProjectStandardOutputConfiguration:
    def __init__(
        self,
        *,
        audio: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudio", typing.Dict[builtins.str, typing.Any]]]]] = None,
        document: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocument", typing.Dict[builtins.str, typing.Any]]]]] = None,
        image: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImage", typing.Dict[builtins.str, typing.Any]]]]] = None,
        video: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideo", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param audio: audio block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#audio BedrockdataautomationProject#audio}
        :param document: document block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#document BedrockdataautomationProject#document}
        :param image: image block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#image BedrockdataautomationProject#image}
        :param video: video block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#video BedrockdataautomationProject#video}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__709c6f9ebd7b349b2ac217656dd5e590ad5263ab0479122032b1245488643538)
            check_type(argname="argument audio", value=audio, expected_type=type_hints["audio"])
            check_type(argname="argument document", value=document, expected_type=type_hints["document"])
            check_type(argname="argument image", value=image, expected_type=type_hints["image"])
            check_type(argname="argument video", value=video, expected_type=type_hints["video"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if audio is not None:
            self._values["audio"] = audio
        if document is not None:
            self._values["document"] = document
        if image is not None:
            self._values["image"] = image
        if video is not None:
            self._values["video"] = video

    @builtins.property
    def audio(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudio"]]]:
        '''audio block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#audio BedrockdataautomationProject#audio}
        '''
        result = self._values.get("audio")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudio"]]], result)

    @builtins.property
    def document(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocument"]]]:
        '''document block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#document BedrockdataautomationProject#document}
        '''
        result = self._values.get("document")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocument"]]], result)

    @builtins.property
    def image(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImage"]]]:
        '''image block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#image BedrockdataautomationProject#image}
        '''
        result = self._values.get("image")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImage"]]], result)

    @builtins.property
    def video(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideo"]]]:
        '''video block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#video BedrockdataautomationProject#video}
        '''
        result = self._values.get("video")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideo"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudio",
    jsii_struct_bases=[],
    name_mapping={"extraction": "extraction", "generative_field": "generativeField"},
)
class BedrockdataautomationProjectStandardOutputConfigurationAudio:
    def __init__(
        self,
        *,
        extraction: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction", typing.Dict[builtins.str, typing.Any]]]]] = None,
        generative_field: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param extraction: extraction block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        :param generative_field: generative_field block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6add771d958bc190529db40d01ef1863515e958b697867e2b9b50b3b6dbb6db1)
            check_type(argname="argument extraction", value=extraction, expected_type=type_hints["extraction"])
            check_type(argname="argument generative_field", value=generative_field, expected_type=type_hints["generative_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if extraction is not None:
            self._values["extraction"] = extraction
        if generative_field is not None:
            self._values["generative_field"] = generative_field

    @builtins.property
    def extraction(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]]:
        '''extraction block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        '''
        result = self._values.get("extraction")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]], result)

    @builtins.property
    def generative_field(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]]:
        '''generative_field block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        '''
        result = self._values.get("generative_field")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudio(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction",
    jsii_struct_bases=[],
    name_mapping={"category": "category"},
)
class BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction:
    def __init__(
        self,
        *,
        category: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param category: category block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#category BedrockdataautomationProject#category}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__596ef90db0be5a99382c52fc303a8cab8c99f4a061aa25fa285f5b6fdacce4db)
            check_type(argname="argument category", value=category, expected_type=type_hints["category"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if category is not None:
            self._values["category"] = category

    @builtins.property
    def category(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]]:
        '''category block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#category BedrockdataautomationProject#category}
        '''
        result = self._values.get("category")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory",
    jsii_struct_bases=[],
    name_mapping={
        "state": "state",
        "type_configuration": "typeConfiguration",
        "types": "types",
    },
)
class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory:
    def __init__(
        self,
        *,
        state: builtins.str,
        type_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        :param type_configuration: type_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#type_configuration BedrockdataautomationProject#type_configuration}
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3c9fd712dee23d7cb94fbaa809b45deabfbb488862b04c5f864ad4ce6e22650e)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
            check_type(argname="argument type_configuration", value=type_configuration, expected_type=type_hints["type_configuration"])
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }
        if type_configuration is not None:
            self._values["type_configuration"] = type_configuration
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def type_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]]:
        '''type_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#type_configuration BedrockdataautomationProject#type_configuration}
        '''
        result = self._values.get("type_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]], result)

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryList",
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
            type_hints = cached_type_hints(_typecheckingstub__a502eaa19e180351179fc6b5f261ac244cd8b89a27d161621c5aab2c6a694617)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__049c551821eb1d4ed7d1b21c47e90b8bda6fd52a2b58e0843f88df1220570641)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cbf02f56effbd54c3b6e751aab84cae72825b5e1660e82b89ea8808782a44f11)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1111bdcc848456abb39cf0c4522b1dd121d509ba5f9d34be3ef0c1b162be4486)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putTypeConfiguration")
    def put_type_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e2d95e561583d9c2bbcede910d5084aa94b84f51d8ff8a81c666f8d3ad4bb0c5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTypeConfiguration", [value]))

    @jsii.member(jsii_name="resetTypeConfiguration")
    def reset_type_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypeConfiguration", []))

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="typeConfiguration")
    def type_configuration(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationList", jsii.get(self, "typeConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="typeConfigurationInput")
    def type_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]], jsii.get(self, "typeConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__76e0aa02252362b8fda375b87a054c5ac88fffb4cda067cabb6ef4b4ce186fa3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__167d68a6ca6830b6796f738c8ce3fde9868965cca74396056564350c60b1ff24)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f0b63467b47cd7016b7d87a6440f8d1bc1232c34c72f10c86a271207b73b57c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration",
    jsii_struct_bases=[],
    name_mapping={"transcript": "transcript"},
)
class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration:
    def __init__(
        self,
        *,
        transcript: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param transcript: transcript block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#transcript BedrockdataautomationProject#transcript}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a2f387fc1d6b6bbd8f08d2fa215d292c317050291e147c0a0fbd20066925bf7b)
            check_type(argname="argument transcript", value=transcript, expected_type=type_hints["transcript"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if transcript is not None:
            self._values["transcript"] = transcript

    @builtins.property
    def transcript(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]]:
        '''transcript block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#transcript BedrockdataautomationProject#transcript}
        '''
        result = self._values.get("transcript")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__fb77b7f3104cc917791ea7bf3e5b7e924e849401292f7d87e0388ac464461429)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3e8b84c0d34a5462595c28da21ca4deb73b69153f4f89165fcf5a1e058ddb96a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0668672cad0779201432d387b194c18e8ab12b09278c822e71d848ea35fcfa63)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0dd97c9b74f12d52ab2cffe2b81a1b405cd130871919c9e4f296660ca12b54c3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putTranscript")
    def put_transcript(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__061794e824aeee20e4d355d995ff0c3d85fa314016dd9c57d53e16916cce5c2b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTranscript", [value]))

    @jsii.member(jsii_name="resetTranscript")
    def reset_transcript(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTranscript", []))

    @builtins.property
    @jsii.member(jsii_name="transcript")
    def transcript(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptList", jsii.get(self, "transcript"))

    @builtins.property
    @jsii.member(jsii_name="transcriptInput")
    def transcript_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]], jsii.get(self, "transcriptInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__88f7b5e56e6ba955c171c779b183414f944aa4df74d3edceee155cf2bfc93bb9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript",
    jsii_struct_bases=[],
    name_mapping={
        "channel_labeling": "channelLabeling",
        "speaker_labeling": "speakerLabeling",
    },
)
class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript:
    def __init__(
        self,
        *,
        channel_labeling: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling", typing.Dict[builtins.str, typing.Any]]]]] = None,
        speaker_labeling: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param channel_labeling: channel_labeling block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#channel_labeling BedrockdataautomationProject#channel_labeling}
        :param speaker_labeling: speaker_labeling block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#speaker_labeling BedrockdataautomationProject#speaker_labeling}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3e9345bf00e65cff6616e9f5388ba5a3fb46d3618d1c9f2fbfb58806131a651f)
            check_type(argname="argument channel_labeling", value=channel_labeling, expected_type=type_hints["channel_labeling"])
            check_type(argname="argument speaker_labeling", value=speaker_labeling, expected_type=type_hints["speaker_labeling"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if channel_labeling is not None:
            self._values["channel_labeling"] = channel_labeling
        if speaker_labeling is not None:
            self._values["speaker_labeling"] = speaker_labeling

    @builtins.property
    def channel_labeling(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]]:
        '''channel_labeling block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#channel_labeling BedrockdataautomationProject#channel_labeling}
        '''
        result = self._values.get("channel_labeling")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]], result)

    @builtins.property
    def speaker_labeling(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]]:
        '''speaker_labeling block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#speaker_labeling BedrockdataautomationProject#speaker_labeling}
        '''
        result = self._values.get("speaker_labeling")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1acd55fb5bb2b2f7011ac13c35582799ccb73a5cc7c78728198e08edeece03a4)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingList",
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
            type_hints = cached_type_hints(_typecheckingstub__73875b6d007bd5bd6556b4c88648e6ddaf4b64c3ae9532315dd92078ed9e0bc6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__adadd6f4207c759d4f1e8ec95b116e08b2072481013cbf84fc6d54d622ed3821)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3c920918c7b94f2e402e106597206cdcdad28490024ba3c33079da9af77c92ca)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5c40e27d1b5410ce51761ab45f37ea4fe0000acbb97a406c064120d1e88fe176)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__de9b1cb584adce108a5c6f3f920687a8776402bc07deb2a3198d7cb2673d6c52)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a75cb80fdf5847ebf965ab565d6ce3ce03c9d6f13070e6ef8e8a6b04c6551cfb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptList",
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
            type_hints = cached_type_hints(_typecheckingstub__344fec78da4e9e177565b0276b6df3202aa31862e50cc6f807b622e73dfafda6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2c45e2167533141e348948fe7b7ece6bdcf42bc6d81fd66ae34e3aa7aa0e9a43)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8fe6efb44c721ed2d668730d4675dda94961a4857942f3abddb10455d9687fb0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__3de7f0ba4558a4d859ef3c57bed8f4d3d256cdbb80d3f4d90cf289cf6c3deb43)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putChannelLabeling")
    def put_channel_labeling(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0aa4a19d9f6e25301110193e2f33091a7eca6522058b4409474b6eae3b4cfdfc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putChannelLabeling", [value]))

    @jsii.member(jsii_name="putSpeakerLabeling")
    def put_speaker_labeling(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5fff2734e759775e2e8804e49717d8f93b9c6a1e2093fffe0e8a4becca3ce21c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSpeakerLabeling", [value]))

    @jsii.member(jsii_name="resetChannelLabeling")
    def reset_channel_labeling(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetChannelLabeling", []))

    @jsii.member(jsii_name="resetSpeakerLabeling")
    def reset_speaker_labeling(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSpeakerLabeling", []))

    @builtins.property
    @jsii.member(jsii_name="channelLabeling")
    def channel_labeling(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingList", jsii.get(self, "channelLabeling"))

    @builtins.property
    @jsii.member(jsii_name="speakerLabeling")
    def speaker_labeling(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingList", jsii.get(self, "speakerLabeling"))

    @builtins.property
    @jsii.member(jsii_name="channelLabelingInput")
    def channel_labeling_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling"]]], jsii.get(self, "channelLabelingInput"))

    @builtins.property
    @jsii.member(jsii_name="speakerLabelingInput")
    def speaker_labeling_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]], jsii.get(self, "speakerLabelingInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9aa675cabbe127d6df39f098f043f00df4bbb310cc8102c8c8b6133e255bec23)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b39b98894910af085441dfe045596adc25552855806ada54fdc0508127bc632e)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingList",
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
            type_hints = cached_type_hints(_typecheckingstub__3e92731474dabbefc625e29d8f2160c7a9b92b6a37f2b40d932cce7b08e76861)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__58127352e4e13ef455f73aad1a2fe9ce16a68704b21731ff29a38a394a6cf3ec)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d27fe73dd6f483dc4ca1877a451e51a643708cd62c42fc26498ded2f7352e014)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__60bd635208c4c07034db8d99ace5d53159d46518d56a2f1ba4c9cadd6267d77d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6c9b4a90a72efe32fd25071f4e9d80c5ff1074e340d533fea8a0f3d1f1c37d12)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dae263fcbd93a97208aece4eb28e6d2ba7322e669a5b278655d39b62b284a12e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionList",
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
            type_hints = cached_type_hints(_typecheckingstub__022398312d61b4eeafe0d1ff7e6dd86a013d53ad4e79f0ed1e0c24c8d1b8a012)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3148f86a461bfa55663b42e3db5eb4d134a03ab8ed20e0e6c938d5bf0971c67d)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__df7b79fb10590124960d25a2b4b10ebcb4f59b5b4bc132eb3287aed9b90d06ee)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__46437ccdef509114580feaaa987e739e27ec36300683157d683b48beff63010c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCategory")
    def put_category(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__903f536528ec7435ad56b8bacf36dff6fbdd81eca5dd19118c4c216b1f7f79c0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCategory", [value]))

    @jsii.member(jsii_name="resetCategory")
    def reset_category(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCategory", []))

    @builtins.property
    @jsii.member(jsii_name="category")
    def category(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryList", jsii.get(self, "category"))

    @builtins.property
    @jsii.member(jsii_name="categoryInput")
    def category_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory"]]], jsii.get(self, "categoryInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d0deb80ad398054baa30376847cedfcd121656057a8e8143953dd8aff7e7a0f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField",
    jsii_struct_bases=[],
    name_mapping={"state": "state", "types": "types"},
)
class BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField:
    def __init__(
        self,
        *,
        state: builtins.str,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__993b0f31fa72a27f7b5c1cf5c1a8439bc129c9c2f6ab60c95142f64e01edd8bc)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldList",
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
            type_hints = cached_type_hints(_typecheckingstub__16aee04550bf870fe11c2e4e96d2dbb6f2361f0bf35ca7119c1340e0e4f4b92f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4030e1a5152e20b5208d44c668f3dc4d8c4ba4d9757ef21d3b913adebf8c000f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3dff4967da7f3c7a5975f061c0fe020bd6e301f59a2f5c5c63c28302ef7c1fd6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e4aa702dca64b375ccbe353d265403e78cd87b8a980c97c75ba85e2f39c634dc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__629f8fd927b6f33b09f039d05dae8c85381441bec8886760b5d407973aaec0a6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2148b213395a05a28625564286ee360829adf80b127cc52b9ec369773c1dbe2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d5582b34f98985670a5545a9e6b03af3f5b647549a0065627fe81ab983c6fca5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioList",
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
            type_hints = cached_type_hints(_typecheckingstub__baacee5e1d7ee93a3bb70a03ac0d5bc03b62ecc9ffbffedd2951c2c4fca8a94d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fb1199a6cba83fcedf643d9e1455a376a23d8546dc0051b2eae92ed0ff5ce2b2)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudio"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudio"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudio"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8741f43dc097a37756e43ac45a0327204806880c9c34dcebb3a956dfec2e316a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationAudioOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationAudioOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2fffb831b22ac1657875bb18c11e5bf9bcfc2924d9952be13221f9b8d1ba9845)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putExtraction")
    def put_extraction(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5b4f3f5c313f802d38260fc5be639ae0bf6c6f1f4b725122f28e0696169ea099)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putExtraction", [value]))

    @jsii.member(jsii_name="putGenerativeField")
    def put_generative_field(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__53115ced3a2df4734f9a3ad591d1b372695c10004038d707b780525092420876)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putGenerativeField", [value]))

    @jsii.member(jsii_name="resetExtraction")
    def reset_extraction(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExtraction", []))

    @jsii.member(jsii_name="resetGenerativeField")
    def reset_generative_field(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetGenerativeField", []))

    @builtins.property
    @jsii.member(jsii_name="extraction")
    def extraction(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionList", jsii.get(self, "extraction"))

    @builtins.property
    @jsii.member(jsii_name="generativeField")
    def generative_field(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldList", jsii.get(self, "generativeField"))

    @builtins.property
    @jsii.member(jsii_name="extractionInput")
    def extraction_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction"]]], jsii.get(self, "extractionInput"))

    @builtins.property
    @jsii.member(jsii_name="generativeFieldInput")
    def generative_field_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField"]]], jsii.get(self, "generativeFieldInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudio"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudio"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationAudio"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fecf98b8a4e34c2b1e1b0f57e142b9450174e96dba845d093e22b37ac3f22f0a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocument",
    jsii_struct_bases=[],
    name_mapping={
        "extraction": "extraction",
        "generative_field": "generativeField",
        "output_format": "outputFormat",
    },
)
class BedrockdataautomationProjectStandardOutputConfigurationDocument:
    def __init__(
        self,
        *,
        extraction: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction", typing.Dict[builtins.str, typing.Any]]]]] = None,
        generative_field: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField", typing.Dict[builtins.str, typing.Any]]]]] = None,
        output_format: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param extraction: extraction block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        :param generative_field: generative_field block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        :param output_format: output_format block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#output_format BedrockdataautomationProject#output_format}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d9e3876cbd94922f199a55eed7cf0acb499ff4ebacecc4408b4f6a1a99b45d7e)
            check_type(argname="argument extraction", value=extraction, expected_type=type_hints["extraction"])
            check_type(argname="argument generative_field", value=generative_field, expected_type=type_hints["generative_field"])
            check_type(argname="argument output_format", value=output_format, expected_type=type_hints["output_format"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if extraction is not None:
            self._values["extraction"] = extraction
        if generative_field is not None:
            self._values["generative_field"] = generative_field
        if output_format is not None:
            self._values["output_format"] = output_format

    @builtins.property
    def extraction(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]]:
        '''extraction block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        '''
        result = self._values.get("extraction")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]], result)

    @builtins.property
    def generative_field(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]]:
        '''generative_field block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        '''
        result = self._values.get("generative_field")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]], result)

    @builtins.property
    def output_format(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]]:
        '''output_format block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#output_format BedrockdataautomationProject#output_format}
        '''
        result = self._values.get("output_format")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocument(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction",
    jsii_struct_bases=[],
    name_mapping={"bounding_box": "boundingBox", "granularity": "granularity"},
)
class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction:
    def __init__(
        self,
        *,
        bounding_box: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox", typing.Dict[builtins.str, typing.Any]]]]] = None,
        granularity: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param bounding_box: bounding_box block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#bounding_box BedrockdataautomationProject#bounding_box}
        :param granularity: granularity block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#granularity BedrockdataautomationProject#granularity}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a2dc951362cb870e711a91fb498454f03baa492f3c557b23b093a4dec9c826df)
            check_type(argname="argument bounding_box", value=bounding_box, expected_type=type_hints["bounding_box"])
            check_type(argname="argument granularity", value=granularity, expected_type=type_hints["granularity"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if bounding_box is not None:
            self._values["bounding_box"] = bounding_box
        if granularity is not None:
            self._values["granularity"] = granularity

    @builtins.property
    def bounding_box(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]]:
        '''bounding_box block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#bounding_box BedrockdataautomationProject#bounding_box}
        '''
        result = self._values.get("bounding_box")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]], result)

    @builtins.property
    def granularity(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]]:
        '''granularity block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#granularity BedrockdataautomationProject#granularity}
        '''
        result = self._values.get("granularity")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__52f4cc0329b377abdd72f7d0e8e1c3db663fb3ea57f36922e030e9e38e09ce18)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxList",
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
            type_hints = cached_type_hints(_typecheckingstub__3463977e1a456f669ffc5bf36a41b503f3cae7b7ddd52be18bb1d33b5b56a032)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0ccdbbe9329a293ae538b4ee75a172a19f591b244b584639ed682cb36047c71d)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6ad4e54a542e9cdc18ade050e869aecdf60de098fcd8c3affca10be99923f24c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__db0abefb322068a2b9424570d7fe612c55b12339a4d6875d65a64e70333054eb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c787d2a693389a8200b155a64feaafd727360c38b621bf4b26f888c65275137e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c5e982e5add966ff1fb8f5d75b40c6434f6ba7c3ac8d459c6599f6620df35e8b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity",
    jsii_struct_bases=[],
    name_mapping={"types": "types"},
)
class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity:
    def __init__(
        self,
        *,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa6d3fde0dd793ec9fe0194795f767c55b437adf7dcce6ef26f44ae4bf18887b)
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityList",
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
            type_hints = cached_type_hints(_typecheckingstub__0926153a3edc6c9fe9b77282f07f14b6025bc78072e08813da67233fafc3a8a0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6e8d6c529d65d728475fffd8a9a603bd7d135d5e99483f8643999f71abcfc6fe)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26ac463a99b22b420ffb92704528bbbfd0f2565d4c770f810b8b8e77e9e9ff87)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__61b86f191e72bf82308d7da206696c51388faa97858c1cf54c2a1636b943d56a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b7359d85dba1ce49d609553f0612a21bbf789c8811d02a4a7bc22056fb2ef48a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e0d59515abba8c72eb34675ea9e3962f7ba2b5fb6d6db92c505a27c207d376ea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionList",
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
            type_hints = cached_type_hints(_typecheckingstub__065dfb68a39f2b2349b14a484e72cd6b38343d27805db55d9995b8c9937a81e8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7702bb3fc35b44936842f186e05c686a3fdb3f5cdea7272412bd231148971671)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d8a70befe3f1350194bcefba731309a29e32c1438ebb367ed8d5637f99ae0545)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__977c3b1d6ab80ef1f098e0189a17d309642580d324ebcd520153e43701b61b6b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putBoundingBox")
    def put_bounding_box(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2c4194ca6e5cab3cc55ee5597a279af74400fcf69c94109e4b33cee417594af4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBoundingBox", [value]))

    @jsii.member(jsii_name="putGranularity")
    def put_granularity(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__626bbbe9999282c222b97ffff7cbfb4f6f7cdffbb70bc588652498a1232767cd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putGranularity", [value]))

    @jsii.member(jsii_name="resetBoundingBox")
    def reset_bounding_box(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBoundingBox", []))

    @jsii.member(jsii_name="resetGranularity")
    def reset_granularity(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetGranularity", []))

    @builtins.property
    @jsii.member(jsii_name="boundingBox")
    def bounding_box(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxList", jsii.get(self, "boundingBox"))

    @builtins.property
    @jsii.member(jsii_name="granularity")
    def granularity(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityList", jsii.get(self, "granularity"))

    @builtins.property
    @jsii.member(jsii_name="boundingBoxInput")
    def bounding_box_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox"]]], jsii.get(self, "boundingBoxInput"))

    @builtins.property
    @jsii.member(jsii_name="granularityInput")
    def granularity_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity"]]], jsii.get(self, "granularityInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b0f5dd6bc0339cfbd646dfe2a55a4a629a25d71685c1cc855887fe61926af96)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02412c1d1c218d14a17379f45c57de32239c5e488bd9b5902f3a2cb6b3c905dd)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldList",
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
            type_hints = cached_type_hints(_typecheckingstub__640809615b997bae52646376ae9864223741ec5f19b10aaad2253e8d3c1bdfc7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__219f1bc0ff2a15386731405a8dc96255421dbeac410e051fb196c03aae30fc94)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__21fe60360ed781961551b4d80b3287a02cb992953d42cd69d5e465d72ebbc5fe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__36e7d60fc14b725aabd590cd01125ec785b7753901c30a959763473459cfda82)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a9c171483097e1206a433bbec0626cdb8485297d79c82ad1f840369ef9720003)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__24afade03b1a9b60a593ae7e7d3827ef78f8ec93499abac567ee7a223bd89c41)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentList",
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
            type_hints = cached_type_hints(_typecheckingstub__f50d7545c8b79e9199f91c0d0b7498165faf22a7ff2bff565a44b2e03e1ba6a6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6616895fcc95b347408b7d9e0026d29ce987afa85f423797f83ad5b929889d27)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocument"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocument"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocument"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3197856e0c01d4cece9e13db91225f2b7d08a84c5c42c1e3238c46d986f98001)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat",
    jsii_struct_bases=[],
    name_mapping={
        "additional_file_format": "additionalFileFormat",
        "text_format": "textFormat",
    },
)
class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat:
    def __init__(
        self,
        *,
        additional_file_format: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat", typing.Dict[builtins.str, typing.Any]]]]] = None,
        text_format: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param additional_file_format: additional_file_format block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#additional_file_format BedrockdataautomationProject#additional_file_format}
        :param text_format: text_format block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#text_format BedrockdataautomationProject#text_format}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2fa56df7d754b389e224260923d9d7afb63c4c0f19f0d664e457123c018d6899)
            check_type(argname="argument additional_file_format", value=additional_file_format, expected_type=type_hints["additional_file_format"])
            check_type(argname="argument text_format", value=text_format, expected_type=type_hints["text_format"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if additional_file_format is not None:
            self._values["additional_file_format"] = additional_file_format
        if text_format is not None:
            self._values["text_format"] = text_format

    @builtins.property
    def additional_file_format(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]]:
        '''additional_file_format block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#additional_file_format BedrockdataautomationProject#additional_file_format}
        '''
        result = self._values.get("additional_file_format")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]], result)

    @builtins.property
    def text_format(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]]:
        '''text_format block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#text_format BedrockdataautomationProject#text_format}
        '''
        result = self._values.get("text_format")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6770dd0563d79478f21a514fb15309779a9834b82c6df5be19b0003b7925262b)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatList",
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
            type_hints = cached_type_hints(_typecheckingstub__6f8b3bddada73c1a0bfdc6cf9b1538b0abc2b0043922e309af70111f09c01b3c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d6f521b93a0fc4af50ac3fd4e8c486eac93c686c8e72cd1ecdff242b299d7a4)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2b6fab076989c52ddae5da3105e67ffc2853206bef9be19ac8f7b549f5943de8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b302ddab6be01bd8b4281cac5778e7196a289001d8d8f7f37f4c38dc6c729c70)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ca4cbaba3c62bb92c3669dec94777d13d258bad6505fd09b7018bc4fd426503)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3dfef9d4bdf86910105e9ea5bbf40f21678a1b894ffdb47eaa7ab80fabcac0ea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatList",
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
            type_hints = cached_type_hints(_typecheckingstub__e2c6c74b0f5f217d7be5c8693190bb71b2ae800a1aeee1cb318804fc9f8a069d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00a096fdb7f453b2363d5304f8345a0b96162b2db9065f3981b1fd4eefb6066e)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5a4ffdc0831949b9a5c7c0a8f68b443c7d4987c491d6574946ed714ae0a7462e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d9e4d85c8e63a8743a468e5e0aa1957432079336e5958f07fde97d0d1eaf0736)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAdditionalFileFormat")
    def put_additional_file_format(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__46b1804dc447be765c4b9be8984adf473d6d2f55c4120653e0327b760a9146ac)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAdditionalFileFormat", [value]))

    @jsii.member(jsii_name="putTextFormat")
    def put_text_format(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b0f08c0f3e5bc5dbb887b343fdef9e3a9c2b3885a370e7d92b5701c88e049b28)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTextFormat", [value]))

    @jsii.member(jsii_name="resetAdditionalFileFormat")
    def reset_additional_file_format(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAdditionalFileFormat", []))

    @jsii.member(jsii_name="resetTextFormat")
    def reset_text_format(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTextFormat", []))

    @builtins.property
    @jsii.member(jsii_name="additionalFileFormat")
    def additional_file_format(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatList", jsii.get(self, "additionalFileFormat"))

    @builtins.property
    @jsii.member(jsii_name="textFormat")
    def text_format(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatList", jsii.get(self, "textFormat"))

    @builtins.property
    @jsii.member(jsii_name="additionalFileFormatInput")
    def additional_file_format_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat"]]], jsii.get(self, "additionalFileFormatInput"))

    @builtins.property
    @jsii.member(jsii_name="textFormatInput")
    def text_format_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]], jsii.get(self, "textFormatInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0dd0866a25003466dbab7391b46c1c0dc10160c70ee2ef72a4e5b43dfbdfc3d1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat",
    jsii_struct_bases=[],
    name_mapping={"types": "types"},
)
class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat:
    def __init__(
        self,
        *,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__de333e49f607870d46da186b0cdf24fefc2f1007979c8e34caa41669ce7e18e6)
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatList",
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
            type_hints = cached_type_hints(_typecheckingstub__0766100f8b44cd3284a6225bc6944184745727ce4aaddcad908c42a6314e0c14)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__47b8320b0594263f9320849cbd0cdc623a7434767c8ab7e3bd01b88b4b5d7eb8)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ff85fcdbd01cc8e920781fbbe591aa8e496400b170e16125170e86499cd9de46)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0904cb6d5393e388adb3684e5483b00d86ca7939164af3a6d8daea5c368016b1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6db45308e780e5859df3c88b0275280bd47838d5bd9f8b34fdd9eae7953129b6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6473e7d2b5f32474c84252dc8a6352abf00c7d9457848bdddcfe8b49af8dd9c9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__51ab79caa4b30ea08a927b050e0d8961407cd1ca1895488430baa08a66f7fbae)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putExtraction")
    def put_extraction(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aa8f8046af1d90c01bb3cf250e8d8ee0bd2f29b7116a50024735de395f1eea55)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putExtraction", [value]))

    @jsii.member(jsii_name="putGenerativeField")
    def put_generative_field(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a336f8c95a65d47fd45ad0cd921c1626fd713a7370fad953ea520a440c2e91f6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putGenerativeField", [value]))

    @jsii.member(jsii_name="putOutputFormat")
    def put_output_format(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f4766a1e82879bf893d70009e6b66e37a2f6db6b980587dc556c0ca1e21131f1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putOutputFormat", [value]))

    @jsii.member(jsii_name="resetExtraction")
    def reset_extraction(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExtraction", []))

    @jsii.member(jsii_name="resetGenerativeField")
    def reset_generative_field(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetGenerativeField", []))

    @jsii.member(jsii_name="resetOutputFormat")
    def reset_output_format(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOutputFormat", []))

    @builtins.property
    @jsii.member(jsii_name="extraction")
    def extraction(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionList", jsii.get(self, "extraction"))

    @builtins.property
    @jsii.member(jsii_name="generativeField")
    def generative_field(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldList", jsii.get(self, "generativeField"))

    @builtins.property
    @jsii.member(jsii_name="outputFormat")
    def output_format(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatList", jsii.get(self, "outputFormat"))

    @builtins.property
    @jsii.member(jsii_name="extractionInput")
    def extraction_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction"]]], jsii.get(self, "extractionInput"))

    @builtins.property
    @jsii.member(jsii_name="generativeFieldInput")
    def generative_field_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField"]]], jsii.get(self, "generativeFieldInput"))

    @builtins.property
    @jsii.member(jsii_name="outputFormatInput")
    def output_format_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat"]]], jsii.get(self, "outputFormatInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocument"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocument"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationDocument"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e10068f9b3697524214052d38734376bd204874ad00114ab88bebd8362408127)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImage",
    jsii_struct_bases=[],
    name_mapping={"extraction": "extraction", "generative_field": "generativeField"},
)
class BedrockdataautomationProjectStandardOutputConfigurationImage:
    def __init__(
        self,
        *,
        extraction: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction", typing.Dict[builtins.str, typing.Any]]]]] = None,
        generative_field: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param extraction: extraction block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        :param generative_field: generative_field block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a6c6745ad31ec26386e3c05e5605d5a844517756399037f572a13be6a4f46086)
            check_type(argname="argument extraction", value=extraction, expected_type=type_hints["extraction"])
            check_type(argname="argument generative_field", value=generative_field, expected_type=type_hints["generative_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if extraction is not None:
            self._values["extraction"] = extraction
        if generative_field is not None:
            self._values["generative_field"] = generative_field

    @builtins.property
    def extraction(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]]:
        '''extraction block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        '''
        result = self._values.get("extraction")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]], result)

    @builtins.property
    def generative_field(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]]:
        '''generative_field block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        '''
        result = self._values.get("generative_field")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationImage(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtraction",
    jsii_struct_bases=[],
    name_mapping={"bounding_box": "boundingBox", "category": "category"},
)
class BedrockdataautomationProjectStandardOutputConfigurationImageExtraction:
    def __init__(
        self,
        *,
        bounding_box: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox", typing.Dict[builtins.str, typing.Any]]]]] = None,
        category: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param bounding_box: bounding_box block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#bounding_box BedrockdataautomationProject#bounding_box}
        :param category: category block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#category BedrockdataautomationProject#category}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9703784f0b7e9ca1cdb3b41239d223d179c88acae7b4fb2d959b0023e1a19ad4)
            check_type(argname="argument bounding_box", value=bounding_box, expected_type=type_hints["bounding_box"])
            check_type(argname="argument category", value=category, expected_type=type_hints["category"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if bounding_box is not None:
            self._values["bounding_box"] = bounding_box
        if category is not None:
            self._values["category"] = category

    @builtins.property
    def bounding_box(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]]:
        '''bounding_box block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#bounding_box BedrockdataautomationProject#bounding_box}
        '''
        result = self._values.get("bounding_box")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]], result)

    @builtins.property
    def category(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]]:
        '''category block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#category BedrockdataautomationProject#category}
        '''
        result = self._values.get("category")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationImageExtraction(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__110ff784ce47edbc78ed3f7e9deea98bc7a07dda5d392cbcc077d3270b722cc1)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxList",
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
            type_hints = cached_type_hints(_typecheckingstub__2ec47e0666f705ee8a65871cc32a1a79f73b73259bdd5996c91954386dbdcfce)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__64990a86057bd4b9fbc5edbd7b248968710df971effbd76709d05935294d3898)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b1575150199531aa14cfb627c2c64fabddaa5177765d78e1ee0019363a760bc2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__52380d0c05d682036208e05a2601227f4e76a841594188c0c2179d1571c49714)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cda965523c8ebdddc9580299f6b429c5300a5fdf84842bff4776e8b77b4b56c1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4a93d64dc9b391329c62a522171ea9bc2c3159c4de0cffbb8fa73ff137d8c695)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory",
    jsii_struct_bases=[],
    name_mapping={"state": "state", "types": "types"},
)
class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory:
    def __init__(
        self,
        *,
        state: builtins.str,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__415f06f44ad299017efbec44dd754f1a005aecfd7d5e55678159ac0810d6b213)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryList",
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
            type_hints = cached_type_hints(_typecheckingstub__addcbd8921016ae4471ace779d91ab445d0863d770915995d19938d81be44a51)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f61fe442b3c7ddac0da84db473c12f1246f987320751557a4cea53bb93605dae)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__34ab2a0f8bb7d70c17ae70a8c364cbc3e018798cc7ca567a9f45d93f12809acd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e79b36d27a8125813e7eb0b41b726efd10e9973729663ca3cc763a6d5a43e2a8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__089f9234c04b100172612e9a2a4a5a9084e5581bab63a4b567e57c2f62013bee)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4b6ee28bf3630aa005e47dfa6b7c364ec2e3256c094a00f72d872f592f1247c3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9e7d9c429961720d45eebd9dd5d9e4611aaeeadaee068d2659fc7bc42712fbe1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionList",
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
            type_hints = cached_type_hints(_typecheckingstub__cc5affbdc5e62059781001b4cd9663e82165d895f493d4a6d5112c7fe0a7313a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6c93cd630e9293d75d69a4b55c7e86d3324994f3c57c11d4f040a89445a38ea1)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageExtractionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1ef7c7970c1082aca25721609cbc89127c09c730d20a066f7640815f0194fe7e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationImageExtractionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageExtractionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4a1efeef4b2d5ad9e5206c853debd71dd88d202baa2ec3dbf636d5d266b41921)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putBoundingBox")
    def put_bounding_box(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b600a7adee2cff14491dd96e6bc7a757f11df63226c4ffcec37b49b044daa23)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBoundingBox", [value]))

    @jsii.member(jsii_name="putCategory")
    def put_category(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d836a80863c551171a5b6f8d38dcfdf39d60fa60864ae4f9fbc90e2320e495f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCategory", [value]))

    @jsii.member(jsii_name="resetBoundingBox")
    def reset_bounding_box(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBoundingBox", []))

    @jsii.member(jsii_name="resetCategory")
    def reset_category(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCategory", []))

    @builtins.property
    @jsii.member(jsii_name="boundingBox")
    def bounding_box(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxList", jsii.get(self, "boundingBox"))

    @builtins.property
    @jsii.member(jsii_name="category")
    def category(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryList", jsii.get(self, "category"))

    @builtins.property
    @jsii.member(jsii_name="boundingBoxInput")
    def bounding_box_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox"]]], jsii.get(self, "boundingBoxInput"))

    @builtins.property
    @jsii.member(jsii_name="categoryInput")
    def category_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory"]]], jsii.get(self, "categoryInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3fc1d7c36672509743899af3cc482db38d63d9d4929b04bc94eed7f407b518cb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField",
    jsii_struct_bases=[],
    name_mapping={"state": "state", "types": "types"},
)
class BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField:
    def __init__(
        self,
        *,
        state: builtins.str,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5e341e1f66c46f135a43a4ee457cc7b52855d4cc678888ec8e0ebbf696f2098a)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldList",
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
            type_hints = cached_type_hints(_typecheckingstub__1a1d25d39e4587a2f8edddc6ff9683328b3e661f2ea773a81150c8d1623e8092)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6d1dc16231eaf62e18b26683e114427079a01b3cc5938b3f6a46f9b00dc2513b)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f176fbd7707a6c32a69979f1184d15c2568815f1fc6bc67129526639ee746af)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2fe0df7a5a128e271ea2272502b31a52e22671fda9f2a825997ed208752772c4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c1b749ffe6ef376c21c3e7bc47e8d9af7db2ae77061f26a765ee892fff3d4dc6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d8abdb70c3f0600d9e06919f9f24c86df895dddf3e1ab6c50d5c33ebf0e44bd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ee454413eace134c9e4344c1629554dd33d5e1969cd5064d909678d2559a1f3b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationImageList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageList",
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
            type_hints = cached_type_hints(_typecheckingstub__575025a9709cb5aad022bb4e38e2e64547b1c7f3343cdcd86dcef6ee6668ab66)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d49c52b8db38fb377959ea42ad386ffb27febcc128be96885eecda1504a60639)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImage"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImage"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImage"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2e56a7ec3c7c886b01c33d3c99c32b3f192c55efe376f1d8ecf7c6549a5da38f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationImageOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationImageOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__cb61b1a3b4b4efb3b4efe476928f26132bc5d2b230c0e85fa11cdf7210d121e7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putExtraction")
    def put_extraction(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8235d482db24e57b48eddac42b8f674cabd1e795d36950bbb7a8f2bd60e7744b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putExtraction", [value]))

    @jsii.member(jsii_name="putGenerativeField")
    def put_generative_field(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f891abbe9817da52749214f99e9b3f9600bda9b71389c3d8c3db866ac7f0a6d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putGenerativeField", [value]))

    @jsii.member(jsii_name="resetExtraction")
    def reset_extraction(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExtraction", []))

    @jsii.member(jsii_name="resetGenerativeField")
    def reset_generative_field(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetGenerativeField", []))

    @builtins.property
    @jsii.member(jsii_name="extraction")
    def extraction(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageExtractionList", jsii.get(self, "extraction"))

    @builtins.property
    @jsii.member(jsii_name="generativeField")
    def generative_field(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldList", jsii.get(self, "generativeField"))

    @builtins.property
    @jsii.member(jsii_name="extractionInput")
    def extraction_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageExtraction"]]], jsii.get(self, "extractionInput"))

    @builtins.property
    @jsii.member(jsii_name="generativeFieldInput")
    def generative_field_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField"]]], jsii.get(self, "generativeFieldInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImage"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImage"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationImage"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__198e06d4e6775edc477d84f44705eecfbfb3a7c2b3ed3beebbab9c7631c8e131)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__27623a0df5313c15a30cd0c35925dafe746b2319951fae7919dfae24b280462a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d41c518da8a18956446ca485a8d2dba03b4c38e78e01c3c6238b8bee92929aaf)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__615ce3ed801f20d5dbf8bb709a4c8a8959308a2d5ee41c693816b8f00fe2b436)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d1ad5f65f9d5eeb3a58eea721aea153a219a28d4e0cf4cdfa28f9c4deebc8171)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAudio")
    def put_audio(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationAudio", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fb72b4da64b418db086481440b6bb8d1adc9d213e68268fb5bb0109693a8885a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAudio", [value]))

    @jsii.member(jsii_name="putDocument")
    def put_document(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationDocument", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__77e102e07b1d874f80d5ff87e7bd4c938e81305e71400e5fc52a68a54e887ac9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDocument", [value]))

    @jsii.member(jsii_name="putImage")
    def put_image(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationImage", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__258e452fecd6b56e6362f2ebf03c4ccaa59cae0e4ae30455e1c6e59c90ad5411)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putImage", [value]))

    @jsii.member(jsii_name="putVideo")
    def put_video(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideo", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__843d3fb7cc1d7e73d7a02cb513943e9b2071ab0fcbf7cbea686c0b1de1285829)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVideo", [value]))

    @jsii.member(jsii_name="resetAudio")
    def reset_audio(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAudio", []))

    @jsii.member(jsii_name="resetDocument")
    def reset_document(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDocument", []))

    @jsii.member(jsii_name="resetImage")
    def reset_image(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetImage", []))

    @jsii.member(jsii_name="resetVideo")
    def reset_video(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVideo", []))

    @builtins.property
    @jsii.member(jsii_name="audio")
    def audio(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationAudioList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationAudioList", jsii.get(self, "audio"))

    @builtins.property
    @jsii.member(jsii_name="document")
    def document(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationDocumentList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationDocumentList", jsii.get(self, "document"))

    @builtins.property
    @jsii.member(jsii_name="image")
    def image(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationImageList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationImageList", jsii.get(self, "image"))

    @builtins.property
    @jsii.member(jsii_name="video")
    def video(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoList", jsii.get(self, "video"))

    @builtins.property
    @jsii.member(jsii_name="audioInput")
    def audio_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudio"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationAudio"]]], jsii.get(self, "audioInput"))

    @builtins.property
    @jsii.member(jsii_name="documentInput")
    def document_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocument"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationDocument"]]], jsii.get(self, "documentInput"))

    @builtins.property
    @jsii.member(jsii_name="imageInput")
    def image_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImage"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationImage"]]], jsii.get(self, "imageInput"))

    @builtins.property
    @jsii.member(jsii_name="videoInput")
    def video_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideo"]]], jsii.get(self, "videoInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93e0f1f1d5095b4fa18c586315ff27cab9f03a3a4c577eb6773e4e5af6682d34)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideo",
    jsii_struct_bases=[],
    name_mapping={"extraction": "extraction", "generative_field": "generativeField"},
)
class BedrockdataautomationProjectStandardOutputConfigurationVideo:
    def __init__(
        self,
        *,
        extraction: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction", typing.Dict[builtins.str, typing.Any]]]]] = None,
        generative_field: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param extraction: extraction block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        :param generative_field: generative_field block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__577fa2b5e4ee8c2679b7f3086f1555fcde9576cb8ba2e2f2897a89e8415a170a)
            check_type(argname="argument extraction", value=extraction, expected_type=type_hints["extraction"])
            check_type(argname="argument generative_field", value=generative_field, expected_type=type_hints["generative_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if extraction is not None:
            self._values["extraction"] = extraction
        if generative_field is not None:
            self._values["generative_field"] = generative_field

    @builtins.property
    def extraction(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]]:
        '''extraction block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#extraction BedrockdataautomationProject#extraction}
        '''
        result = self._values.get("extraction")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]], result)

    @builtins.property
    def generative_field(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]]:
        '''generative_field block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#generative_field BedrockdataautomationProject#generative_field}
        '''
        result = self._values.get("generative_field")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationVideo(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction",
    jsii_struct_bases=[],
    name_mapping={"bounding_box": "boundingBox", "category": "category"},
)
class BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction:
    def __init__(
        self,
        *,
        bounding_box: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox", typing.Dict[builtins.str, typing.Any]]]]] = None,
        category: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param bounding_box: bounding_box block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#bounding_box BedrockdataautomationProject#bounding_box}
        :param category: category block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#category BedrockdataautomationProject#category}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__38580cfdbdd9fba88e1c46ed6d19f64f732744a24eb27cc5acbe72600d27bffc)
            check_type(argname="argument bounding_box", value=bounding_box, expected_type=type_hints["bounding_box"])
            check_type(argname="argument category", value=category, expected_type=type_hints["category"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if bounding_box is not None:
            self._values["bounding_box"] = bounding_box
        if category is not None:
            self._values["category"] = category

    @builtins.property
    def bounding_box(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]]:
        '''bounding_box block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#bounding_box BedrockdataautomationProject#bounding_box}
        '''
        result = self._values.get("bounding_box")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]], result)

    @builtins.property
    def category(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]]:
        '''category block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#category BedrockdataautomationProject#category}
        '''
        result = self._values.get("category")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox",
    jsii_struct_bases=[],
    name_mapping={"state": "state"},
)
class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox:
    def __init__(self, *, state: builtins.str) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a38b8ecece2072fae7af7aa43f3bc66914bc6d04e3a4387667c41eeadf7c612b)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxList",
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
            type_hints = cached_type_hints(_typecheckingstub__328e0316336f2e3f21c9dfa7a49896ea5472ce7e888c6a9b8b3dab2895252528)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8da09c641bd07dfdbd144545861ab192d146841987e74576caad7404cd62c330)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a6b3d94f5d21b8de811e0afc687b5b86b9ab57e0a8638c2ea2fffc302a77e147)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__63c4acb1885828abe3e7abc0f423631ec5b2c6c6a1b842d1e25182427b65802d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ecebf1c4e727d61d935e4065ed9167e47b6ed3bab3c5794d72eb778a9c18b872)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d94476d599bf11bf23c94c27efc8593b065fe9225502200efe79e696d162c616)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory",
    jsii_struct_bases=[],
    name_mapping={"state": "state", "types": "types"},
)
class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory:
    def __init__(
        self,
        *,
        state: builtins.str,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa0c549e51cd0831a9af3d2906f2c9ff4ecbefdf881a1561f4ee164dd05c57ef)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryList",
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
            type_hints = cached_type_hints(_typecheckingstub__214890f3f404df25d72e4cd0ed407d0aa1502507632679e12a2a623bd79c50c6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b6514bd4073696d66ad929fe106d3665f0279376ddbc7b1967bd37c3814fa163)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__be1fd1540269292c945014bc15a3a00b821545e59f02a56df547295f9b7765a0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__8fffdf30d7a6797d1fd3f96672c026d4158889ef4c7812336e3585f90de36280)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ae93ac66e17b7f45d8e2c2c33a8cabac16b3ce11cde9e229093604d61d939f7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5b18faa690307e7d7ae8f698e84af1afb4dca536571e4ea757909351a299e6b2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2bbaa137ccd987ccb25a77471179a33fa33f53ea3372320ed38e558feeb842e9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionList",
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
            type_hints = cached_type_hints(_typecheckingstub__43b69480d1f0c33e64b1c70431fc1d711155b4713edee5797e350356f11f9dcf)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__75869e619fffa809e8a83fae783928efae98e16bfc21f00e6284f41bbffcabaf)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ab523309508581e128ef3e4d02bc8d235c705c3842c8b9a3fac21b4e339dbd7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__550839b543c841472a5130d7cf993a707c4abc16d84044ad337c07e76de82e0d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putBoundingBox")
    def put_bounding_box(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f3c51d44d3221800d3d48e5b3841710f49173364332d7e77f12fde2e0a1b1fdc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBoundingBox", [value]))

    @jsii.member(jsii_name="putCategory")
    def put_category(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d1e42584c1f98b99894ceb273ccca3d278c330256c43df1ef71d062935790a8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCategory", [value]))

    @jsii.member(jsii_name="resetBoundingBox")
    def reset_bounding_box(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBoundingBox", []))

    @jsii.member(jsii_name="resetCategory")
    def reset_category(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCategory", []))

    @builtins.property
    @jsii.member(jsii_name="boundingBox")
    def bounding_box(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxList", jsii.get(self, "boundingBox"))

    @builtins.property
    @jsii.member(jsii_name="category")
    def category(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryList", jsii.get(self, "category"))

    @builtins.property
    @jsii.member(jsii_name="boundingBoxInput")
    def bounding_box_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox"]]], jsii.get(self, "boundingBoxInput"))

    @builtins.property
    @jsii.member(jsii_name="categoryInput")
    def category_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory"]]], jsii.get(self, "categoryInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a17d73309e3c278093ae377527b8d51024a829af96a3ebae826d26d7c4b2892e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField",
    jsii_struct_bases=[],
    name_mapping={"state": "state", "types": "types"},
)
class BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField:
    def __init__(
        self,
        *,
        state: builtins.str,
        types: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param state: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.
        :param types: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6fb364982df86538b08085eb3ce250962100711b8313f22669cd26478aa22d82)
            check_type(argname="argument state", value=state, expected_type=type_hints["state"])
            check_type(argname="argument types", value=types, expected_type=type_hints["types"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "state": state,
        }
        if types is not None:
            self._values["types"] = types

    @builtins.property
    def state(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#state BedrockdataautomationProject#state}.'''
        result = self._values.get("state")
        assert result is not None, "Required property 'state' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def types(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#types BedrockdataautomationProject#types}.'''
        result = self._values.get("types")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldList",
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
            type_hints = cached_type_hints(_typecheckingstub__1704ac32d59163648455cc07c0102dc5b95254b18474dcbe39d4a1021e40f16a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3ead0d44e0fd9e2c82fba463ff2428f907ea30e86c29eaa0a70a575188eb6b92)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3a3f5eedbe626adf7593b6fe6bc9e02cdab7655ed29984702f67f5cd3e96bb94)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c87665d34dd9d1c24caf325c13b2f51ebe6633f4e1983c3cb37b854fd7990477)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTypes")
    def reset_types(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTypes", []))

    @builtins.property
    @jsii.member(jsii_name="stateInput")
    def state_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "stateInput"))

    @builtins.property
    @jsii.member(jsii_name="typesInput")
    def types_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "typesInput"))

    @builtins.property
    @jsii.member(jsii_name="state")
    def state(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "state"))

    @state.setter
    def state(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__135d3d5579c9ac37ae43c13b1e155a02d367264ecdb02827756877fe7240f56d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "state", value)

    @builtins.property
    @jsii.member(jsii_name="types")
    def types(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "types"))

    @types.setter
    def types(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__691c001e8d9d68ae5b268153aa91ae33ca9091a6572400d941a755590e3fb390)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "types", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2ce5eb5b740e1c31117e15b4a8d9d9e3c97dda21e3a259b1faf1175919eaf54)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationVideoList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoList",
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
            type_hints = cached_type_hints(_typecheckingstub__114ad3e4e1d70c851b872be92cd5ae3fea2ac0210f78d566b4fb772b0183d868)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d9ce7576e4b2af069ad08207f7842719a0d431ab20b8e70180a54d59e316d04d)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideo"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideo"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideo"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__683ca72858b241dce3634b01ba353a30a677d1e6da20015d2b147650e8a1e222)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class BedrockdataautomationProjectStandardOutputConfigurationVideoOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectStandardOutputConfigurationVideoOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a18f8c4996dadd4130e92a717970d30ad6688caa845592bc6137b82db0bbf0a3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putExtraction")
    def put_extraction(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__af40ca89fcdcce7752bf5c3e6e5ee6ff18cb3b72bfe20f752d2a86f6565c8feb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putExtraction", [value]))

    @jsii.member(jsii_name="putGenerativeField")
    def put_generative_field(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1be391124a1598a0dce12c650654444c25d33a141b94f8a80f9f1a7218a08393)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putGenerativeField", [value]))

    @jsii.member(jsii_name="resetExtraction")
    def reset_extraction(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExtraction", []))

    @jsii.member(jsii_name="resetGenerativeField")
    def reset_generative_field(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetGenerativeField", []))

    @builtins.property
    @jsii.member(jsii_name="extraction")
    def extraction(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionList", jsii.get(self, "extraction"))

    @builtins.property
    @jsii.member(jsii_name="generativeField")
    def generative_field(
        self,
    ) -> "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldList":
        return typing.cast("BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldList", jsii.get(self, "generativeField"))

    @builtins.property
    @jsii.member(jsii_name="extractionInput")
    def extraction_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction"]]], jsii.get(self, "extractionInput"))

    @builtins.property
    @jsii.member(jsii_name="generativeFieldInput")
    def generative_field_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField"]]], jsii.get(self, "generativeFieldInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideo"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideo"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectStandardOutputConfigurationVideo"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d0e6f906a735e49da48da18016e0e7592b42b7d7677efbe79a670d78c3c8b53e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectTimeouts",
    jsii_struct_bases=[],
    name_mapping={"create": "create", "delete": "delete", "update": "update"},
)
class BedrockdataautomationProjectTimeouts:
    def __init__(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#create BedrockdataautomationProject#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#delete BedrockdataautomationProject#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#update BedrockdataautomationProject#update}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__753653c65aeb65c71ec47352d3e088bdd92bfaba0e633943723258b6119d1909)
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

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#create BedrockdataautomationProject#create}
        '''
        result = self._values.get("create")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def delete(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#delete BedrockdataautomationProject#delete}
        '''
        result = self._values.get("delete")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def update(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/bedrockdataautomation_project#update BedrockdataautomationProject#update}
        '''
        result = self._values.get("update")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "BedrockdataautomationProjectTimeouts(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class BedrockdataautomationProjectTimeoutsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.bedrockdataautomationProject.BedrockdataautomationProjectTimeoutsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__8ea8c214320f440a66e0cf0fe88bd6f6c044e30456958ca838185dfde2d984d7)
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
            type_hints = cached_type_hints(_typecheckingstub__c2daddb0edb567e9efd33ef0caebea229062a54f240b15fb8e2ce8d2b6bc163c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "create", value)

    @builtins.property
    @jsii.member(jsii_name="delete")
    def delete(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "delete"))

    @delete.setter
    def delete(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e6162ea792e9b7ba9a349f93a905000ec035a64877177e35fc4a8ea5cbe6dca1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "delete", value)

    @builtins.property
    @jsii.member(jsii_name="update")
    def update(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "update"))

    @update.setter
    def update(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e6c14fd127d6d095ba171beddd2c191cefd75040471cdfc3bb4c8eb896112a72)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "update", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectTimeouts"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "BedrockdataautomationProjectTimeouts"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f3a1fe4fc1f22fd5d9c0ffb1fcd31a2225c0a31b10ed53d65d8a51420a35c33)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "BedrockdataautomationProject",
    "BedrockdataautomationProjectConfig",
    "BedrockdataautomationProjectCustomOutputConfiguration",
    "BedrockdataautomationProjectCustomOutputConfigurationBlueprint",
    "BedrockdataautomationProjectCustomOutputConfigurationBlueprintList",
    "BedrockdataautomationProjectCustomOutputConfigurationBlueprintOutputReference",
    "BedrockdataautomationProjectCustomOutputConfigurationDocument",
    "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint",
    "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintList",
    "BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprintOutputReference",
    "BedrockdataautomationProjectCustomOutputConfigurationDocumentList",
    "BedrockdataautomationProjectCustomOutputConfigurationDocumentOutputReference",
    "BedrockdataautomationProjectCustomOutputConfigurationList",
    "BedrockdataautomationProjectCustomOutputConfigurationOutputReference",
    "BedrockdataautomationProjectDataAutomationLibraryConfiguration",
    "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary",
    "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryList",
    "BedrockdataautomationProjectDataAutomationLibraryConfigurationLibraryOutputReference",
    "BedrockdataautomationProjectDataAutomationLibraryConfigurationList",
    "BedrockdataautomationProjectDataAutomationLibraryConfigurationOutputReference",
    "BedrockdataautomationProjectEncryptionConfiguration",
    "BedrockdataautomationProjectEncryptionConfigurationList",
    "BedrockdataautomationProjectEncryptionConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationAudio",
    "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationAudioList",
    "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing",
    "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingList",
    "BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessingOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationAudioOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationDocument",
    "BedrockdataautomationProjectOverrideConfigurationDocumentList",
    "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing",
    "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingList",
    "BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessingOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationDocumentOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSplitter",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSplitterList",
    "BedrockdataautomationProjectOverrideConfigurationDocumentSplitterOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationImage",
    "BedrockdataautomationProjectOverrideConfigurationImageList",
    "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing",
    "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingList",
    "BedrockdataautomationProjectOverrideConfigurationImageModalityProcessingOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationImageOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationModalityRouting",
    "BedrockdataautomationProjectOverrideConfigurationModalityRoutingList",
    "BedrockdataautomationProjectOverrideConfigurationModalityRoutingOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationVideo",
    "BedrockdataautomationProjectOverrideConfigurationVideoList",
    "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing",
    "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingList",
    "BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessingOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationVideoOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationOutputReference",
    "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration",
    "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationList",
    "BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfigurationOutputReference",
    "BedrockdataautomationProjectStandardOutputConfiguration",
    "BedrockdataautomationProjectStandardOutputConfigurationAudio",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabelingOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabelingOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeFieldOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioList",
    "BedrockdataautomationProjectStandardOutputConfigurationAudioOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocument",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBoxOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularityOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeFieldOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormatOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatList",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormatOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationImage",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtraction",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxList",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBoxOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryList",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategoryOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionList",
    "BedrockdataautomationProjectStandardOutputConfigurationImageExtractionOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField",
    "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldList",
    "BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeFieldOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationImageList",
    "BedrockdataautomationProjectStandardOutputConfigurationImageOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationList",
    "BedrockdataautomationProjectStandardOutputConfigurationOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationVideo",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxList",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBoxOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryList",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategoryOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionList",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldList",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeFieldOutputReference",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoList",
    "BedrockdataautomationProjectStandardOutputConfigurationVideoOutputReference",
    "BedrockdataautomationProjectTimeouts",
    "BedrockdataautomationProjectTimeoutsOutputReference",
]

publication.publish()

def _typecheckingstub__511013a025e746b58a2b6bc644a25bc74ebca22a894915e84a8f93d45ba74ffc(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    name: builtins.str,
    custom_output_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    data_automation_library_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectDataAutomationLibraryConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    description: typing.Optional[builtins.str] = None,
    encryption_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectEncryptionConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    override_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    standard_output_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[BedrockdataautomationProjectTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    type: typing.Optional[builtins.str] = None,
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

def _typecheckingstub__7cc3c5183735c7758058fadaa4fb16b2ac953fb06e2cca3cf761d97833496c87(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__106caefdb33c19a0f6307b5c80ee55f6bfe27bfbfb45984e157b05737c128d48(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a7e743811e0bde6fc3dd91aa770bed2656da0fa9f96d2b84bcf9add0db332a67(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectDataAutomationLibraryConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6c500fc1939f4c617910f117f9fc1ddd5711a517010e8645831c4c9a3c77474d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectEncryptionConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c5ca082d3e844ed655c90c7dd07315360971f6cb2e4ba235309172d462bd6f8(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f3020aef2f96bd55bf1894df254b69a69068e76eb30f42589afbdb65309ab7c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93a7539b2b7948af85303f5abd2b36067023c7c48cb5b7ad486dd4bb655a26b4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6803eec6ebb8a3fe598fbf4e54ad0e7245e3fa414a9bc64868b0c118b07dc32e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__19d43bd5750090171c79ff8cd200fc7e8b2e20857534cebe53bf480de352854e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__019b6265510e62c50e514a997b2d3c80b2eb3e5a264455c4159cb6aaf6d3c606(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__322d4cf5905d15e41a16d53607c1cedf258d4aa712d259019cadea4723270b9f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__191c125902581efe1cbe67f4f979d179897f8c4b4dd819a2acabfc56e05aa870(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: builtins.str,
    custom_output_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    data_automation_library_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectDataAutomationLibraryConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    description: typing.Optional[builtins.str] = None,
    encryption_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectEncryptionConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    override_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    standard_output_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[BedrockdataautomationProjectTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    type: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__af567581967effb22f70d66a0ec375f6e22fc18089b607f5ed87c92fb9b26700(
    *,
    blueprint: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfigurationBlueprint, typing.Dict[builtins.str, typing.Any]]]]] = None,
    document: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfigurationDocument, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7a4714bb3a0dda8e57c122e969a7c3372813b555af28e9351a6552c111def7ec(
    *,
    blueprint_arn: builtins.str,
    blueprint_stage: typing.Optional[builtins.str] = None,
    blueprint_version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__edd713c0c354164c365339f62703b747f2187f7865dba80ea4b500ab5dc3b88e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__671f961074334e5d072df6cada80eb3ec61153b3a5c2ed5cc38f9a3e31b572ed(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3daaef6f5b6ded13bd4c2457b603dda47246105bd181bd5a56039a106e0a8810(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectCustomOutputConfigurationBlueprint]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d68c396dd8af3f1354295beb29efdc5bb9d88f9443ce9aa364a917f50c89559c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__903f70e5c1bd670cc331a558eccfdc05bb3e4aecdf3e40c2ce7ba67081aef830(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__40a2f4e7a3c0abf99e9ec12b6ed0d1b47d05db9af3f7222e82ca195643194314(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__795871a0216baf973b8b230ac25fb7f641df10ceb8233ddeeb5bf81f92a36174(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f693c24c7f858089b1e2e6da1ae0b352916275c5ade759381e4c3f82a77cd1ab(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectCustomOutputConfigurationBlueprint]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__430ba208c14f5980d368bfa3ce09c1e40d4c97eff4b7215a74563dc6d7ba76c6(
    *,
    fallback_blueprint: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca98cf83f054cd234b403290705b0e2ef6fbb7737d6369bc8c389e72179b831a(
    *,
    blueprint_arn: builtins.str,
    blueprint_stage: typing.Optional[builtins.str] = None,
    blueprint_version: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__71aec7f6560b5c74ad63e67ed2b258d1b2479d54cb07e429bec0ad1d812f0a63(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9736f9927f45d51d8e8e0ee647bc5fe41e185d0d84e054ea9818e3cd5bdeaeae(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d463bbe22f8df67cfa721cac693b3b64fb32ea9268e103597cf2f896f6fd6fc1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4d2c743ec98c3bcb250db2760cdec0c7b2e377a11590395914405a33f4227537(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f16f0f8f503b58759d6bf15821eda0b734e3f2b5d52a15318aca83408f72bb7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0246e22391db7fa7a9c563c8da59ffb6db7bb1f5a73c9a52bb16e2f7a0e122fe(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4fe6bbb8d3965c86effc6fcc41941101839448a5714ab15b79f667b7d6f1b32(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__40f60d423262d0e780a32d876bb98d30627d2b9c09c9aff3d854517f300e8397(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c90816e7c86a87a62b6d1a7626175f7652d9306649b57e60abe22e51d8f78de3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5d6db1a7c7866e07c5b8b8b673731362bbe8e1d7793a039a8de5ca1bcd06d484(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__174e49742c3c4a9c4ebe877ae3efe9ce6b315f9153f514327730ecd40f15973f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectCustomOutputConfigurationDocument]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b6ad44cc2e85588b327b4b5a24d922b3f4851572cf8fb98ec80e6349c0eff718(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e8822d6b3bb2d9b082f9eeeae7ddd4133d06c788c29522ff90d7f0a082b1a469(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfigurationDocumentFallbackBlueprint, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8f074ff9bb4ad195f6f39146c55fcd2defd98abf88d5545398c2abdf993fc31(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectCustomOutputConfigurationDocument]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f296493ed93f7f2aa815c92e4b9190fe1acc509c34ba5261f5744c6ca4ecb486(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d584c1ad09523d90e988e8b94c990e469348cb3e330fc2bd4d4e7df535d7bf51(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5d2aa80e03119edfe4be7bc10978d865e77c63e4a633db5f626f6de55d9d760e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectCustomOutputConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aab4d081fe64dcbab5ed6a1774deb0ba58e17e6ae75de400866b464be4361bf5(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fe2cca6dcd0425d1fb6a7cabfe14c32cd1d62e9e5a7c15cfeca68b3e69718fb3(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfigurationBlueprint, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02a03cd1b914a15d3ef851e33c042afaa674d3c2bf164d83e231418188779f5f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectCustomOutputConfigurationDocument, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9532c829ca76284a585757b6ffe77e72972ce5a22546ac24ac322aea3d8ccea6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectCustomOutputConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__353675ac564ff896b315ffa23592db50cbe92204eb5bcf5b15a7b8422cd967d3(
    *,
    library: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__36a68f2125ff4cba220ca0ca0eb170b654ba377f9d3ec70a9db6a27ced7e5b6e(
    *,
    library_arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f20dc0fee335864563d2cb6cba0bc955274db758851de0289b47879ee9e9de4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4d173af3a6911f013a503d99c6128431ef90f450fb9b8f47a1594287bfcfc07f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__40a11f448e0c31152249c80115a2f8947e50b8d06db179c82b65fec40fd08b10(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__29f20cd00e5463ca9848f65ec08ed97eee340fd7960eaaf06226697f517ad70d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f1023dee9f3d9cb3ce8ffd8c8c51dd029991ec4396e9d3640f3e2f87970e9a4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26c4c4659d15bfd6dc076bd690b7df23814a15446fad07ee23f4e444c6ed87d6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bbb145d7e4b658c06d619df3cd68604621e30fa3619587f0cfd987fedbe1865c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6a8793d0fc39db98b9c65c7d6fb64f9bf08fd084a59adf521f2a636aa466e967(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f778ccb0217f161dbd80bfcc8021dd1150fc7c254d51e2870ab96abc9d0129e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectDataAutomationLibraryConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__040bcf39c0fb338431d9ee2565cb70cc3f3941d29f534671c53419bf3bdba614(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bb9d49285f9da3ccdfbeb8907232a01f73fc2e84b76a121e65b92a62b471a9c2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectDataAutomationLibraryConfigurationLibrary, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cc91da2b9a2ddeb95004892a9279ddb7daebbf8c4ed10220145adb555d516954(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectDataAutomationLibraryConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ae67f13406e9f165a01cbae36f37ea363e0717d66d071e75be34495f5bf6701c(
    *,
    kms_key_id: builtins.str,
    kms_encryption_context: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__16fc128af6050b1f0f2910dbcd1ebcfbbf5390fc76e5b12de1f349b3220ec30b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4da548a56d7e3689a536ac10bb2c8261125b8cda7913c3190ff60dd0b5ef3807(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fbcdc929a29713696eaadc102f44c97a47ec62821c4eb493f4e1e6244c289b23(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectEncryptionConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c8e3a4839ed2b96b889127d523cad65ff55f6aa5a5a4d053d4eead291d714cb6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3ea5cc22c1740f40524ab0fb9146c8c7c520b979a9013cd371b9aef5217da8f2(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ce24fcf00f40af735c03d8edc5d6768983f4c7b621d346b0c08816b1aa21faa8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1bf42fc5004e64e4efb48db4e8c65b56426c754cdb4744c77508ac7d601ed91a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectEncryptionConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__520e5fe3268213e9acec8566efbd7601bdc71837ce43d3f10d7dd3f385ef54fe(
    *,
    audio: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudio, typing.Dict[builtins.str, typing.Any]]]]] = None,
    document: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocument, typing.Dict[builtins.str, typing.Any]]]]] = None,
    image: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImage, typing.Dict[builtins.str, typing.Any]]]]] = None,
    modality_routing: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationModalityRouting, typing.Dict[builtins.str, typing.Any]]]]] = None,
    video: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideo, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8f4706f7ff168638e158116c9baa7e8ca7a9102843cc7e6a26880d513d4bd496(
    *,
    language_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    modality_processing: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing, typing.Dict[builtins.str, typing.Any]]]]] = None,
    sensitive_data_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c426ac20d9b58ab681d6cf40eb14c2791fb317b16ad13069621dcf014bac8e7(
    *,
    generative_output_language: typing.Optional[builtins.str] = None,
    identify_multiple_languages: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    input_languages: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c8d0264a43750a18778a4b4019693c10993caa7f5b25e39cea679767e2ed3c99(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c25f8796281f437f6d28e637ea4c9758bafc19450988210ac575dbba87fa6364(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ab9e12d2669ac518401308ee0a2a3e1fbdef0ef69560ebbd32d4f9fb4381713(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6236040b97ffe7d25509ba71c07c788bdc64e700295cebc3d40259f6b93a7b57(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__835b9331fd4610364a6220eb76cafe7c05e586b7b010f82ac467547f73c998a3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2fe9873fef315bf013f0c81ccf0637f3ea6813e4cd266e16e046987ca1523245(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5452301e4dcf1ea0adec255dc23301c4b7914f7837dad6136f0054f4df011a08(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__20c8ca0fd9fbd4f7c79a1da63e01711ae76946e053e0c913befca7b5beb34524(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b4c9ab0cf6bf8f35e7dcc06319a0ef7ed02560bcceb896ee30c86890c8ffd55(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ce4a62973ee195e38b0ead31943daf018ff155dcd2dd3af6357c2621eec07295(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__012440a19570640b5b97d8c5ad49a9e4b59f787a06d74f7a32201f86ccac45b1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationAudio]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c5eef0f878b374c0ff92f22815f20912fd9bb3128bd94f1489efeae53129e63(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e8e015864599917005d08f695875dfcd37a3d657bdde0015b05c67159993949(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aaacf5dc895b1a5b3206d3bd7e7eaeeb94e51bf372e7bf6fba4f2d40bae2b452(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8c722ec1303790b90959e59aee5151602a2b55b0dee0562b25fff260d4c7c599(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__67a6c4c4c03eebc7f8e338089bacd05bb6bf8a3ba3e7b1d2bf395cbd1dcc22ef(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__822cae31c63710478a3f1fd41f15f0110a155bec5b796680282ff5c4a7cdbc68(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__adcf12f1bb63fa848876a02e0b847bda730e5246b9e9222ac31c64fd7e51afe7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c5ed6506117497142565fcbcfc19061afeba53f47f6f632d90cb42098a432fe(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1e58d37a1d07ac0f049a995db06f54c9260afd7af6e35c9de2efef6de7d74c58(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioLanguageConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bc6754a0885a3892975362011c27adee3f017ee8c93ecaec73c4909aa480b045(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioModalityProcessing, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f0f65e0cb9f11b9a9f80a316431304512fe8c9bd3148e514acc85e47a8981d86(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e198558fb37212d075b033b5c4c14fefbf699c99bbe57aef8173b9cfa09589ff(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationAudio]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2f0e3557ae2e515b1b282b4b072d039b9597a4d92c19f68202d001be0e92f610(
    *,
    detection_mode: builtins.str,
    detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
    pii_entities_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__823ce96ec104f87fcc75051a0491c20c627ad638bb53ebd429b08cac0090c8aa(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ed950c416324879adb0b8f8958041cead3959ea895af4c591159c13adfd713cd(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__35dbf84294ba750532c07e0bf71ade1d0f633d0670cfbf11bff418a5d0fe28cd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ddbe26f8003aa21523af42783ec5460fe2fd30dee40a663ca66661706144c671(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__03367225a70150062e48cd9fe6bc3e104620eeb1f75ef4549fa08f2490fe402b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3caccdfad2c0266398db62c0c0fb533ddf7cbd71ffe52617e774fb43996ec00e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d4be984f45d705ac638dd0a1c0c934c7bdac0336d911c36733ee2221e08a25a(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d3a85fc5bb748af3dfb170ee6a87c51c21356378385f350c5445f7aa82ea30f4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ccdcd44df54a536c83b042227f34f48d1cd3e7391728c454c677f40c5c08df7(
    *,
    pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
    redaction_mask_mode: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef50e5c4848c1388dde20f2e00eb10847eaf0d893fcb3198e072aa82d92c7f92(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b155861cebb1161d5801b97bd8eac9ac423a2490ee918020b65e6220158c833(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__35d7e7b5e3e2df1229030556b8bd0698554468c1cc05c76fe1a24a38ca4c8da7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5a447290ced1ed6449fe41776c7598debc6387c758ace19179d489697d4f7187(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b35836817be4efec0fc25a480367bd7a1c2170ef012cbd69e5f5afaa3d6eeebb(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bedb56f4479f688bab87f97653ae14cb6e7f7526e1068ae449a91dcaa1e2757b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__77c5fa8ec29b62f1e182936f84c176a73745fcf3e200291d5b0061411457d17f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationAudioSensitiveDataConfigurationPiiEntitiesConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cabe691299fcb16286ce5fcd1fc976f280a3e51771b6e2237c46a65d68412b00(
    *,
    modality_processing: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing, typing.Dict[builtins.str, typing.Any]]]]] = None,
    sensitive_data_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    splitter: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentSplitter, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__acab666a97f2d71a67d68576dadda0d2a87ffb5ee2b875b59d7e00fca91fe482(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5e3990cb66bc64e366c869ce0a823bb612b1a10538204ba9a41ba99664e274ff(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63835547ce3952c205cc689120864769969a086c0acffb8d42bb608ae8fce603(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationDocument]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aef508f51d06bd6bff8f3c61a83ae151ec85c5e4c3455ef1b12631a74fc424ae(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b3bbc8ea7f1aa71b923ea3cfe8e7d157d65bb343c9e677dee09887c7d30913c5(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1103b3e23e714c8e2d6c46a74759813272e4f455ceff5fb75a6e71e5ea2f7159(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__48289f9ead2f6134732431c6b59ab6cd3b971cf2f0fd77b64f49abd0046b88af(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4272830e656384cf1c931e4cefbb8f4a7d6f5dd270296c19e116195c542b5ae4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__090cc64b49f64788b95493d31d650b638dfb8321529e379b660ba243e60d3167(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6e9d15d1563722d8c66a209f1fec0d311d065e6890c0a0c6ebf751cb1c02a1ad(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab3ce9ecf3cb6ff460b97f0580578c7fe837718a5a394170a75e137179535a07(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4cf9d9a1cbc6da85059d053d007333c36b38917fc99fb4a0a5c09a0775ca167a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentModalityProcessing, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5ece12a1efb4a75aed37ef032ed18d062ee4dc2abfea30afd8ce558a84686d55(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e56ffeafedda05e7579077441dc19094a107027dc02c05f8e014d1f6fc23958d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentSplitter, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e8837684f16f347f726f5ddc01b1034f81caec5384bae5eeb3ee12b37d1eaea6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationDocument]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dbf4877dfbb78841e9645f203b2c19509378cd5740b6da5c72efde7deb8de319(
    *,
    detection_mode: builtins.str,
    detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
    pii_entities_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d21ddb64ca194bf69b1d7cb327d8639f56b7f629c4878c4c04f8a33429a2876d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a54480fa396dd178eadb4ff521a28acd6a0eb144523527fc058aeea681b7f04a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2087ff441afc389cb226e10896fa09b8a46bd332ac8a5a6e77378de458872982(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7e9d9f8cf7e7dfdac5ff724e693d093c8937f2568e08c02bf46780cb9d40a68(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d1a8acda6766541f4f5fa2ffbd19dd98baf5b67614bedc4983cee20a88738890(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f442b86d1fa6f8d942e9a37e546f52d93b12fad75f16ddc9cc0f347dd1523e72(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a13a4efc15baf3fad464d093e17fd35d7b8b42ae07e94a57e9611f82e2cd0937(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17386b83ccf8c9a7f602d153aedbde13a468a6cb206edb2659a7716211bd2c14(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a102c737e91c343f5aed22f4217184aac3fe8edb233aed5fb59d99f3e410ff4(
    *,
    pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
    redaction_mask_mode: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f1388fe7afb7ff3034f14fb3fb173fd52dce438f408cbf3e5e98b60bca176573(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6b7a98d5ea0bf30d39ecdfda78f368acc8676f5aa572c4ecc3d908ebc4583009(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a939d30a2b65cc2b4779956e974f39c551635f43e3b74888c0ced198d71095b1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c440a9182ad292065cf9086e4203d5872eb2af1847c2fb5e70ac8a617f75a4d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e284d8c584aff9c7334edb0f0e44f5c011dfbe6d4fb763677a10b4512c8d70e(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__92d2cd307251ba75855e42fe933fb0063c81806202974ba9acff77f3c6be3e1f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__324bae7e5d64f94ea743f6cef17dd693a1b0e4890af5557bfface858a63a75b7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationDocumentSensitiveDataConfigurationPiiEntitiesConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4ef15b6f34fe33148c4028243f7a09cbb3d7f5b3726045cb81f54d3653b1ae91(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c526da6fcad1c872a00503e6c96f52f6615e144cd999eb86bbd12522b1d614e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__67e43825d51ecb8d7e2f4be8101794da33783c0982201456305d63f0fe5f557a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f9714fb30d200bb1c4bf3c70efc6de079c58a6406b4fe2f1ae13b8b2e7acb938(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationDocumentSplitter]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bc3cf3ef21e314e2453bb114d9689401c18961d67ba372bccf00c94fe27ab906(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60342ec22ecdc5f54fbe083752a1b0aeaf0bb6d3387da76ac5dff89edfabe99b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__253128cc5bb39c8ace4119a4e1dcfc5fdae71c74f51359b17f91757d50e59a71(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationDocumentSplitter]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b17d043c7d72a81c15e3e5244989a7b8376b109c44ce067342b614a32109f439(
    *,
    modality_processing: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing, typing.Dict[builtins.str, typing.Any]]]]] = None,
    sensitive_data_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2a2144df010b6ae109fce6206f2c891b5adf728ec5db51f0587cb72074bc4b5(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2a030b12fb71f01e9aab6084e55abb68f2159259afad2ecee08debdec0a6e1ed(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__728c61e3588741e273f55fb6c0500a271ee0c1e836881f092ded3b3ca0fc1b72(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationImage]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__da1b18a4cfad86b852ca0318f7459b1b1809e49952adf665e965bc16edf5fb31(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a70226b34ff04dc88aa77496f41dc9176990b7a05a1435897af638700241d5de(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b694ed1b5697f84149035c0c1ca1b353afe9c771d97226cd97b9eedad0b286cc(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b4d0e7d845065f9f71151a9f884db7f865e0ae9e8bf902d5a71c5357a04bd29e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ba3bc035e9048054747a3c8f4744cc554c6351cb4386b79046f522afc99aec78(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11e69e8b59bd366b3ee723df0db68322585245d240a1fe777dbb642238b7f216(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__268bdd1167ead6c77e9e7baf0f0bdb20d25a3f3bde714fa31ceceae1e9fe97aa(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2a459f59acd77fd790ec0be8199d04537fb4947f779e48aedf1c1e9f8313659c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b5bf98d688e5b474e4292ab5d26e6cbcd1e9a1608ddb17b08af88e053e2eba52(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImageModalityProcessing, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ae6a1a73064b310c51577ab64b641075fc4ceac6bd50b89026f8194df78ea327(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d1b02dea41f1a874e91363f7c313e99a4d56a7d0f6ad9b66a1b30a62827f9a0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationImage]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1dcc95c12641a447ab6ce757d7962ebdb0a4497a519033306f9c0817e3422a77(
    *,
    detection_mode: builtins.str,
    detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
    pii_entities_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4ed444a2650baa178509b5f3aef1b9597147a2539a52acc912f1ef3c24a887ea(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d5ac2e6c2d6a19f6d10e12373fa04527c52f4c694f056b06da76fc3d6fdd7e1(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6895e626c7b1318c4101c8368c93e088ee7308a583e698fd5fb4f777a265337e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e9c869dab92bdde9e7dab94e915499e3cbae7a50a1a951db37f35e313bdb1d21(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bab8eed10a1b724633480fb0739cdbe1739eaa8b734e821849576d80b9e07055(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__885b852932f49df505b6b6682ba86595bbb739d9616d25ecf014445c3c57fd4c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83fb4e1b4a7426e76b97335ece499820e2785daa3ec3975eec258bd713c9353f(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__65bc7882a5a94205fba8bb94e51ac5c1152a23b4baa2189932b809194d568ae4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3923a1109a8061ade8846c82ab3719d3028af818821f2421b678ad5bc2fd8e74(
    *,
    pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
    redaction_mask_mode: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3e228f64c4f2551d2244c5346d2c011fb6984a052642d2b6a19c1e78a2e513f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__180f832c357443e1d12b9eed6cc01bd82a26286097c6bb78fe66c9aa456b1e9f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4fbefa2466a77ac1fb8c20001c0e9e20f9793b61efad6f10470ac49235f93ad1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55fce593d510c6cbf5c6b1228f820a2bb81d11d1f8b8485d509c2b7d18a09287(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e24ed40b62c1da5ec5936193720f7bcfa1dfbaf4092d0916a86878617787a5b8(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d28b7ff8de82573efc80337e529b55d8f849186a4d8d0601c5f376b41ec9050d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__80e597edf76409fc3f8cf388db62eaf96469be4f3135ca1a7e67da1e74c94447(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationImageSensitiveDataConfigurationPiiEntitiesConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f10db31a7d1bcaee282d34b3994d175824a9e96a92f855d585269c223f899fc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d940c73a7afc2f10221574de96cdcf1111342c2befe9cb111a4801b1414961c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dbab19ca5c933eaddc6df0e091856e53b08e946aa40f488f80674d848750d030(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ec492fae028e7a76f98be86dff602cb2b39cb4db98be82bf5cd2d2119d122db1(
    *,
    jpeg: typing.Optional[builtins.str] = None,
    mov: typing.Optional[builtins.str] = None,
    mp4: typing.Optional[builtins.str] = None,
    png: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__edc772c70f605d24ba4e4065bd477eacba1d6938ddd5c664253ca7ec209f90b6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4108ae5eb718b914e4054126aececf249a67f97d9c94b67b6b0c3f1be4981049(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__818f50d3a9725f6e0a9af362e94015ba7aa295e404509fa5827db3aa4434d61f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationModalityRouting]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb74a06c02955bf0ff14840d46d6fbabcaa206eefe1b3ef6e322b51a18c43eaf(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c992ffc275bb862cdacfc52b90ad844a8931c7878dd29dbb77760099bcca152(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5fcdc6c26c43ff1be7d8d9984f71a10705be66f02ea4d8b59d13bd21907f361d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f8c7bc01f776afacae401404ec60a38d2c218798e0b505bd91a90b17c8f03e3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c2c4a0b3dbd8fc905897de1f6ff2c2b005c3c57310e9adbfd04efd39ab0d792(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3eb4161fd4eebc3d8d8b9858c548e32376de7243acb6e2dbc8deac0e061e2618(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationModalityRouting]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c050a046e57af71efda124a9b22c79b6b25cb66feeec99a26e0d9ebd8656431b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f28c2aabe336b16144fa60b0a040ddf1692804b3faabb4245e33973c66c24402(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationAudio, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a1146a51fc13147034b7d822bf67712ad26b6fcfb7ba79d918045e0a6410fb6e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationDocument, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__57878497b395c2794932469c43868390a4c4f09c565bc169c444beecb0883c83(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationImage, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60b42a57d80208bc03e1623a03eca1d0a45c8ab553799768e067a94bb4f57ea9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationModalityRouting, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e468023c7ddc501ef41499bae1244eaed123d7e0a0e65991145fb4e5a7ae798d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideo, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8d6b9ce603b6a47f5cac0b73406bb2b6a0bbf3dea096ef57142bb3463ba9a2f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4ed7dfbea6c6fb129bea3bd14230152c06ed931e02fdea2ff5af5977e6f6446f(
    *,
    modality_processing: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing, typing.Dict[builtins.str, typing.Any]]]]] = None,
    sensitive_data_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5642ca92f8faeeac492eb7a77b8e79088e2a14c6d6019286e71e90838d7a099b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__391dca46f149f2330e012e68013b4eac47bc9914a799fd737796cf620718ab51(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1fb6ce9c4fe050c197d2e0bccfeb88dbd44982513b980b2d0d9de6370310669e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationVideo]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__34c312bb80d48261fe0ab56e3137a8f9ec1da475ccbd2d3c2baad20268242ce0(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d5a1e669142c81e527d7d2ff759c8a9ddacef6f37bc4b39154a0bce101fc21f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7ccf2fc8f655c1c6cb6b234218aeb273b519f46f0a46f4a7bd5da271969bd41(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd8af1d1ed406c0e3383bfc54bbe830a0fd4fc7c128406cc3dd3da4a85c535a6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__771fb3386264f676c65acf03e3490a2b1ab8535e3caf868a08174749022b4b65(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ea59dff83032a55b5ba21f094a71294965130e43f6727a8ff2d4cac04495368(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d6fee448e2d112bfaff30fddc83c3be33fc6e05c023fd14d5a719e9c44a77b3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55c0e4f63eab4474ea630045d1a1bc0ae7d6fd0657dc69a50a027080ff4ed800(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f98a9ddbd1d7c69cee446211ab2435faa1b9a50777796ae6d1b0dbbd68f0c836(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideoModalityProcessing, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a99b38cccbe264a8325c2ab5224ee28e06b78e37e324228f3f2838f939fc92c1(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__22b021d28c254a5bbe4973c80b94cb11949fc057adf3cb77c1e0b8bccd326978(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationVideo]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__90830e17aa4d7ede832a82f287a132e16e4bd93ec9e09683846662a4041ec357(
    *,
    detection_mode: builtins.str,
    detection_scope: typing.Optional[typing.Sequence[builtins.str]] = None,
    pii_entities_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f8e8fd10683ca11c1ffe6425248a9ffde77e76c3037b301ac92a068e0fdcf478(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d57de657fce4b833fe65cb359c8d60288cb4c1bb019909fd4c89daa093362ae(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1a0fa26293a02ed5b4e4b8d39b03ed0dd40834bfc6c27b388b1c32c014284e9b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__07b0f7ed62c380e677e88d026b72e577a223209e14ca811c21b5e2c27f814025(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b627701e9775c2fc456a8120365b1fff589709dc093b8bc33e77b6daaad0aa0(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f582ba2efd815d49a8098b4062d28757b1ed14f3d43fc688decb15e0b1c72e7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a0614c840551e6c94944ac4d6a1280d113fa57287d56e3593cd58a5d9117c027(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__54b60e56e1a63b97746eee07cc52339391872ed5fddcb92e0736ab839a7deca5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63ce000ed17d37ad8c41b1894aa5632a2cc2085abcf13309f7bc5d67765b3faf(
    *,
    pii_entity_types: typing.Optional[typing.Sequence[builtins.str]] = None,
    redaction_mask_mode: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cfebe0c37db8214e396b298bb12a701e97466735b20abe71c082b63daa3e59a4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7a940ef32168994c5023fb86620aab9b7025f5ecd1dfa7838f53976987933a99(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__91a6cbcb22503bc63ecffbc3e1360d5a7a53ff525abad3f70dc8e6abec7a6abf(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__90c4d091771402a6e41e3bc6c8fc5105a4c139f745a49860e8f63afabde3b8cc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e83023fbfe6c08bdd43c9cddeb60631d410f6da0cc47270d9f1878b94448676b(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fd5d1c0d31a0143e72f10d6635917d61c4e48c8136ffaff3748f6e734580c6fd(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__33d59c49d368f925d5d4a404ad87781a60eb3737fc668caf63dd0168215cad1b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectOverrideConfigurationVideoSensitiveDataConfigurationPiiEntitiesConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__709c6f9ebd7b349b2ac217656dd5e590ad5263ab0479122032b1245488643538(
    *,
    audio: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudio, typing.Dict[builtins.str, typing.Any]]]]] = None,
    document: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocument, typing.Dict[builtins.str, typing.Any]]]]] = None,
    image: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImage, typing.Dict[builtins.str, typing.Any]]]]] = None,
    video: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideo, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6add771d958bc190529db40d01ef1863515e958b697867e2b9b50b3b6dbb6db1(
    *,
    extraction: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction, typing.Dict[builtins.str, typing.Any]]]]] = None,
    generative_field: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__596ef90db0be5a99382c52fc303a8cab8c99f4a061aa25fa285f5b6fdacce4db(
    *,
    category: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3c9fd712dee23d7cb94fbaa809b45deabfbb488862b04c5f864ad4ce6e22650e(
    *,
    state: builtins.str,
    type_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a502eaa19e180351179fc6b5f261ac244cd8b89a27d161621c5aab2c6a694617(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__049c551821eb1d4ed7d1b21c47e90b8bda6fd52a2b58e0843f88df1220570641(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cbf02f56effbd54c3b6e751aab84cae72825b5e1660e82b89ea8808782a44f11(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1111bdcc848456abb39cf0c4522b1dd121d509ba5f9d34be3ef0c1b162be4486(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e2d95e561583d9c2bbcede910d5084aa94b84f51d8ff8a81c666f8d3ad4bb0c5(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__76e0aa02252362b8fda375b87a054c5ac88fffb4cda067cabb6ef4b4ce186fa3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__167d68a6ca6830b6796f738c8ce3fde9868965cca74396056564350c60b1ff24(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f0b63467b47cd7016b7d87a6440f8d1bc1232c34c72f10c86a271207b73b57c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a2f387fc1d6b6bbd8f08d2fa215d292c317050291e147c0a0fbd20066925bf7b(
    *,
    transcript: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb77b7f3104cc917791ea7bf3e5b7e924e849401292f7d87e0388ac464461429(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e8b84c0d34a5462595c28da21ca4deb73b69153f4f89165fcf5a1e058ddb96a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0668672cad0779201432d387b194c18e8ab12b09278c822e71d848ea35fcfa63(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0dd97c9b74f12d52ab2cffe2b81a1b405cd130871919c9e4f296660ca12b54c3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__061794e824aeee20e4d355d995ff0c3d85fa314016dd9c57d53e16916cce5c2b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__88f7b5e56e6ba955c171c779b183414f944aa4df74d3edceee155cf2bfc93bb9(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e9345bf00e65cff6616e9f5388ba5a3fb46d3618d1c9f2fbfb58806131a651f(
    *,
    channel_labeling: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling, typing.Dict[builtins.str, typing.Any]]]]] = None,
    speaker_labeling: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1acd55fb5bb2b2f7011ac13c35582799ccb73a5cc7c78728198e08edeece03a4(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__73875b6d007bd5bd6556b4c88648e6ddaf4b64c3ae9532315dd92078ed9e0bc6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__adadd6f4207c759d4f1e8ec95b116e08b2072481013cbf84fc6d54d622ed3821(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3c920918c7b94f2e402e106597206cdcdad28490024ba3c33079da9af77c92ca(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c40e27d1b5410ce51761ab45f37ea4fe0000acbb97a406c064120d1e88fe176(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__de9b1cb584adce108a5c6f3f920687a8776402bc07deb2a3198d7cb2673d6c52(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a75cb80fdf5847ebf965ab565d6ce3ce03c9d6f13070e6ef8e8a6b04c6551cfb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__344fec78da4e9e177565b0276b6df3202aa31862e50cc6f807b622e73dfafda6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c45e2167533141e348948fe7b7ece6bdcf42bc6d81fd66ae34e3aa7aa0e9a43(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8fe6efb44c721ed2d668730d4675dda94961a4857942f3abddb10455d9687fb0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3de7f0ba4558a4d859ef3c57bed8f4d3d256cdbb80d3f4d90cf289cf6c3deb43(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0aa4a19d9f6e25301110193e2f33091a7eca6522058b4409474b6eae3b4cfdfc(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptChannelLabeling, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5fff2734e759775e2e8804e49717d8f93b9c6a1e2093fffe0e8a4becca3ce21c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9aa675cabbe127d6df39f098f043f00df4bbb310cc8102c8c8b6133e255bec23(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscript]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b39b98894910af085441dfe045596adc25552855806ada54fdc0508127bc632e(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e92731474dabbefc625e29d8f2160c7a9b92b6a37f2b40d932cce7b08e76861(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__58127352e4e13ef455f73aad1a2fe9ce16a68704b21731ff29a38a394a6cf3ec(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d27fe73dd6f483dc4ca1877a451e51a643708cd62c42fc26498ded2f7352e014(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60bd635208c4c07034db8d99ace5d53159d46518d56a2f1ba4c9cadd6267d77d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6c9b4a90a72efe32fd25071f4e9d80c5ff1074e340d533fea8a0f3d1f1c37d12(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dae263fcbd93a97208aece4eb28e6d2ba7322e669a5b278655d39b62b284a12e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategoryTypeConfigurationTranscriptSpeakerLabeling]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__022398312d61b4eeafe0d1ff7e6dd86a013d53ad4e79f0ed1e0c24c8d1b8a012(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3148f86a461bfa55663b42e3db5eb4d134a03ab8ed20e0e6c938d5bf0971c67d(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__df7b79fb10590124960d25a2b4b10ebcb4f59b5b4bc132eb3287aed9b90d06ee(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__46437ccdef509114580feaaa987e739e27ec36300683157d683b48beff63010c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__903f536528ec7435ad56b8bacf36dff6fbdd81eca5dd19118c4c216b1f7f79c0(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtractionCategory, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d0deb80ad398054baa30376847cedfcd121656057a8e8143953dd8aff7e7a0f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__993b0f31fa72a27f7b5c1cf5c1a8439bc129c9c2f6ab60c95142f64e01edd8bc(
    *,
    state: builtins.str,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__16aee04550bf870fe11c2e4e96d2dbb6f2361f0bf35ca7119c1340e0e4f4b92f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4030e1a5152e20b5208d44c668f3dc4d8c4ba4d9757ef21d3b913adebf8c000f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3dff4967da7f3c7a5975f061c0fe020bd6e301f59a2f5c5c63c28302ef7c1fd6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4aa702dca64b375ccbe353d265403e78cd87b8a980c97c75ba85e2f39c634dc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__629f8fd927b6f33b09f039d05dae8c85381441bec8886760b5d407973aaec0a6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2148b213395a05a28625564286ee360829adf80b127cc52b9ec369773c1dbe2(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d5582b34f98985670a5545a9e6b03af3f5b647549a0065627fe81ab983c6fca5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__baacee5e1d7ee93a3bb70a03ac0d5bc03b62ecc9ffbffedd2951c2c4fca8a94d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb1199a6cba83fcedf643d9e1455a376a23d8546dc0051b2eae92ed0ff5ce2b2(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8741f43dc097a37756e43ac45a0327204806880c9c34dcebb3a956dfec2e316a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationAudio]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2fffb831b22ac1657875bb18c11e5bf9bcfc2924d9952be13221f9b8d1ba9845(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b4f3f5c313f802d38260fc5be639ae0bf6c6f1f4b725122f28e0696169ea099(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioExtraction, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__53115ced3a2df4734f9a3ad591d1b372695c10004038d707b780525092420876(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudioGenerativeField, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fecf98b8a4e34c2b1e1b0f57e142b9450174e96dba845d093e22b37ac3f22f0a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationAudio]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9e3876cbd94922f199a55eed7cf0acb499ff4ebacecc4408b4f6a1a99b45d7e(
    *,
    extraction: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction, typing.Dict[builtins.str, typing.Any]]]]] = None,
    generative_field: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField, typing.Dict[builtins.str, typing.Any]]]]] = None,
    output_format: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a2dc951362cb870e711a91fb498454f03baa492f3c557b23b093a4dec9c826df(
    *,
    bounding_box: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox, typing.Dict[builtins.str, typing.Any]]]]] = None,
    granularity: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__52f4cc0329b377abdd72f7d0e8e1c3db663fb3ea57f36922e030e9e38e09ce18(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3463977e1a456f669ffc5bf36a41b503f3cae7b7ddd52be18bb1d33b5b56a032(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ccdbbe9329a293ae538b4ee75a172a19f591b244b584639ed682cb36047c71d(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ad4e54a542e9cdc18ade050e869aecdf60de098fcd8c3affca10be99923f24c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__db0abefb322068a2b9424570d7fe612c55b12339a4d6875d65a64e70333054eb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c787d2a693389a8200b155a64feaafd727360c38b621bf4b26f888c65275137e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c5e982e5add966ff1fb8f5d75b40c6434f6ba7c3ac8d459c6599f6620df35e8b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa6d3fde0dd793ec9fe0194795f767c55b437adf7dcce6ef26f44ae4bf18887b(
    *,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0926153a3edc6c9fe9b77282f07f14b6025bc78072e08813da67233fafc3a8a0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6e8d6c529d65d728475fffd8a9a603bd7d135d5e99483f8643999f71abcfc6fe(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26ac463a99b22b420ffb92704528bbbfd0f2565d4c770f810b8b8e77e9e9ff87(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__61b86f191e72bf82308d7da206696c51388faa97858c1cf54c2a1636b943d56a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b7359d85dba1ce49d609553f0612a21bbf789c8811d02a4a7bc22056fb2ef48a(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e0d59515abba8c72eb34675ea9e3962f7ba2b5fb6d6db92c505a27c207d376ea(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__065dfb68a39f2b2349b14a484e72cd6b38343d27805db55d9995b8c9937a81e8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7702bb3fc35b44936842f186e05c686a3fdb3f5cdea7272412bd231148971671(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8a70befe3f1350194bcefba731309a29e32c1438ebb367ed8d5637f99ae0545(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__977c3b1d6ab80ef1f098e0189a17d309642580d324ebcd520153e43701b61b6b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c4194ca6e5cab3cc55ee5597a279af74400fcf69c94109e4b33cee417594af4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionBoundingBox, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__626bbbe9999282c222b97ffff7cbfb4f6f7cdffbb70bc588652498a1232767cd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtractionGranularity, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b0f5dd6bc0339cfbd646dfe2a55a4a629a25d71685c1cc855887fe61926af96(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02412c1d1c218d14a17379f45c57de32239c5e488bd9b5902f3a2cb6b3c905dd(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__640809615b997bae52646376ae9864223741ec5f19b10aaad2253e8d3c1bdfc7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__219f1bc0ff2a15386731405a8dc96255421dbeac410e051fb196c03aae30fc94(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__21fe60360ed781961551b4d80b3287a02cb992953d42cd69d5e465d72ebbc5fe(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__36e7d60fc14b725aabd590cd01125ec785b7753901c30a959763473459cfda82(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a9c171483097e1206a433bbec0626cdb8485297d79c82ad1f840369ef9720003(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__24afade03b1a9b60a593ae7e7d3827ef78f8ec93499abac567ee7a223bd89c41(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f50d7545c8b79e9199f91c0d0b7498165faf22a7ff2bff565a44b2e03e1ba6a6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6616895fcc95b347408b7d9e0026d29ce987afa85f423797f83ad5b929889d27(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3197856e0c01d4cece9e13db91225f2b7d08a84c5c42c1e3238c46d986f98001(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocument]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2fa56df7d754b389e224260923d9d7afb63c4c0f19f0d664e457123c018d6899(
    *,
    additional_file_format: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat, typing.Dict[builtins.str, typing.Any]]]]] = None,
    text_format: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6770dd0563d79478f21a514fb15309779a9834b82c6df5be19b0003b7925262b(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f8b3bddada73c1a0bfdc6cf9b1538b0abc2b0043922e309af70111f09c01b3c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d6f521b93a0fc4af50ac3fd4e8c486eac93c686c8e72cd1ecdff242b299d7a4(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b6fab076989c52ddae5da3105e67ffc2853206bef9be19ac8f7b549f5943de8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b302ddab6be01bd8b4281cac5778e7196a289001d8d8f7f37f4c38dc6c729c70(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ca4cbaba3c62bb92c3669dec94777d13d258bad6505fd09b7018bc4fd426503(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3dfef9d4bdf86910105e9ea5bbf40f21678a1b894ffdb47eaa7ab80fabcac0ea(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e2c6c74b0f5f217d7be5c8693190bb71b2ae800a1aeee1cb318804fc9f8a069d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00a096fdb7f453b2363d5304f8345a0b96162b2db9065f3981b1fd4eefb6066e(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5a4ffdc0831949b9a5c7c0a8f68b443c7d4987c491d6574946ed714ae0a7462e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9e4d85c8e63a8743a468e5e0aa1957432079336e5958f07fde97d0d1eaf0736(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__46b1804dc447be765c4b9be8984adf473d6d2f55c4120653e0327b760a9146ac(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatAdditionalFileFormat, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b0f08c0f3e5bc5dbb887b343fdef9e3a9c2b3885a370e7d92b5701c88e049b28(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0dd0866a25003466dbab7391b46c1c0dc10160c70ee2ef72a4e5b43dfbdfc3d1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__de333e49f607870d46da186b0cdf24fefc2f1007979c8e34caa41669ce7e18e6(
    *,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0766100f8b44cd3284a6225bc6944184745727ce4aaddcad908c42a6314e0c14(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__47b8320b0594263f9320849cbd0cdc623a7434767c8ab7e3bd01b88b4b5d7eb8(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ff85fcdbd01cc8e920781fbbe591aa8e496400b170e16125170e86499cd9de46(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0904cb6d5393e388adb3684e5483b00d86ca7939164af3a6d8daea5c368016b1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6db45308e780e5859df3c88b0275280bd47838d5bd9f8b34fdd9eae7953129b6(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6473e7d2b5f32474c84252dc8a6352abf00c7d9457848bdddcfe8b49af8dd9c9(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormatTextFormat]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__51ab79caa4b30ea08a927b050e0d8961407cd1ca1895488430baa08a66f7fbae(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa8f8046af1d90c01bb3cf250e8d8ee0bd2f29b7116a50024735de395f1eea55(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentExtraction, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a336f8c95a65d47fd45ad0cd921c1626fd713a7370fad953ea520a440c2e91f6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentGenerativeField, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f4766a1e82879bf893d70009e6b66e37a2f6db6b980587dc556c0ca1e21131f1(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocumentOutputFormat, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e10068f9b3697524214052d38734376bd204874ad00114ab88bebd8362408127(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationDocument]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a6c6745ad31ec26386e3c05e5605d5a844517756399037f572a13be6a4f46086(
    *,
    extraction: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageExtraction, typing.Dict[builtins.str, typing.Any]]]]] = None,
    generative_field: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9703784f0b7e9ca1cdb3b41239d223d179c88acae7b4fb2d959b0023e1a19ad4(
    *,
    bounding_box: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox, typing.Dict[builtins.str, typing.Any]]]]] = None,
    category: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__110ff784ce47edbc78ed3f7e9deea98bc7a07dda5d392cbcc077d3270b722cc1(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2ec47e0666f705ee8a65871cc32a1a79f73b73259bdd5996c91954386dbdcfce(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__64990a86057bd4b9fbc5edbd7b248968710df971effbd76709d05935294d3898(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b1575150199531aa14cfb627c2c64fabddaa5177765d78e1ee0019363a760bc2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__52380d0c05d682036208e05a2601227f4e76a841594188c0c2179d1571c49714(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cda965523c8ebdddc9580299f6b429c5300a5fdf84842bff4776e8b77b4b56c1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a93d64dc9b391329c62a522171ea9bc2c3159c4de0cffbb8fa73ff137d8c695(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__415f06f44ad299017efbec44dd754f1a005aecfd7d5e55678159ac0810d6b213(
    *,
    state: builtins.str,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__addcbd8921016ae4471ace779d91ab445d0863d770915995d19938d81be44a51(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f61fe442b3c7ddac0da84db473c12f1246f987320751557a4cea53bb93605dae(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__34ab2a0f8bb7d70c17ae70a8c364cbc3e018798cc7ca567a9f45d93f12809acd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e79b36d27a8125813e7eb0b41b726efd10e9973729663ca3cc763a6d5a43e2a8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__089f9234c04b100172612e9a2a4a5a9084e5581bab63a4b567e57c2f62013bee(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4b6ee28bf3630aa005e47dfa6b7c364ec2e3256c094a00f72d872f592f1247c3(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9e7d9c429961720d45eebd9dd5d9e4611aaeeadaee068d2659fc7bc42712fbe1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cc5affbdc5e62059781001b4cd9663e82165d895f493d4a6d5112c7fe0a7313a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6c93cd630e9293d75d69a4b55c7e86d3324994f3c57c11d4f040a89445a38ea1(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ef7c7970c1082aca25721609cbc89127c09c730d20a066f7640815f0194fe7e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationImageExtraction]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a1efeef4b2d5ad9e5206c853debd71dd88d202baa2ec3dbf636d5d266b41921(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b600a7adee2cff14491dd96e6bc7a757f11df63226c4ffcec37b49b044daa23(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageExtractionBoundingBox, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d836a80863c551171a5b6f8d38dcfdf39d60fa60864ae4f9fbc90e2320e495f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageExtractionCategory, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3fc1d7c36672509743899af3cc482db38d63d9d4929b04bc94eed7f407b518cb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationImageExtraction]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5e341e1f66c46f135a43a4ee457cc7b52855d4cc678888ec8e0ebbf696f2098a(
    *,
    state: builtins.str,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1a1d25d39e4587a2f8edddc6ff9683328b3e661f2ea773a81150c8d1623e8092(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d1dc16231eaf62e18b26683e114427079a01b3cc5938b3f6a46f9b00dc2513b(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f176fbd7707a6c32a69979f1184d15c2568815f1fc6bc67129526639ee746af(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2fe0df7a5a128e271ea2272502b31a52e22671fda9f2a825997ed208752772c4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c1b749ffe6ef376c21c3e7bc47e8d9af7db2ae77061f26a765ee892fff3d4dc6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d8abdb70c3f0600d9e06919f9f24c86df895dddf3e1ab6c50d5c33ebf0e44bd(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee454413eace134c9e4344c1629554dd33d5e1969cd5064d909678d2559a1f3b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__575025a9709cb5aad022bb4e38e2e64547b1c7f3343cdcd86dcef6ee6668ab66(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d49c52b8db38fb377959ea42ad386ffb27febcc128be96885eecda1504a60639(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2e56a7ec3c7c886b01c33d3c99c32b3f192c55efe376f1d8ecf7c6549a5da38f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationImage]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb61b1a3b4b4efb3b4efe476928f26132bc5d2b230c0e85fa11cdf7210d121e7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8235d482db24e57b48eddac42b8f674cabd1e795d36950bbb7a8f2bd60e7744b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageExtraction, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f891abbe9817da52749214f99e9b3f9600bda9b71389c3d8c3db866ac7f0a6d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImageGenerativeField, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__198e06d4e6775edc477d84f44705eecfbfb3a7c2b3ed3beebbab9c7631c8e131(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationImage]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__27623a0df5313c15a30cd0c35925dafe746b2319951fae7919dfae24b280462a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d41c518da8a18956446ca485a8d2dba03b4c38e78e01c3c6238b8bee92929aaf(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__615ce3ed801f20d5dbf8bb709a4c8a8959308a2d5ee41c693816b8f00fe2b436(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d1ad5f65f9d5eeb3a58eea721aea153a219a28d4e0cf4cdfa28f9c4deebc8171(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb72b4da64b418db086481440b6bb8d1adc9d213e68268fb5bb0109693a8885a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationAudio, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__77e102e07b1d874f80d5ff87e7bd4c938e81305e71400e5fc52a68a54e887ac9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationDocument, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__258e452fecd6b56e6362f2ebf03c4ccaa59cae0e4ae30455e1c6e59c90ad5411(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationImage, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__843d3fb7cc1d7e73d7a02cb513943e9b2071ab0fcbf7cbea686c0b1de1285829(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideo, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93e0f1f1d5095b4fa18c586315ff27cab9f03a3a4c577eb6773e4e5af6682d34(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__577fa2b5e4ee8c2679b7f3086f1555fcde9576cb8ba2e2f2897a89e8415a170a(
    *,
    extraction: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction, typing.Dict[builtins.str, typing.Any]]]]] = None,
    generative_field: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__38580cfdbdd9fba88e1c46ed6d19f64f732744a24eb27cc5acbe72600d27bffc(
    *,
    bounding_box: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox, typing.Dict[builtins.str, typing.Any]]]]] = None,
    category: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a38b8ecece2072fae7af7aa43f3bc66914bc6d04e3a4387667c41eeadf7c612b(
    *,
    state: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__328e0316336f2e3f21c9dfa7a49896ea5472ce7e888c6a9b8b3dab2895252528(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8da09c641bd07dfdbd144545861ab192d146841987e74576caad7404cd62c330(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a6b3d94f5d21b8de811e0afc687b5b86b9ab57e0a8638c2ea2fffc302a77e147(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63c4acb1885828abe3e7abc0f423631ec5b2c6c6a1b842d1e25182427b65802d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ecebf1c4e727d61d935e4065ed9167e47b6ed3bab3c5794d72eb778a9c18b872(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d94476d599bf11bf23c94c27efc8593b065fe9225502200efe79e696d162c616(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa0c549e51cd0831a9af3d2906f2c9ff4ecbefdf881a1561f4ee164dd05c57ef(
    *,
    state: builtins.str,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__214890f3f404df25d72e4cd0ed407d0aa1502507632679e12a2a623bd79c50c6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b6514bd4073696d66ad929fe106d3665f0279376ddbc7b1967bd37c3814fa163(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__be1fd1540269292c945014bc15a3a00b821545e59f02a56df547295f9b7765a0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8fffdf30d7a6797d1fd3f96672c026d4158889ef4c7812336e3585f90de36280(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ae93ac66e17b7f45d8e2c2c33a8cabac16b3ce11cde9e229093604d61d939f7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b18faa690307e7d7ae8f698e84af1afb4dca536571e4ea757909351a299e6b2(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2bbaa137ccd987ccb25a77471179a33fa33f53ea3372320ed38e558feeb842e9(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__43b69480d1f0c33e64b1c70431fc1d711155b4713edee5797e350356f11f9dcf(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__75869e619fffa809e8a83fae783928efae98e16bfc21f00e6284f41bbffcabaf(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ab523309508581e128ef3e4d02bc8d235c705c3842c8b9a3fac21b4e339dbd7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__550839b543c841472a5130d7cf993a707c4abc16d84044ad337c07e76de82e0d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3c51d44d3221800d3d48e5b3841710f49173364332d7e77f12fde2e0a1b1fdc(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionBoundingBox, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d1e42584c1f98b99894ceb273ccca3d278c330256c43df1ef71d062935790a8(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoExtractionCategory, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a17d73309e3c278093ae377527b8d51024a829af96a3ebae826d26d7c4b2892e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6fb364982df86538b08085eb3ce250962100711b8313f22669cd26478aa22d82(
    *,
    state: builtins.str,
    types: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1704ac32d59163648455cc07c0102dc5b95254b18474dcbe39d4a1021e40f16a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3ead0d44e0fd9e2c82fba463ff2428f907ea30e86c29eaa0a70a575188eb6b92(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a3f5eedbe626adf7593b6fe6bc9e02cdab7655ed29984702f67f5cd3e96bb94(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c87665d34dd9d1c24caf325c13b2f51ebe6633f4e1983c3cb37b854fd7990477(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__135d3d5579c9ac37ae43c13b1e155a02d367264ecdb02827756877fe7240f56d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__691c001e8d9d68ae5b268153aa91ae33ca9091a6572400d941a755590e3fb390(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2ce5eb5b740e1c31117e15b4a8d9d9e3c97dda21e3a259b1faf1175919eaf54(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__114ad3e4e1d70c851b872be92cd5ae3fea2ac0210f78d566b4fb772b0183d868(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9ce7576e4b2af069ad08207f7842719a0d431ab20b8e70180a54d59e316d04d(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__683ca72858b241dce3634b01ba353a30a677d1e6da20015d2b147650e8a1e222(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[BedrockdataautomationProjectStandardOutputConfigurationVideo]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a18f8c4996dadd4130e92a717970d30ad6688caa845592bc6137b82db0bbf0a3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__af40ca89fcdcce7752bf5c3e6e5ee6ff18cb3b72bfe20f752d2a86f6565c8feb(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoExtraction, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1be391124a1598a0dce12c650654444c25d33a141b94f8a80f9f1a7218a08393(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[BedrockdataautomationProjectStandardOutputConfigurationVideoGenerativeField, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d0e6f906a735e49da48da18016e0e7592b42b7d7677efbe79a670d78c3c8b53e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectStandardOutputConfigurationVideo]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__753653c65aeb65c71ec47352d3e088bdd92bfaba0e633943723258b6119d1909(
    *,
    create: typing.Optional[builtins.str] = None,
    delete: typing.Optional[builtins.str] = None,
    update: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ea8c214320f440a66e0cf0fe88bd6f6c044e30456958ca838185dfde2d984d7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2daddb0edb567e9efd33ef0caebea229062a54f240b15fb8e2ce8d2b6bc163c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e6162ea792e9b7ba9a349f93a905000ec035a64877177e35fc4a8ea5cbe6dca1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e6c14fd127d6d095ba171beddd2c191cefd75040471cdfc3bb4c8eb896112a72(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f3a1fe4fc1f22fd5d9c0ffb1fcd31a2225c0a31b10ed53d65d8a51420a35c33(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, BedrockdataautomationProjectTimeouts]],
) -> None:
    """Type checking stubs"""
    pass
