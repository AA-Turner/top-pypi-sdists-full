r'''
# `aws_sagemaker_inference_component`

Refer to the Terraform Registry for docs: [`aws_sagemaker_inference_component`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component).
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


class SagemakerInferenceComponent(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponent",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component aws_sagemaker_inference_component}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        endpoint_name: builtins.str,
        name: builtins.str,
        deployment_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        runtime_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentRuntimeConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        specification: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecification", typing.Dict[builtins.str, typing.Any]]]]] = None,
        specifications: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecifications", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["SagemakerInferenceComponentTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        variant_name: typing.Optional[builtins.str] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component aws_sagemaker_inference_component} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param endpoint_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#endpoint_name SagemakerInferenceComponent#endpoint_name}.
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#name SagemakerInferenceComponent#name}.
        :param deployment_config: deployment_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#deployment_config SagemakerInferenceComponent#deployment_config}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#region SagemakerInferenceComponent#region}
        :param runtime_config: runtime_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#runtime_config SagemakerInferenceComponent#runtime_config}
        :param specification: specification block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#specification SagemakerInferenceComponent#specification}
        :param specifications: specifications block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#specifications SagemakerInferenceComponent#specifications}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#tags SagemakerInferenceComponent#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#timeouts SagemakerInferenceComponent#timeouts}
        :param variant_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#variant_name SagemakerInferenceComponent#variant_name}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c8e634987e71d45fa7adb13968d33698a4336433519aa018bc745e720fa32d6)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = SagemakerInferenceComponentConfig(
            endpoint_name=endpoint_name,
            name=name,
            deployment_config=deployment_config,
            region=region,
            runtime_config=runtime_config,
            specification=specification,
            specifications=specifications,
            tags=tags,
            timeouts=timeouts,
            variant_name=variant_name,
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
        '''Generates CDKTN code for importing a SagemakerInferenceComponent resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the SagemakerInferenceComponent to import.
        :param import_from_id: The id of the existing SagemakerInferenceComponent that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the SagemakerInferenceComponent to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5dac0a2d280e3f5406c7260ca876760820b5ccc2e8f8c96cf11eca18366ddfdf)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putDeploymentConfig")
    def put_deployment_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f3d3521a4673087a86b510ba52f06155b435d5aef02c565f899f4f7e9eca92ad)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDeploymentConfig", [value]))

    @jsii.member(jsii_name="putRuntimeConfig")
    def put_runtime_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentRuntimeConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c61eaf139a45d5eb9b0f0508fa52f9c2f45703bef6fa7aec0507c059a388a250)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRuntimeConfig", [value]))

    @jsii.member(jsii_name="putSpecification")
    def put_specification(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecification", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a7eca503c99a77d91a5746270b5842e87d8ff9a89b5497f0c10bc9ff5c0d86af)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSpecification", [value]))

    @jsii.member(jsii_name="putSpecifications")
    def put_specifications(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecifications", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bedd58fcb2c241384ce9b6261c77fb5593c036f2b05800bdfedac809c0323dd9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSpecifications", [value]))

    @jsii.member(jsii_name="putTimeouts")
    def put_timeouts(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#create SagemakerInferenceComponent#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#delete SagemakerInferenceComponent#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#update SagemakerInferenceComponent#update}
        '''
        value = SagemakerInferenceComponentTimeouts(
            create=create, delete=delete, update=update
        )

        return typing.cast(None, jsii.invoke(self, "putTimeouts", [value]))

    @jsii.member(jsii_name="resetDeploymentConfig")
    def reset_deployment_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeploymentConfig", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetRuntimeConfig")
    def reset_runtime_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRuntimeConfig", []))

    @jsii.member(jsii_name="resetSpecification")
    def reset_specification(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSpecification", []))

    @jsii.member(jsii_name="resetSpecifications")
    def reset_specifications(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSpecifications", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

    @jsii.member(jsii_name="resetTimeouts")
    def reset_timeouts(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeouts", []))

    @jsii.member(jsii_name="resetVariantName")
    def reset_variant_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVariantName", []))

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
    @jsii.member(jsii_name="deploymentConfig")
    def deployment_config(self) -> "SagemakerInferenceComponentDeploymentConfigList":
        return typing.cast("SagemakerInferenceComponentDeploymentConfigList", jsii.get(self, "deploymentConfig"))

    @builtins.property
    @jsii.member(jsii_name="endpointArn")
    def endpoint_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "endpointArn"))

    @builtins.property
    @jsii.member(jsii_name="failureReason")
    def failure_reason(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "failureReason"))

    @builtins.property
    @jsii.member(jsii_name="lastModifiedTime")
    def last_modified_time(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "lastModifiedTime"))

    @builtins.property
    @jsii.member(jsii_name="runtimeConfig")
    def runtime_config(self) -> "SagemakerInferenceComponentRuntimeConfigList":
        return typing.cast("SagemakerInferenceComponentRuntimeConfigList", jsii.get(self, "runtimeConfig"))

    @builtins.property
    @jsii.member(jsii_name="specification")
    def specification(self) -> "SagemakerInferenceComponentSpecificationList":
        return typing.cast("SagemakerInferenceComponentSpecificationList", jsii.get(self, "specification"))

    @builtins.property
    @jsii.member(jsii_name="specifications")
    def specifications(self) -> "SagemakerInferenceComponentSpecificationsList":
        return typing.cast("SagemakerInferenceComponentSpecificationsList", jsii.get(self, "specifications"))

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
    def timeouts(self) -> "SagemakerInferenceComponentTimeoutsOutputReference":
        return typing.cast("SagemakerInferenceComponentTimeoutsOutputReference", jsii.get(self, "timeouts"))

    @builtins.property
    @jsii.member(jsii_name="deploymentConfigInput")
    def deployment_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfig"]]], jsii.get(self, "deploymentConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="endpointNameInput")
    def endpoint_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "endpointNameInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="runtimeConfigInput")
    def runtime_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentRuntimeConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentRuntimeConfig"]]], jsii.get(self, "runtimeConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="specificationInput")
    def specification_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecification"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecification"]]], jsii.get(self, "specificationInput"))

    @builtins.property
    @jsii.member(jsii_name="specificationsInput")
    def specifications_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecifications"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecifications"]]], jsii.get(self, "specificationsInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="timeoutsInput")
    def timeouts_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentTimeouts"]], jsii.get(self, "timeoutsInput"))

    @builtins.property
    @jsii.member(jsii_name="variantNameInput")
    def variant_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "variantNameInput"))

    @builtins.property
    @jsii.member(jsii_name="endpointName")
    def endpoint_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "endpointName"))

    @endpoint_name.setter
    def endpoint_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2eda48bd9d64c9fd4c766589ee44f985b2ea0e65e9355cb69b4dc7b98cfaa21d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "endpointName", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ae5accbb838fa545790dc8061dd24e72378206a2e5cf0f6ca0b101ac3c0c9070)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b6d343619e3b65a90852f5dbadbd638468bfcb433f48eb1d68b3de0fafbbace)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bee112bd6c5255b37d3e8cbb306f27a07ec67ec03dabfe18f1ee6312ca954ac6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)

    @builtins.property
    @jsii.member(jsii_name="variantName")
    def variant_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "variantName"))

    @variant_name.setter
    def variant_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1170ef25c963bbcb7be1fd44c9156a223dfc0a0901e19876d3f150f19c15ba01)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "variantName", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "endpoint_name": "endpointName",
        "name": "name",
        "deployment_config": "deploymentConfig",
        "region": "region",
        "runtime_config": "runtimeConfig",
        "specification": "specification",
        "specifications": "specifications",
        "tags": "tags",
        "timeouts": "timeouts",
        "variant_name": "variantName",
    },
)
class SagemakerInferenceComponentConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        endpoint_name: builtins.str,
        name: builtins.str,
        deployment_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        runtime_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentRuntimeConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        specification: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecification", typing.Dict[builtins.str, typing.Any]]]]] = None,
        specifications: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecifications", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["SagemakerInferenceComponentTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        variant_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param endpoint_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#endpoint_name SagemakerInferenceComponent#endpoint_name}.
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#name SagemakerInferenceComponent#name}.
        :param deployment_config: deployment_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#deployment_config SagemakerInferenceComponent#deployment_config}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#region SagemakerInferenceComponent#region}
        :param runtime_config: runtime_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#runtime_config SagemakerInferenceComponent#runtime_config}
        :param specification: specification block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#specification SagemakerInferenceComponent#specification}
        :param specifications: specifications block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#specifications SagemakerInferenceComponent#specifications}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#tags SagemakerInferenceComponent#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#timeouts SagemakerInferenceComponent#timeouts}
        :param variant_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#variant_name SagemakerInferenceComponent#variant_name}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if isinstance(timeouts, dict):
            timeouts = SagemakerInferenceComponentTimeouts(**timeouts)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e27bdfdc037bcdb8e5ea404eecf1745a15550d95234e86f2654bf7086e912fa)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument endpoint_name", value=endpoint_name, expected_type=type_hints["endpoint_name"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument deployment_config", value=deployment_config, expected_type=type_hints["deployment_config"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument runtime_config", value=runtime_config, expected_type=type_hints["runtime_config"])
            check_type(argname="argument specification", value=specification, expected_type=type_hints["specification"])
            check_type(argname="argument specifications", value=specifications, expected_type=type_hints["specifications"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
            check_type(argname="argument timeouts", value=timeouts, expected_type=type_hints["timeouts"])
            check_type(argname="argument variant_name", value=variant_name, expected_type=type_hints["variant_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "endpoint_name": endpoint_name,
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
        if deployment_config is not None:
            self._values["deployment_config"] = deployment_config
        if region is not None:
            self._values["region"] = region
        if runtime_config is not None:
            self._values["runtime_config"] = runtime_config
        if specification is not None:
            self._values["specification"] = specification
        if specifications is not None:
            self._values["specifications"] = specifications
        if tags is not None:
            self._values["tags"] = tags
        if timeouts is not None:
            self._values["timeouts"] = timeouts
        if variant_name is not None:
            self._values["variant_name"] = variant_name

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
    def endpoint_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#endpoint_name SagemakerInferenceComponent#endpoint_name}.'''
        result = self._values.get("endpoint_name")
        assert result is not None, "Required property 'endpoint_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#name SagemakerInferenceComponent#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def deployment_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfig"]]]:
        '''deployment_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#deployment_config SagemakerInferenceComponent#deployment_config}
        '''
        result = self._values.get("deployment_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfig"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#region SagemakerInferenceComponent#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def runtime_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentRuntimeConfig"]]]:
        '''runtime_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#runtime_config SagemakerInferenceComponent#runtime_config}
        '''
        result = self._values.get("runtime_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentRuntimeConfig"]]], result)

    @builtins.property
    def specification(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecification"]]]:
        '''specification block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#specification SagemakerInferenceComponent#specification}
        '''
        result = self._values.get("specification")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecification"]]], result)

    @builtins.property
    def specifications(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecifications"]]]:
        '''specifications block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#specifications SagemakerInferenceComponent#specifications}
        '''
        result = self._values.get("specifications")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecifications"]]], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#tags SagemakerInferenceComponent#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def timeouts(self) -> typing.Optional["SagemakerInferenceComponentTimeouts"]:
        '''timeouts block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#timeouts SagemakerInferenceComponent#timeouts}
        '''
        result = self._values.get("timeouts")
        return typing.cast(typing.Optional["SagemakerInferenceComponentTimeouts"], result)

    @builtins.property
    def variant_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#variant_name SagemakerInferenceComponent#variant_name}.'''
        result = self._values.get("variant_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfig",
    jsii_struct_bases=[],
    name_mapping={
        "auto_rollback_configuration": "autoRollbackConfiguration",
        "rolling_update_policy": "rollingUpdatePolicy",
    },
)
class SagemakerInferenceComponentDeploymentConfig:
    def __init__(
        self,
        *,
        auto_rollback_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        rolling_update_policy: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param auto_rollback_configuration: auto_rollback_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#auto_rollback_configuration SagemakerInferenceComponent#auto_rollback_configuration}
        :param rolling_update_policy: rolling_update_policy block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#rolling_update_policy SagemakerInferenceComponent#rolling_update_policy}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e2d89ee8d0c085ca2ce4caf63a2037c542cdf9516d2ff46b25940c6864511dd)
            check_type(argname="argument auto_rollback_configuration", value=auto_rollback_configuration, expected_type=type_hints["auto_rollback_configuration"])
            check_type(argname="argument rolling_update_policy", value=rolling_update_policy, expected_type=type_hints["rolling_update_policy"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if auto_rollback_configuration is not None:
            self._values["auto_rollback_configuration"] = auto_rollback_configuration
        if rolling_update_policy is not None:
            self._values["rolling_update_policy"] = rolling_update_policy

    @builtins.property
    def auto_rollback_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]]:
        '''auto_rollback_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#auto_rollback_configuration SagemakerInferenceComponent#auto_rollback_configuration}
        '''
        result = self._values.get("auto_rollback_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]], result)

    @builtins.property
    def rolling_update_policy(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]]:
        '''rolling_update_policy block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#rolling_update_policy SagemakerInferenceComponent#rolling_update_policy}
        '''
        result = self._values.get("rolling_update_policy")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentDeploymentConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration",
    jsii_struct_bases=[],
    name_mapping={"alarms": "alarms"},
)
class SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration:
    def __init__(
        self,
        *,
        alarms: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param alarms: alarms block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#alarms SagemakerInferenceComponent#alarms}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e25c2e9cd6447339964173d3aa2e37108135bc2550cbd29c14975970a3268a50)
            check_type(argname="argument alarms", value=alarms, expected_type=type_hints["alarms"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if alarms is not None:
            self._values["alarms"] = alarms

    @builtins.property
    def alarms(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]]:
        '''alarms block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#alarms SagemakerInferenceComponent#alarms}
        '''
        result = self._values.get("alarms")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms",
    jsii_struct_bases=[],
    name_mapping={"alarm_name": "alarmName"},
)
class SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms:
    def __init__(self, *, alarm_name: builtins.str) -> None:
        '''
        :param alarm_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#alarm_name SagemakerInferenceComponent#alarm_name}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f667328f8a066882a735be489430311de4907756e28d8ff37dfe37d819236c37)
            check_type(argname="argument alarm_name", value=alarm_name, expected_type=type_hints["alarm_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "alarm_name": alarm_name,
        }

    @builtins.property
    def alarm_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#alarm_name SagemakerInferenceComponent#alarm_name}.'''
        result = self._values.get("alarm_name")
        assert result is not None, "Required property 'alarm_name' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsList",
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
            type_hints = cached_type_hints(_typecheckingstub__6ed7c4ec43adce946e81cec0a055eac0b2e84f3817f27b348b84694484871dac)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fb7e1d06bf4eab4974910ac9211c0bdc89bb47164f81e6ad544c4d15eae5c0e9)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ef3643d72dd2285ce89c87aeb864bca84e0cf23418e05f0dffd12cdb431dd536)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1af1780f4d4a707bd102b66cc9f91031ce94d13e5abff404574b30b64b323bda)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="alarmNameInput")
    def alarm_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "alarmNameInput"))

    @builtins.property
    @jsii.member(jsii_name="alarmName")
    def alarm_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "alarmName"))

    @alarm_name.setter
    def alarm_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2cf2f1656cf3a78a1d2df5dbe95dacc42e50470681fa0e77a965fbca49e18c30)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "alarmName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__43a1f5f0bcd8363c067496df5ce2a348c0f6412c58405e21532db77c361ca0ec)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__a14e2a595793633ec6acc0ab6bd71f10da9b9cc712db78a98fe3d4aba058926b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__475a82f7a47478b9993ff7c690818fe9a13acf61c5083f7ceb302ea92d4f5478)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__823e94e2f35075944ae58cef28b0e9fd19ea28c771feac925a5c7f94c6fdacf7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__294afada4a89a805dfb2aa1e3ddb1ca822d953b94d18d889efa79ace48533720)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAlarms")
    def put_alarms(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9ac38c7172f6f14c4a81a1dc222d58e4c16c370ebad5dfa3e87e838f2fdc24fe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAlarms", [value]))

    @jsii.member(jsii_name="resetAlarms")
    def reset_alarms(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAlarms", []))

    @builtins.property
    @jsii.member(jsii_name="alarms")
    def alarms(
        self,
    ) -> "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsList":
        return typing.cast("SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsList", jsii.get(self, "alarms"))

    @builtins.property
    @jsii.member(jsii_name="alarmsInput")
    def alarms_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms"]]], jsii.get(self, "alarmsInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__271d93977e22f094030466e21fd84046a7ea1f7183c8c1514457b6342ce4b5b8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__996e74c78952827050204bab985994d98214bacdac05bd3c9490d1c628b01133)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentDeploymentConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d46830384f400b2ba80c8dede845bc52cf8489c8e9194b62d658cc6759a31308)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentDeploymentConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__053c88cc21ea7de9adf02670b86d98d2d15293ff6f1379de018373c740b0a33b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__11b4791eb3dc9b5f67e0921435d2e17e70c5f74d9e2e8a02be59f89186d4f6dd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAutoRollbackConfiguration")
    def put_auto_rollback_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__14922d53a793cbc67b55f7fc3a4082509cdf57cea6f19aa057fab910937d0088)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAutoRollbackConfiguration", [value]))

    @jsii.member(jsii_name="putRollingUpdatePolicy")
    def put_rolling_update_policy(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d86165494128d8670cd0cc2da9d00d6a14769df44f1202ada61000b4b0e3c309)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRollingUpdatePolicy", [value]))

    @jsii.member(jsii_name="resetAutoRollbackConfiguration")
    def reset_auto_rollback_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAutoRollbackConfiguration", []))

    @jsii.member(jsii_name="resetRollingUpdatePolicy")
    def reset_rolling_update_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRollingUpdatePolicy", []))

    @builtins.property
    @jsii.member(jsii_name="autoRollbackConfiguration")
    def auto_rollback_configuration(
        self,
    ) -> "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationList":
        return typing.cast("SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationList", jsii.get(self, "autoRollbackConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="rollingUpdatePolicy")
    def rolling_update_policy(
        self,
    ) -> "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyList":
        return typing.cast("SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyList", jsii.get(self, "rollingUpdatePolicy"))

    @builtins.property
    @jsii.member(jsii_name="autoRollbackConfigurationInput")
    def auto_rollback_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration"]]], jsii.get(self, "autoRollbackConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="rollingUpdatePolicyInput")
    def rolling_update_policy_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]], jsii.get(self, "rollingUpdatePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__54b2ffe82c32ef6f5f29702a44f9e8abda5d9a2744b658ae2ab894c99b09d7b4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy",
    jsii_struct_bases=[],
    name_mapping={
        "wait_interval_in_seconds": "waitIntervalInSeconds",
        "maximum_batch_size": "maximumBatchSize",
        "maximum_execution_timeout_in_seconds": "maximumExecutionTimeoutInSeconds",
        "rollback_maximum_batch_size": "rollbackMaximumBatchSize",
    },
)
class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy:
    def __init__(
        self,
        *,
        wait_interval_in_seconds: jsii.Number,
        maximum_batch_size: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize", typing.Dict[builtins.str, typing.Any]]]]] = None,
        maximum_execution_timeout_in_seconds: typing.Optional[jsii.Number] = None,
        rollback_maximum_batch_size: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param wait_interval_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#wait_interval_in_seconds SagemakerInferenceComponent#wait_interval_in_seconds}.
        :param maximum_batch_size: maximum_batch_size block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#maximum_batch_size SagemakerInferenceComponent#maximum_batch_size}
        :param maximum_execution_timeout_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#maximum_execution_timeout_in_seconds SagemakerInferenceComponent#maximum_execution_timeout_in_seconds}.
        :param rollback_maximum_batch_size: rollback_maximum_batch_size block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#rollback_maximum_batch_size SagemakerInferenceComponent#rollback_maximum_batch_size}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cad4001226d1d344b265ab4307d779f86224456ad248552a4948eaf10e4b4703)
            check_type(argname="argument wait_interval_in_seconds", value=wait_interval_in_seconds, expected_type=type_hints["wait_interval_in_seconds"])
            check_type(argname="argument maximum_batch_size", value=maximum_batch_size, expected_type=type_hints["maximum_batch_size"])
            check_type(argname="argument maximum_execution_timeout_in_seconds", value=maximum_execution_timeout_in_seconds, expected_type=type_hints["maximum_execution_timeout_in_seconds"])
            check_type(argname="argument rollback_maximum_batch_size", value=rollback_maximum_batch_size, expected_type=type_hints["rollback_maximum_batch_size"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "wait_interval_in_seconds": wait_interval_in_seconds,
        }
        if maximum_batch_size is not None:
            self._values["maximum_batch_size"] = maximum_batch_size
        if maximum_execution_timeout_in_seconds is not None:
            self._values["maximum_execution_timeout_in_seconds"] = maximum_execution_timeout_in_seconds
        if rollback_maximum_batch_size is not None:
            self._values["rollback_maximum_batch_size"] = rollback_maximum_batch_size

    @builtins.property
    def wait_interval_in_seconds(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#wait_interval_in_seconds SagemakerInferenceComponent#wait_interval_in_seconds}.'''
        result = self._values.get("wait_interval_in_seconds")
        assert result is not None, "Required property 'wait_interval_in_seconds' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def maximum_batch_size(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]]:
        '''maximum_batch_size block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#maximum_batch_size SagemakerInferenceComponent#maximum_batch_size}
        '''
        result = self._values.get("maximum_batch_size")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]], result)

    @builtins.property
    def maximum_execution_timeout_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#maximum_execution_timeout_in_seconds SagemakerInferenceComponent#maximum_execution_timeout_in_seconds}.'''
        result = self._values.get("maximum_execution_timeout_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def rollback_maximum_batch_size(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]]:
        '''rollback_maximum_batch_size block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#rollback_maximum_batch_size SagemakerInferenceComponent#rollback_maximum_batch_size}
        '''
        result = self._values.get("rollback_maximum_batch_size")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyList",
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
            type_hints = cached_type_hints(_typecheckingstub__ec9d7f3b12c71d9532a3320a107deb84464e299da482d7b2a8979e5a782bc353)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9bc615d1a044af0046b6d765755dd12a09225a27247de7e93acf4f8374aed7d5)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f97e0a3d5fa73cb6099d3abf779332b1295677f9b1c6472801a072334348fef4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize",
    jsii_struct_bases=[],
    name_mapping={"type": "type", "value": "value"},
)
class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize:
    def __init__(self, *, type: builtins.str, value: jsii.Number) -> None:
        '''
        :param type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#type SagemakerInferenceComponent#type}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#value SagemakerInferenceComponent#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a17f782133f30a4fda88bd9a96e5fdbcf764486f14e6fc453a9c3bf5d3302bf0)
            check_type(argname="argument type", value=type, expected_type=type_hints["type"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "type": type,
            "value": value,
        }

    @builtins.property
    def type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#type SagemakerInferenceComponent#type}.'''
        result = self._values.get("type")
        assert result is not None, "Required property 'type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#value SagemakerInferenceComponent#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeList",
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
            type_hints = cached_type_hints(_typecheckingstub__b50c660b0965d080a0580d57f649035721e3f4974a5d1a35ac63ada10f5da207)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a0195dab19219901a80b5128ba86f95038cd9fee5f51f1ac374d2c64b6fc2cf3)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ca1e1d3e03114f4dbb04573037031d8745f20cf25668ef5d285975c1fb6dc910)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__6762be05bc4aef56886a121318e3759cf9c4b9a7048850981307ad1a9412bce7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="typeInput")
    def type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "typeInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="type")
    def type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "type"))

    @type.setter
    def type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f55820b5f237efc370ad6eb317e762fcacb9e399883c56e431d39b65a9f57d44)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "type", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "value"))

    @value.setter
    def value(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1e57c41074f49ac03f4e1ece1493cd69fa5832d0dc1e613502474360166da923)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4a0f80cf6bf3e045023526adc135ea7ab3319b6c5507563c560c38d49d6644cb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c9d057f3bd9a615f67d534cf2b9e8f6a83a4ead4324ccd88b2ff1cfe3fb285a7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putMaximumBatchSize")
    def put_maximum_batch_size(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__89456ac9464331503082f987e7df62cd01e74e3d1505cd2c3cf1d6badc24b09a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putMaximumBatchSize", [value]))

    @jsii.member(jsii_name="putRollbackMaximumBatchSize")
    def put_rollback_maximum_batch_size(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__629cbbc4e6f2e16943d7f05a70842973604ebc0477acf109483c8398cdf08028)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRollbackMaximumBatchSize", [value]))

    @jsii.member(jsii_name="resetMaximumBatchSize")
    def reset_maximum_batch_size(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaximumBatchSize", []))

    @jsii.member(jsii_name="resetMaximumExecutionTimeoutInSeconds")
    def reset_maximum_execution_timeout_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaximumExecutionTimeoutInSeconds", []))

    @jsii.member(jsii_name="resetRollbackMaximumBatchSize")
    def reset_rollback_maximum_batch_size(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRollbackMaximumBatchSize", []))

    @builtins.property
    @jsii.member(jsii_name="maximumBatchSize")
    def maximum_batch_size(
        self,
    ) -> "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeList":
        return typing.cast("SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeList", jsii.get(self, "maximumBatchSize"))

    @builtins.property
    @jsii.member(jsii_name="rollbackMaximumBatchSize")
    def rollback_maximum_batch_size(
        self,
    ) -> "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeList":
        return typing.cast("SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeList", jsii.get(self, "rollbackMaximumBatchSize"))

    @builtins.property
    @jsii.member(jsii_name="maximumBatchSizeInput")
    def maximum_batch_size_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize"]]], jsii.get(self, "maximumBatchSizeInput"))

    @builtins.property
    @jsii.member(jsii_name="maximumExecutionTimeoutInSecondsInput")
    def maximum_execution_timeout_in_seconds_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maximumExecutionTimeoutInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="rollbackMaximumBatchSizeInput")
    def rollback_maximum_batch_size_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]], jsii.get(self, "rollbackMaximumBatchSizeInput"))

    @builtins.property
    @jsii.member(jsii_name="waitIntervalInSecondsInput")
    def wait_interval_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "waitIntervalInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="maximumExecutionTimeoutInSeconds")
    def maximum_execution_timeout_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maximumExecutionTimeoutInSeconds"))

    @maximum_execution_timeout_in_seconds.setter
    def maximum_execution_timeout_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a595eaaeb4abaa7bdfea7c44fd12c80bcb60df90acc2ed0cb1ebf905574482be)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maximumExecutionTimeoutInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="waitIntervalInSeconds")
    def wait_interval_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "waitIntervalInSeconds"))

    @wait_interval_in_seconds.setter
    def wait_interval_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__51407518d3e89e23784b71f185a3cc8a99c2d5a8dca97f5aa0bd082c401ea793)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "waitIntervalInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__73ffc0e62b62c67479032e8d2f8ec577307dc0d52bb6793c826e1cdd4e9c0263)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize",
    jsii_struct_bases=[],
    name_mapping={"type": "type", "value": "value"},
)
class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize:
    def __init__(self, *, type: builtins.str, value: jsii.Number) -> None:
        '''
        :param type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#type SagemakerInferenceComponent#type}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#value SagemakerInferenceComponent#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__27470edd7dfd76605c3cb5f6fb12cf548d90ee7b35a6762b7b785be49a965598)
            check_type(argname="argument type", value=type, expected_type=type_hints["type"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "type": type,
            "value": value,
        }

    @builtins.property
    def type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#type SagemakerInferenceComponent#type}.'''
        result = self._values.get("type")
        assert result is not None, "Required property 'type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#value SagemakerInferenceComponent#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeList",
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
            type_hints = cached_type_hints(_typecheckingstub__fee809fc428e40bc511417d8f4a9aed52e08d29652140674f10c1aa714dffc2e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a9337ef95b3fd21086c6c1ad911a1c6072c8567fac73c2a08b7423f3c5042502)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__47cad48cf5b0011b272486ed5d3cd7b09efb517cf3251e172a2eee2cdbe63a54)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__bc81b670d2f8b60e22eb550016c45faa5496ab2f28267db6081ca4ca38350b2e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="typeInput")
    def type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "typeInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="type")
    def type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "type"))

    @type.setter
    def type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a0c41c79a2b2f1c122a708add7a32fe085759a99010d9b7e8744099d42f70c13)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "type", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "value"))

    @value.setter
    def value(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__80ea0bcb4d00c5c7f8d7da339bc8efaaba6a7050ca4bcc35df5a5faa7052277a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d32c066bd0a73f7c1c4073a66374871e648f98e53ec6b295e076829429a322b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentRuntimeConfig",
    jsii_struct_bases=[],
    name_mapping={"copy_count": "copyCount"},
)
class SagemakerInferenceComponentRuntimeConfig:
    def __init__(self, *, copy_count: jsii.Number) -> None:
        '''
        :param copy_count: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#copy_count SagemakerInferenceComponent#copy_count}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__988e2decb7b80045cacc23c8951850c7bc0f3df43d1d7f38a1c76ddeaa9d1266)
            check_type(argname="argument copy_count", value=copy_count, expected_type=type_hints["copy_count"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "copy_count": copy_count,
        }

    @builtins.property
    def copy_count(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#copy_count SagemakerInferenceComponent#copy_count}.'''
        result = self._values.get("copy_count")
        assert result is not None, "Required property 'copy_count' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentRuntimeConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentRuntimeConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentRuntimeConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__6f861064cdb4c2097393761b827a1c1eb6f9883366b70366e8da3ff179e34146)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentRuntimeConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__18117a2e8837ff8f6c6e859d601aabd1682e565fa73f04157fc43f795c0c8d32)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentRuntimeConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentRuntimeConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentRuntimeConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentRuntimeConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__715720fa5ba75cf00d3bb47693fad1c4d747d8d403148b7b014fce6e66923cbc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentRuntimeConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentRuntimeConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__aa13c3de91a907446e183c55fa53b433962a572bb338a392ae20c5e6146ba178)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="currentCopyCount")
    def current_copy_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "currentCopyCount"))

    @builtins.property
    @jsii.member(jsii_name="desiredCopyCount")
    def desired_copy_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "desiredCopyCount"))

    @builtins.property
    @jsii.member(jsii_name="placementStatus")
    def placement_status(
        self,
    ) -> "SagemakerInferenceComponentRuntimeConfigPlacementStatusList":
        return typing.cast("SagemakerInferenceComponentRuntimeConfigPlacementStatusList", jsii.get(self, "placementStatus"))

    @builtins.property
    @jsii.member(jsii_name="copyCountInput")
    def copy_count_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "copyCountInput"))

    @builtins.property
    @jsii.member(jsii_name="copyCount")
    def copy_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "copyCount"))

    @copy_count.setter
    def copy_count(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__21e725eae15d98e955dc21bb3f6e2b00287fca8efb98392fd3d7e29fae0ecc80)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "copyCount", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentRuntimeConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentRuntimeConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentRuntimeConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c1ec6c7f7c5597511c2b105e340dc66eac6f60d40389af97f2b7d66a7d7ad6c8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentRuntimeConfigPlacementStatus",
    jsii_struct_bases=[],
    name_mapping={},
)
class SagemakerInferenceComponentRuntimeConfigPlacementStatus:
    def __init__(self) -> None:
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentRuntimeConfigPlacementStatus(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentRuntimeConfigPlacementStatusList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentRuntimeConfigPlacementStatusList",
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
            type_hints = cached_type_hints(_typecheckingstub__dab5573dee088c4ab97384f15795caa5d16d01bfd40a5fc15e1841a5f9ae5af9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentRuntimeConfigPlacementStatusOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d09c4aab8d008a8c63e558195adc30ab7d13786cbd79ebddc898767ab08b1835)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentRuntimeConfigPlacementStatusOutputReference", jsii.invoke(self, "get", [index]))


class SagemakerInferenceComponentRuntimeConfigPlacementStatusOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentRuntimeConfigPlacementStatusOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1108ef24acdc23a82595397845e4d16fe93129dd502bfc33d5ca164bc432f92d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="currentCopyCount")
    def current_copy_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "currentCopyCount"))

    @builtins.property
    @jsii.member(jsii_name="instanceType")
    def instance_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceType"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional["SagemakerInferenceComponentRuntimeConfigPlacementStatus"]:
        return typing.cast(typing.Optional["SagemakerInferenceComponentRuntimeConfigPlacementStatus"], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional["SagemakerInferenceComponentRuntimeConfigPlacementStatus"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__acafbf1928a1ac0a5f2a8911ca22d5d2419f6e0955edfd56df3fbed5d1af4b54)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecification",
    jsii_struct_bases=[],
    name_mapping={
        "base_inference_component_name": "baseInferenceComponentName",
        "compute_resource_requirements": "computeResourceRequirements",
        "container": "container",
        "data_cache_config": "dataCacheConfig",
        "instance_type": "instanceType",
        "model_name": "modelName",
        "scheduling_config": "schedulingConfig",
        "startup_parameters": "startupParameters",
    },
)
class SagemakerInferenceComponentSpecification:
    def __init__(
        self,
        *,
        base_inference_component_name: typing.Optional[builtins.str] = None,
        compute_resource_requirements: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationComputeResourceRequirements", typing.Dict[builtins.str, typing.Any]]]]] = None,
        container: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationContainer", typing.Dict[builtins.str, typing.Any]]]]] = None,
        data_cache_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationDataCacheConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        instance_type: typing.Optional[builtins.str] = None,
        model_name: typing.Optional[builtins.str] = None,
        scheduling_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationSchedulingConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        startup_parameters: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationStartupParameters", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param base_inference_component_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#base_inference_component_name SagemakerInferenceComponent#base_inference_component_name}.
        :param compute_resource_requirements: compute_resource_requirements block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#compute_resource_requirements SagemakerInferenceComponent#compute_resource_requirements}
        :param container: container block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container SagemakerInferenceComponent#container}
        :param data_cache_config: data_cache_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#data_cache_config SagemakerInferenceComponent#data_cache_config}
        :param instance_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#instance_type SagemakerInferenceComponent#instance_type}.
        :param model_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_name SagemakerInferenceComponent#model_name}.
        :param scheduling_config: scheduling_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#scheduling_config SagemakerInferenceComponent#scheduling_config}
        :param startup_parameters: startup_parameters block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#startup_parameters SagemakerInferenceComponent#startup_parameters}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79a77112892bac74d263716c0d44ea27f60df94e1520b82c9bcd7aab005435bb)
            check_type(argname="argument base_inference_component_name", value=base_inference_component_name, expected_type=type_hints["base_inference_component_name"])
            check_type(argname="argument compute_resource_requirements", value=compute_resource_requirements, expected_type=type_hints["compute_resource_requirements"])
            check_type(argname="argument container", value=container, expected_type=type_hints["container"])
            check_type(argname="argument data_cache_config", value=data_cache_config, expected_type=type_hints["data_cache_config"])
            check_type(argname="argument instance_type", value=instance_type, expected_type=type_hints["instance_type"])
            check_type(argname="argument model_name", value=model_name, expected_type=type_hints["model_name"])
            check_type(argname="argument scheduling_config", value=scheduling_config, expected_type=type_hints["scheduling_config"])
            check_type(argname="argument startup_parameters", value=startup_parameters, expected_type=type_hints["startup_parameters"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if base_inference_component_name is not None:
            self._values["base_inference_component_name"] = base_inference_component_name
        if compute_resource_requirements is not None:
            self._values["compute_resource_requirements"] = compute_resource_requirements
        if container is not None:
            self._values["container"] = container
        if data_cache_config is not None:
            self._values["data_cache_config"] = data_cache_config
        if instance_type is not None:
            self._values["instance_type"] = instance_type
        if model_name is not None:
            self._values["model_name"] = model_name
        if scheduling_config is not None:
            self._values["scheduling_config"] = scheduling_config
        if startup_parameters is not None:
            self._values["startup_parameters"] = startup_parameters

    @builtins.property
    def base_inference_component_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#base_inference_component_name SagemakerInferenceComponent#base_inference_component_name}.'''
        result = self._values.get("base_inference_component_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def compute_resource_requirements(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]]:
        '''compute_resource_requirements block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#compute_resource_requirements SagemakerInferenceComponent#compute_resource_requirements}
        '''
        result = self._values.get("compute_resource_requirements")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]], result)

    @builtins.property
    def container(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainer"]]]:
        '''container block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container SagemakerInferenceComponent#container}
        '''
        result = self._values.get("container")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainer"]]], result)

    @builtins.property
    def data_cache_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationDataCacheConfig"]]]:
        '''data_cache_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#data_cache_config SagemakerInferenceComponent#data_cache_config}
        '''
        result = self._values.get("data_cache_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationDataCacheConfig"]]], result)

    @builtins.property
    def instance_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#instance_type SagemakerInferenceComponent#instance_type}.'''
        result = self._values.get("instance_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def model_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_name SagemakerInferenceComponent#model_name}.'''
        result = self._values.get("model_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def scheduling_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfig"]]]:
        '''scheduling_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#scheduling_config SagemakerInferenceComponent#scheduling_config}
        '''
        result = self._values.get("scheduling_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfig"]]], result)

    @builtins.property
    def startup_parameters(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationStartupParameters"]]]:
        '''startup_parameters block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#startup_parameters SagemakerInferenceComponent#startup_parameters}
        '''
        result = self._values.get("startup_parameters")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationStartupParameters"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecification(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationComputeResourceRequirements",
    jsii_struct_bases=[],
    name_mapping={
        "min_memory_required_in_mb": "minMemoryRequiredInMb",
        "max_memory_required_in_mb": "maxMemoryRequiredInMb",
        "number_of_accelerator_devices_required": "numberOfAcceleratorDevicesRequired",
        "number_of_cpu_cores_required": "numberOfCpuCoresRequired",
    },
)
class SagemakerInferenceComponentSpecificationComputeResourceRequirements:
    def __init__(
        self,
        *,
        min_memory_required_in_mb: jsii.Number,
        max_memory_required_in_mb: typing.Optional[jsii.Number] = None,
        number_of_accelerator_devices_required: typing.Optional[jsii.Number] = None,
        number_of_cpu_cores_required: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param min_memory_required_in_mb: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#min_memory_required_in_mb SagemakerInferenceComponent#min_memory_required_in_mb}.
        :param max_memory_required_in_mb: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_memory_required_in_mb SagemakerInferenceComponent#max_memory_required_in_mb}.
        :param number_of_accelerator_devices_required: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_accelerator_devices_required SagemakerInferenceComponent#number_of_accelerator_devices_required}.
        :param number_of_cpu_cores_required: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_cpu_cores_required SagemakerInferenceComponent#number_of_cpu_cores_required}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__875b4de6f8a0db832ce5427fa917e4b45702a8938929d0fce951a5f7601c375f)
            check_type(argname="argument min_memory_required_in_mb", value=min_memory_required_in_mb, expected_type=type_hints["min_memory_required_in_mb"])
            check_type(argname="argument max_memory_required_in_mb", value=max_memory_required_in_mb, expected_type=type_hints["max_memory_required_in_mb"])
            check_type(argname="argument number_of_accelerator_devices_required", value=number_of_accelerator_devices_required, expected_type=type_hints["number_of_accelerator_devices_required"])
            check_type(argname="argument number_of_cpu_cores_required", value=number_of_cpu_cores_required, expected_type=type_hints["number_of_cpu_cores_required"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "min_memory_required_in_mb": min_memory_required_in_mb,
        }
        if max_memory_required_in_mb is not None:
            self._values["max_memory_required_in_mb"] = max_memory_required_in_mb
        if number_of_accelerator_devices_required is not None:
            self._values["number_of_accelerator_devices_required"] = number_of_accelerator_devices_required
        if number_of_cpu_cores_required is not None:
            self._values["number_of_cpu_cores_required"] = number_of_cpu_cores_required

    @builtins.property
    def min_memory_required_in_mb(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#min_memory_required_in_mb SagemakerInferenceComponent#min_memory_required_in_mb}.'''
        result = self._values.get("min_memory_required_in_mb")
        assert result is not None, "Required property 'min_memory_required_in_mb' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def max_memory_required_in_mb(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_memory_required_in_mb SagemakerInferenceComponent#max_memory_required_in_mb}.'''
        result = self._values.get("max_memory_required_in_mb")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def number_of_accelerator_devices_required(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_accelerator_devices_required SagemakerInferenceComponent#number_of_accelerator_devices_required}.'''
        result = self._values.get("number_of_accelerator_devices_required")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def number_of_cpu_cores_required(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_cpu_cores_required SagemakerInferenceComponent#number_of_cpu_cores_required}.'''
        result = self._values.get("number_of_cpu_cores_required")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationComputeResourceRequirements(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationComputeResourceRequirementsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationComputeResourceRequirementsList",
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
            type_hints = cached_type_hints(_typecheckingstub__c719860e9ba2159eb496d8113f9872b8d35b3ad6ce3a35027b0b6f772d8fd165)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationComputeResourceRequirementsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ffd15dff5e98e44cb93a95f681b06f82250efefdd3723315e398345ec37659d1)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationComputeResourceRequirementsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6e3464f5d51ed1f041c7055c43dd74127b5304180caf58d96f000e3c3dc89dff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationComputeResourceRequirementsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationComputeResourceRequirementsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__7ecbe6c770c582274975bea0a6bad949489442f4e77d870433489d829ecbd540)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMaxMemoryRequiredInMb")
    def reset_max_memory_required_in_mb(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxMemoryRequiredInMb", []))

    @jsii.member(jsii_name="resetNumberOfAcceleratorDevicesRequired")
    def reset_number_of_accelerator_devices_required(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNumberOfAcceleratorDevicesRequired", []))

    @jsii.member(jsii_name="resetNumberOfCpuCoresRequired")
    def reset_number_of_cpu_cores_required(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNumberOfCpuCoresRequired", []))

    @builtins.property
    @jsii.member(jsii_name="maxMemoryRequiredInMbInput")
    def max_memory_required_in_mb_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxMemoryRequiredInMbInput"))

    @builtins.property
    @jsii.member(jsii_name="minMemoryRequiredInMbInput")
    def min_memory_required_in_mb_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "minMemoryRequiredInMbInput"))

    @builtins.property
    @jsii.member(jsii_name="numberOfAcceleratorDevicesRequiredInput")
    def number_of_accelerator_devices_required_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "numberOfAcceleratorDevicesRequiredInput"))

    @builtins.property
    @jsii.member(jsii_name="numberOfCpuCoresRequiredInput")
    def number_of_cpu_cores_required_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "numberOfCpuCoresRequiredInput"))

    @builtins.property
    @jsii.member(jsii_name="maxMemoryRequiredInMb")
    def max_memory_required_in_mb(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxMemoryRequiredInMb"))

    @max_memory_required_in_mb.setter
    def max_memory_required_in_mb(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__09afad3b7d6c3c7123e10f8c1a959c57bc49d1007323190ce5802ec6f3bf66fb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxMemoryRequiredInMb", value)

    @builtins.property
    @jsii.member(jsii_name="minMemoryRequiredInMb")
    def min_memory_required_in_mb(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "minMemoryRequiredInMb"))

    @min_memory_required_in_mb.setter
    def min_memory_required_in_mb(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2066962f990c5b41479880ffbc755d47b186eb3a3385c1cea1d4926f6e73851)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "minMemoryRequiredInMb", value)

    @builtins.property
    @jsii.member(jsii_name="numberOfAcceleratorDevicesRequired")
    def number_of_accelerator_devices_required(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "numberOfAcceleratorDevicesRequired"))

    @number_of_accelerator_devices_required.setter
    def number_of_accelerator_devices_required(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83d21a650dcd19d693bba1f4c617ccc334fe4f2ebd0734e6699f541b2a5ce938)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "numberOfAcceleratorDevicesRequired", value)

    @builtins.property
    @jsii.member(jsii_name="numberOfCpuCoresRequired")
    def number_of_cpu_cores_required(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "numberOfCpuCoresRequired"))

    @number_of_cpu_cores_required.setter
    def number_of_cpu_cores_required(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e5f208b377a9a6c296fcdf8a4cec0f3644f880ee8244366581c54d231c97f988)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "numberOfCpuCoresRequired", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationComputeResourceRequirements"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationComputeResourceRequirements"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4d8f7877cc4453918f814659255a468ca0fd6c6bf45442b91eeb43d7db1b46f6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainer",
    jsii_struct_bases=[],
    name_mapping={
        "artifact_url": "artifactUrl",
        "container_metrics_config": "containerMetricsConfig",
        "environment": "environment",
        "image": "image",
    },
)
class SagemakerInferenceComponentSpecificationContainer:
    def __init__(
        self,
        *,
        artifact_url: typing.Optional[builtins.str] = None,
        container_metrics_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        image: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param artifact_url: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#artifact_url SagemakerInferenceComponent#artifact_url}.
        :param container_metrics_config: container_metrics_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_metrics_config SagemakerInferenceComponent#container_metrics_config}
        :param environment: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#environment SagemakerInferenceComponent#environment}.
        :param image: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#image SagemakerInferenceComponent#image}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ebc3a953fe3dc9ed2825aca3e34886c95e7ec99e8164ad916774b6c9c34d3c7)
            check_type(argname="argument artifact_url", value=artifact_url, expected_type=type_hints["artifact_url"])
            check_type(argname="argument container_metrics_config", value=container_metrics_config, expected_type=type_hints["container_metrics_config"])
            check_type(argname="argument environment", value=environment, expected_type=type_hints["environment"])
            check_type(argname="argument image", value=image, expected_type=type_hints["image"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if artifact_url is not None:
            self._values["artifact_url"] = artifact_url
        if container_metrics_config is not None:
            self._values["container_metrics_config"] = container_metrics_config
        if environment is not None:
            self._values["environment"] = environment
        if image is not None:
            self._values["image"] = image

    @builtins.property
    def artifact_url(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#artifact_url SagemakerInferenceComponent#artifact_url}.'''
        result = self._values.get("artifact_url")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def container_metrics_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]]:
        '''container_metrics_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_metrics_config SagemakerInferenceComponent#container_metrics_config}
        '''
        result = self._values.get("container_metrics_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]], result)

    @builtins.property
    def environment(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#environment SagemakerInferenceComponent#environment}.'''
        result = self._values.get("environment")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def image(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#image SagemakerInferenceComponent#image}.'''
        result = self._values.get("image")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationContainer(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig",
    jsii_struct_bases=[],
    name_mapping={"metrics_endpoint": "metricsEndpoint"},
)
class SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig:
    def __init__(
        self,
        *,
        metrics_endpoint: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param metrics_endpoint: metrics_endpoint block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint SagemakerInferenceComponent#metrics_endpoint}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__acf5dfc97b25243af73272ed555b731ebe11e06b8e0c8fae01883937c5e660b5)
            check_type(argname="argument metrics_endpoint", value=metrics_endpoint, expected_type=type_hints["metrics_endpoint"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if metrics_endpoint is not None:
            self._values["metrics_endpoint"] = metrics_endpoint

    @builtins.property
    def metrics_endpoint(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]]:
        '''metrics_endpoint block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint SagemakerInferenceComponent#metrics_endpoint}
        '''
        result = self._values.get("metrics_endpoint")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__81db89785bceef9eda5ef8f5a4434d83fa6ad7141cdef2c7272542b003e699cc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cda81861657041b3602b65894b8fb2f826762be1fa23eacd1602e58cb704108c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5989bf4df8bc1d28c605fb2ad6c02476eabd1086c350b2f678939dd3c6506562)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint",
    jsii_struct_bases=[],
    name_mapping={
        "metrics_endpoint_path": "metricsEndpointPath",
        "metric_publish_frequency_in_seconds": "metricPublishFrequencyInSeconds",
    },
)
class SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint:
    def __init__(
        self,
        *,
        metrics_endpoint_path: builtins.str,
        metric_publish_frequency_in_seconds: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param metrics_endpoint_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint_path SagemakerInferenceComponent#metrics_endpoint_path}.
        :param metric_publish_frequency_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metric_publish_frequency_in_seconds SagemakerInferenceComponent#metric_publish_frequency_in_seconds}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__47a379017ef11bb73e8d937e916a35addb9742fe79c1381851f820a683ad6e09)
            check_type(argname="argument metrics_endpoint_path", value=metrics_endpoint_path, expected_type=type_hints["metrics_endpoint_path"])
            check_type(argname="argument metric_publish_frequency_in_seconds", value=metric_publish_frequency_in_seconds, expected_type=type_hints["metric_publish_frequency_in_seconds"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "metrics_endpoint_path": metrics_endpoint_path,
        }
        if metric_publish_frequency_in_seconds is not None:
            self._values["metric_publish_frequency_in_seconds"] = metric_publish_frequency_in_seconds

    @builtins.property
    def metrics_endpoint_path(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint_path SagemakerInferenceComponent#metrics_endpoint_path}.'''
        result = self._values.get("metrics_endpoint_path")
        assert result is not None, "Required property 'metrics_endpoint_path' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def metric_publish_frequency_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metric_publish_frequency_in_seconds SagemakerInferenceComponent#metric_publish_frequency_in_seconds}.'''
        result = self._values.get("metric_publish_frequency_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointList",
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
            type_hints = cached_type_hints(_typecheckingstub__13e1d42e02e50d13bca71b4f552c3a6abddaa17c809777987d8439327dd6a5e0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2c3a949d4c41cca59c0374c727dec0cb157c1a0a7a54eaac449fd55cf68a5f5c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0ef53e421c05207f3c6f1e49b11ce3f3d4a498812b7dee0285b14882bf7ef558)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__ddf94a492f828bc83fb5c88ed37929ee94696588deeb65ce65ae1945a25dc517)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMetricPublishFrequencyInSeconds")
    def reset_metric_publish_frequency_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMetricPublishFrequencyInSeconds", []))

    @builtins.property
    @jsii.member(jsii_name="metricPublishFrequencyInSecondsInput")
    def metric_publish_frequency_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "metricPublishFrequencyInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="metricsEndpointPathInput")
    def metrics_endpoint_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "metricsEndpointPathInput"))

    @builtins.property
    @jsii.member(jsii_name="metricPublishFrequencyInSeconds")
    def metric_publish_frequency_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "metricPublishFrequencyInSeconds"))

    @metric_publish_frequency_in_seconds.setter
    def metric_publish_frequency_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e7fe99a930bcc8e10055fde60c565957b4904b1f1dcfeacc18e9cab7bedfeae8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "metricPublishFrequencyInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="metricsEndpointPath")
    def metrics_endpoint_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "metricsEndpointPath"))

    @metrics_endpoint_path.setter
    def metrics_endpoint_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d8dc5de7c7fc5aed10f4df32b7127abb20eb610ef0ce1b1e2bb208ca29744517)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "metricsEndpointPath", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d508e1831754f47bd4e995f410518069ea534edba29ecc56b5f49fd12f59df82)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a64d9968305ccb4532d8ef40d8d47372535e7a46c502810d850c6c39b706c79d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putMetricsEndpoint")
    def put_metrics_endpoint(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0036d27d7ee16b4199bad7bc94c22140508f11f605951c13492836c1e4710d08)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putMetricsEndpoint", [value]))

    @jsii.member(jsii_name="resetMetricsEndpoint")
    def reset_metrics_endpoint(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMetricsEndpoint", []))

    @builtins.property
    @jsii.member(jsii_name="metricsEndpoint")
    def metrics_endpoint(
        self,
    ) -> "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointList":
        return typing.cast("SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointList", jsii.get(self, "metricsEndpoint"))

    @builtins.property
    @jsii.member(jsii_name="metricsEndpointInput")
    def metrics_endpoint_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint"]]], jsii.get(self, "metricsEndpointInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0667675786f693c14b2d9c1f23e6e1a60990f022c1b67a2309aa1a809af7efe2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationContainerList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerList",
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
            type_hints = cached_type_hints(_typecheckingstub__680ff1bb543ace34af4b6acbfd0aa654f42abd53c25a8e7962a809c14010d36a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationContainerOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f0ec3fd3baae8bc81b40105f50ec730f328b8bf4c3f7d57d74b073d7f780f1f0)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationContainerOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainer"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainer"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainer"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0685e4d34027e03a6d2aefbcb4213ac89ca0f7e2dfa673ad754de6baaaddea33)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationContainerOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationContainerOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__bb853145db8e33dfbfab512aac42ccd6aeb22318ff089edc1504f578fc89941a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putContainerMetricsConfig")
    def put_container_metrics_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6e1a7f5fa0b8c5f6b05f0ddc87eb721146cf534c7f3e17befcd4eb5b437d65df)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putContainerMetricsConfig", [value]))

    @jsii.member(jsii_name="resetArtifactUrl")
    def reset_artifact_url(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetArtifactUrl", []))

    @jsii.member(jsii_name="resetContainerMetricsConfig")
    def reset_container_metrics_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainerMetricsConfig", []))

    @jsii.member(jsii_name="resetEnvironment")
    def reset_environment(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnvironment", []))

    @jsii.member(jsii_name="resetImage")
    def reset_image(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetImage", []))

    @builtins.property
    @jsii.member(jsii_name="containerMetricsConfig")
    def container_metrics_config(
        self,
    ) -> "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigList":
        return typing.cast("SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigList", jsii.get(self, "containerMetricsConfig"))

    @builtins.property
    @jsii.member(jsii_name="resolvedImage")
    def resolved_image(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resolvedImage"))

    @builtins.property
    @jsii.member(jsii_name="artifactUrlInput")
    def artifact_url_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "artifactUrlInput"))

    @builtins.property
    @jsii.member(jsii_name="containerMetricsConfigInput")
    def container_metrics_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig"]]], jsii.get(self, "containerMetricsConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="environmentInput")
    def environment_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "environmentInput"))

    @builtins.property
    @jsii.member(jsii_name="imageInput")
    def image_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "imageInput"))

    @builtins.property
    @jsii.member(jsii_name="artifactUrl")
    def artifact_url(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "artifactUrl"))

    @artifact_url.setter
    def artifact_url(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__56d0ddbeafe0fd13929fe14716b4e80015ae31f557cfae8d2587764cf2674d44)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "artifactUrl", value)

    @builtins.property
    @jsii.member(jsii_name="environment")
    def environment(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "environment"))

    @environment.setter
    def environment(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1c510575ab75dddfb8cf2158483ad5c88f452e20c0813fcd8a25470267677007)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "environment", value)

    @builtins.property
    @jsii.member(jsii_name="image")
    def image(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "image"))

    @image.setter
    def image(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0b3ac34df410acca3c20500ccbde591ecd95179dc0cbc2bf2ea6a68fa3770e87)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "image", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainer"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainer"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationContainer"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__680f1cfdcc1c3bdaa767040a40791fee7f3256a1b0401b6c9e74dc5e0daa4788)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationDataCacheConfig",
    jsii_struct_bases=[],
    name_mapping={"enable_caching": "enableCaching"},
)
class SagemakerInferenceComponentSpecificationDataCacheConfig:
    def __init__(
        self,
        *,
        enable_caching: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        '''
        :param enable_caching: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enable_caching SagemakerInferenceComponent#enable_caching}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fcdbeb47c3cee5a2218b67f35d0c13cd33ec00f7ab4f0cc017aaf6df1c5b2dda)
            check_type(argname="argument enable_caching", value=enable_caching, expected_type=type_hints["enable_caching"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "enable_caching": enable_caching,
        }

    @builtins.property
    def enable_caching(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enable_caching SagemakerInferenceComponent#enable_caching}.'''
        result = self._values.get("enable_caching")
        assert result is not None, "Required property 'enable_caching' is missing"
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationDataCacheConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationDataCacheConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationDataCacheConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__0ce545c1ba67b0c7df6883288d9728491219f21a515c063616081925cc33806a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationDataCacheConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d62237450b0cfd23506ca6cf104bc3352c01240005f5049b930e350b789acf77)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationDataCacheConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationDataCacheConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationDataCacheConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationDataCacheConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2fe58bcf1672ff26b0e8dcbb6da08c683c974b954ad1abfd8a8bed4cffd01bbc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationDataCacheConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationDataCacheConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2da98972ef0182e80a3c193a9c88558f154bbb02d2fbdbcc472e612963b5f683)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="enableCachingInput")
    def enable_caching_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableCachingInput"))

    @builtins.property
    @jsii.member(jsii_name="enableCaching")
    def enable_caching(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableCaching"))

    @enable_caching.setter
    def enable_caching(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9fb3139d7cc5e353aaff4a1c612f8ca6d5385e56eb31e8b5295733cda52fd419)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableCaching", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationDataCacheConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationDataCacheConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationDataCacheConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bce93e6cb057dc9a21020b8fae80257e0d4955a847c918779ccd948bb7389692)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationList",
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
            type_hints = cached_type_hints(_typecheckingstub__bd198993291583bd884e05c6583577166d738333919b008c059316de95cb677c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f900e1314f42360a86896b6fa5c9cfcfa1ca011544867f3d1025017937bf72ad)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecification"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecification"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecification"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__356c5f824ac6707a53e2e642f572d1de4eb5d8906de4f508d669e2a6e589b3ad)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d1c3444bef3af0cc10b9aa610b96dc98d4446566fa4c77085924c5809b3878e6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putComputeResourceRequirements")
    def put_compute_resource_requirements(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationComputeResourceRequirements", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0faaa3b49171d9e3443dd574a772a0e9b41e1b078612534ac74f19edf2e5a8be)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putComputeResourceRequirements", [value]))

    @jsii.member(jsii_name="putContainer")
    def put_container(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationContainer", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d2ae4980948e03bdd911d7ef269e13b8dd150b9612a2b8b2f31a7e6f3b5f3efc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putContainer", [value]))

    @jsii.member(jsii_name="putDataCacheConfig")
    def put_data_cache_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationDataCacheConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__493f6b312d9dd1add73f55cc1ad3078f9f742017fd8bd66d2468a015a5b4ba80)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDataCacheConfig", [value]))

    @jsii.member(jsii_name="putSchedulingConfig")
    def put_scheduling_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationSchedulingConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__08a8ff7bfae1d24302d2447aec2ce457861da297384a7e600c5f4b07ed4852b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSchedulingConfig", [value]))

    @jsii.member(jsii_name="putStartupParameters")
    def put_startup_parameters(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationStartupParameters", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a70c78a314560ad744d4bef589f5748f1dafec2234fbbcf244a89abc2cd4baba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStartupParameters", [value]))

    @jsii.member(jsii_name="resetBaseInferenceComponentName")
    def reset_base_inference_component_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBaseInferenceComponentName", []))

    @jsii.member(jsii_name="resetComputeResourceRequirements")
    def reset_compute_resource_requirements(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetComputeResourceRequirements", []))

    @jsii.member(jsii_name="resetContainer")
    def reset_container(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainer", []))

    @jsii.member(jsii_name="resetDataCacheConfig")
    def reset_data_cache_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataCacheConfig", []))

    @jsii.member(jsii_name="resetInstanceType")
    def reset_instance_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceType", []))

    @jsii.member(jsii_name="resetModelName")
    def reset_model_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModelName", []))

    @jsii.member(jsii_name="resetSchedulingConfig")
    def reset_scheduling_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSchedulingConfig", []))

    @jsii.member(jsii_name="resetStartupParameters")
    def reset_startup_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStartupParameters", []))

    @builtins.property
    @jsii.member(jsii_name="computeResourceRequirements")
    def compute_resource_requirements(
        self,
    ) -> "SagemakerInferenceComponentSpecificationComputeResourceRequirementsList":
        return typing.cast("SagemakerInferenceComponentSpecificationComputeResourceRequirementsList", jsii.get(self, "computeResourceRequirements"))

    @builtins.property
    @jsii.member(jsii_name="container")
    def container(self) -> "SagemakerInferenceComponentSpecificationContainerList":
        return typing.cast("SagemakerInferenceComponentSpecificationContainerList", jsii.get(self, "container"))

    @builtins.property
    @jsii.member(jsii_name="dataCacheConfig")
    def data_cache_config(
        self,
    ) -> "SagemakerInferenceComponentSpecificationDataCacheConfigList":
        return typing.cast("SagemakerInferenceComponentSpecificationDataCacheConfigList", jsii.get(self, "dataCacheConfig"))

    @builtins.property
    @jsii.member(jsii_name="schedulingConfig")
    def scheduling_config(
        self,
    ) -> "SagemakerInferenceComponentSpecificationSchedulingConfigList":
        return typing.cast("SagemakerInferenceComponentSpecificationSchedulingConfigList", jsii.get(self, "schedulingConfig"))

    @builtins.property
    @jsii.member(jsii_name="startupParameters")
    def startup_parameters(
        self,
    ) -> "SagemakerInferenceComponentSpecificationStartupParametersList":
        return typing.cast("SagemakerInferenceComponentSpecificationStartupParametersList", jsii.get(self, "startupParameters"))

    @builtins.property
    @jsii.member(jsii_name="baseInferenceComponentNameInput")
    def base_inference_component_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "baseInferenceComponentNameInput"))

    @builtins.property
    @jsii.member(jsii_name="computeResourceRequirementsInput")
    def compute_resource_requirements_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationComputeResourceRequirements"]]], jsii.get(self, "computeResourceRequirementsInput"))

    @builtins.property
    @jsii.member(jsii_name="containerInput")
    def container_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainer"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationContainer"]]], jsii.get(self, "containerInput"))

    @builtins.property
    @jsii.member(jsii_name="dataCacheConfigInput")
    def data_cache_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationDataCacheConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationDataCacheConfig"]]], jsii.get(self, "dataCacheConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceTypeInput")
    def instance_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "instanceTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="modelNameInput")
    def model_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "modelNameInput"))

    @builtins.property
    @jsii.member(jsii_name="schedulingConfigInput")
    def scheduling_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfig"]]], jsii.get(self, "schedulingConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="startupParametersInput")
    def startup_parameters_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationStartupParameters"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationStartupParameters"]]], jsii.get(self, "startupParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="baseInferenceComponentName")
    def base_inference_component_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "baseInferenceComponentName"))

    @base_inference_component_name.setter
    def base_inference_component_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__49568eb28e11f91addf76c25d3e0fd3a981b9c60fd41991f3b040cc1aa25e5f3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "baseInferenceComponentName", value)

    @builtins.property
    @jsii.member(jsii_name="instanceType")
    def instance_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceType"))

    @instance_type.setter
    def instance_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5cd707afced8da1b5045746f7bc7d08e28bb83493568c0ae53e6e9f69dd3781b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceType", value)

    @builtins.property
    @jsii.member(jsii_name="modelName")
    def model_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "modelName"))

    @model_name.setter
    def model_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f4e4c2ecdd1539e5fabcc16c780e5cfbfdcb98d6d19273fdcc19c26ee57f5876)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "modelName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecification"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecification"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecification"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6d3385ef8557ca9d87cc838c5aae89e639f0f98b22a7c4edc44a0735ab3f0d14)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationSchedulingConfig",
    jsii_struct_bases=[],
    name_mapping={
        "placement_strategy": "placementStrategy",
        "availability_zone_balance": "availabilityZoneBalance",
    },
)
class SagemakerInferenceComponentSpecificationSchedulingConfig:
    def __init__(
        self,
        *,
        placement_strategy: builtins.str,
        availability_zone_balance: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param placement_strategy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#placement_strategy SagemakerInferenceComponent#placement_strategy}.
        :param availability_zone_balance: availability_zone_balance block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#availability_zone_balance SagemakerInferenceComponent#availability_zone_balance}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__67bca2209c95157b986bb83d667e2456ebcd836296087e688c8b49d809bc4e4d)
            check_type(argname="argument placement_strategy", value=placement_strategy, expected_type=type_hints["placement_strategy"])
            check_type(argname="argument availability_zone_balance", value=availability_zone_balance, expected_type=type_hints["availability_zone_balance"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "placement_strategy": placement_strategy,
        }
        if availability_zone_balance is not None:
            self._values["availability_zone_balance"] = availability_zone_balance

    @builtins.property
    def placement_strategy(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#placement_strategy SagemakerInferenceComponent#placement_strategy}.'''
        result = self._values.get("placement_strategy")
        assert result is not None, "Required property 'placement_strategy' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def availability_zone_balance(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]]:
        '''availability_zone_balance block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#availability_zone_balance SagemakerInferenceComponent#availability_zone_balance}
        '''
        result = self._values.get("availability_zone_balance")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationSchedulingConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance",
    jsii_struct_bases=[],
    name_mapping={
        "enforcement_mode": "enforcementMode",
        "max_imbalance": "maxImbalance",
    },
)
class SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance:
    def __init__(
        self,
        *,
        enforcement_mode: builtins.str,
        max_imbalance: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param enforcement_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enforcement_mode SagemakerInferenceComponent#enforcement_mode}.
        :param max_imbalance: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_imbalance SagemakerInferenceComponent#max_imbalance}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eef6275acf5f2eac0b078e7d73cc5adba0ab244a3c0eac93dedff5bc66e8177c)
            check_type(argname="argument enforcement_mode", value=enforcement_mode, expected_type=type_hints["enforcement_mode"])
            check_type(argname="argument max_imbalance", value=max_imbalance, expected_type=type_hints["max_imbalance"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "enforcement_mode": enforcement_mode,
        }
        if max_imbalance is not None:
            self._values["max_imbalance"] = max_imbalance

    @builtins.property
    def enforcement_mode(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enforcement_mode SagemakerInferenceComponent#enforcement_mode}.'''
        result = self._values.get("enforcement_mode")
        assert result is not None, "Required property 'enforcement_mode' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def max_imbalance(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_imbalance SagemakerInferenceComponent#max_imbalance}.'''
        result = self._values.get("max_imbalance")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceList",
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
            type_hints = cached_type_hints(_typecheckingstub__1301b221e7ba0f0beb8f1ccdc058f34cc4e044e54d1b18f4b7b65a375ca8f3dc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ad83afd8eb40d6159f6da373f320d0653317f3cfd90ca1d42d81e97f09dc2732)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d607ae4faf01e0933eeccc7115eeed89469772b247b21a13837d61829adfac11)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__7b450a24d649390a3d55a96a85101ca5e24640bf7c2ec5b319b14e722336d34c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMaxImbalance")
    def reset_max_imbalance(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxImbalance", []))

    @builtins.property
    @jsii.member(jsii_name="enforcementModeInput")
    def enforcement_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "enforcementModeInput"))

    @builtins.property
    @jsii.member(jsii_name="maxImbalanceInput")
    def max_imbalance_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxImbalanceInput"))

    @builtins.property
    @jsii.member(jsii_name="enforcementMode")
    def enforcement_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "enforcementMode"))

    @enforcement_mode.setter
    def enforcement_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__371a1620585ad7748aa5a9a1be441b905670f0c71370b0e2ce74c9e7807c37e5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enforcementMode", value)

    @builtins.property
    @jsii.member(jsii_name="maxImbalance")
    def max_imbalance(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxImbalance"))

    @max_imbalance.setter
    def max_imbalance(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d8dd0dfb1e8fa13c523c921ef865d4b21625b63c6fd9592939b16ddcb78f8b79)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxImbalance", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__46c350c8d93028993d51a551a3280bd491f6c44a2161125fb9fe4f77525b26e0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationSchedulingConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationSchedulingConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__292dae0cac488158287fb09c9e010ac74f89cbc3bddab86aca80fc5f6ccf6786)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationSchedulingConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bc982a93be9b4eb996551addd6a15c261c37a7eab167b0fca22f9768398e61bf)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationSchedulingConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e67da060972ca0caeda5af319693efdb78bd42f2311bf84c0fed4edd66772f8b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationSchedulingConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationSchedulingConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__275a90378362b036c04b2daf184cdb59b64d741c9b6c30e1bb57564340d9c330)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAvailabilityZoneBalance")
    def put_availability_zone_balance(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e6bb520e2e8fa0aa31e5d7c4704b34f0f49f575cba4b8a3b340a07c4a45c3e15)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAvailabilityZoneBalance", [value]))

    @jsii.member(jsii_name="resetAvailabilityZoneBalance")
    def reset_availability_zone_balance(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAvailabilityZoneBalance", []))

    @builtins.property
    @jsii.member(jsii_name="availabilityZoneBalance")
    def availability_zone_balance(
        self,
    ) -> "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceList":
        return typing.cast("SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceList", jsii.get(self, "availabilityZoneBalance"))

    @builtins.property
    @jsii.member(jsii_name="availabilityZoneBalanceInput")
    def availability_zone_balance_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance"]]], jsii.get(self, "availabilityZoneBalanceInput"))

    @builtins.property
    @jsii.member(jsii_name="placementStrategyInput")
    def placement_strategy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "placementStrategyInput"))

    @builtins.property
    @jsii.member(jsii_name="placementStrategy")
    def placement_strategy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "placementStrategy"))

    @placement_strategy.setter
    def placement_strategy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f3d070aee522f1908b00a1b6b4824bda82703b853f28893dda3b4ff9b524805)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "placementStrategy", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationSchedulingConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationSchedulingConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationSchedulingConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2155f2fbcfc6311a87f17899aecb32f4c86fc80271a2d62491659c5dca00f0e0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationStartupParameters",
    jsii_struct_bases=[],
    name_mapping={
        "container_startup_health_check_timeout_in_seconds": "containerStartupHealthCheckTimeoutInSeconds",
        "model_data_download_timeout_in_seconds": "modelDataDownloadTimeoutInSeconds",
    },
)
class SagemakerInferenceComponentSpecificationStartupParameters:
    def __init__(
        self,
        *,
        container_startup_health_check_timeout_in_seconds: typing.Optional[jsii.Number] = None,
        model_data_download_timeout_in_seconds: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param container_startup_health_check_timeout_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_startup_health_check_timeout_in_seconds SagemakerInferenceComponent#container_startup_health_check_timeout_in_seconds}.
        :param model_data_download_timeout_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_data_download_timeout_in_seconds SagemakerInferenceComponent#model_data_download_timeout_in_seconds}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f24aa523215306af7f206fc0bdf61624f7a6a1ff769a2406b4765b9b6ca4339a)
            check_type(argname="argument container_startup_health_check_timeout_in_seconds", value=container_startup_health_check_timeout_in_seconds, expected_type=type_hints["container_startup_health_check_timeout_in_seconds"])
            check_type(argname="argument model_data_download_timeout_in_seconds", value=model_data_download_timeout_in_seconds, expected_type=type_hints["model_data_download_timeout_in_seconds"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if container_startup_health_check_timeout_in_seconds is not None:
            self._values["container_startup_health_check_timeout_in_seconds"] = container_startup_health_check_timeout_in_seconds
        if model_data_download_timeout_in_seconds is not None:
            self._values["model_data_download_timeout_in_seconds"] = model_data_download_timeout_in_seconds

    @builtins.property
    def container_startup_health_check_timeout_in_seconds(
        self,
    ) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_startup_health_check_timeout_in_seconds SagemakerInferenceComponent#container_startup_health_check_timeout_in_seconds}.'''
        result = self._values.get("container_startup_health_check_timeout_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def model_data_download_timeout_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_data_download_timeout_in_seconds SagemakerInferenceComponent#model_data_download_timeout_in_seconds}.'''
        result = self._values.get("model_data_download_timeout_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationStartupParameters(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationStartupParametersList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationStartupParametersList",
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
            type_hints = cached_type_hints(_typecheckingstub__e4f98a72cfc4b117402b5852e05b06864a8f2b86d65d12f9360b2b27a5a29492)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationStartupParametersOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1fbaef17082706afc58cce79513b65daa2f2c910edf09afa12b6ab018313b9ae)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationStartupParametersOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationStartupParameters"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationStartupParameters"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationStartupParameters"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d18c9f32d903c5737071a1b4213479c9b8973e975d9c0dde560bfbfb38b6f2a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationStartupParametersOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationStartupParametersOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__eb5f231790bdf5a7f9010941ecb6053b4676f3afd2b2a508fd692714c499c7e1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetContainerStartupHealthCheckTimeoutInSeconds")
    def reset_container_startup_health_check_timeout_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainerStartupHealthCheckTimeoutInSeconds", []))

    @jsii.member(jsii_name="resetModelDataDownloadTimeoutInSeconds")
    def reset_model_data_download_timeout_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModelDataDownloadTimeoutInSeconds", []))

    @builtins.property
    @jsii.member(jsii_name="containerStartupHealthCheckTimeoutInSecondsInput")
    def container_startup_health_check_timeout_in_seconds_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "containerStartupHealthCheckTimeoutInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="modelDataDownloadTimeoutInSecondsInput")
    def model_data_download_timeout_in_seconds_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "modelDataDownloadTimeoutInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="containerStartupHealthCheckTimeoutInSeconds")
    def container_startup_health_check_timeout_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "containerStartupHealthCheckTimeoutInSeconds"))

    @container_startup_health_check_timeout_in_seconds.setter
    def container_startup_health_check_timeout_in_seconds(
        self,
        value: jsii.Number,
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d532ba3e11d48ea3e7b976babcb6bd606812b34f4b60fa3f68e164f5b2e8a569)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "containerStartupHealthCheckTimeoutInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="modelDataDownloadTimeoutInSeconds")
    def model_data_download_timeout_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "modelDataDownloadTimeoutInSeconds"))

    @model_data_download_timeout_in_seconds.setter
    def model_data_download_timeout_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4e8e7675a5aa11811b81b780b6aa76d598e968ccdb8de6ecd2f8b4938792bae2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "modelDataDownloadTimeoutInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationStartupParameters"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationStartupParameters"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationStartupParameters"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2b48f6cca63956e081cde1636b1ad8d0cca51639aa95206713ff84fe06b7bd8f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecifications",
    jsii_struct_bases=[],
    name_mapping={
        "base_inference_component_name": "baseInferenceComponentName",
        "compute_resource_requirements": "computeResourceRequirements",
        "container": "container",
        "data_cache_config": "dataCacheConfig",
        "instance_type": "instanceType",
        "model_name": "modelName",
        "scheduling_config": "schedulingConfig",
        "startup_parameters": "startupParameters",
    },
)
class SagemakerInferenceComponentSpecifications:
    def __init__(
        self,
        *,
        base_inference_component_name: typing.Optional[builtins.str] = None,
        compute_resource_requirements: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsComputeResourceRequirements", typing.Dict[builtins.str, typing.Any]]]]] = None,
        container: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsContainer", typing.Dict[builtins.str, typing.Any]]]]] = None,
        data_cache_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsDataCacheConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        instance_type: typing.Optional[builtins.str] = None,
        model_name: typing.Optional[builtins.str] = None,
        scheduling_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsSchedulingConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        startup_parameters: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsStartupParameters", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param base_inference_component_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#base_inference_component_name SagemakerInferenceComponent#base_inference_component_name}.
        :param compute_resource_requirements: compute_resource_requirements block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#compute_resource_requirements SagemakerInferenceComponent#compute_resource_requirements}
        :param container: container block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container SagemakerInferenceComponent#container}
        :param data_cache_config: data_cache_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#data_cache_config SagemakerInferenceComponent#data_cache_config}
        :param instance_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#instance_type SagemakerInferenceComponent#instance_type}.
        :param model_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_name SagemakerInferenceComponent#model_name}.
        :param scheduling_config: scheduling_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#scheduling_config SagemakerInferenceComponent#scheduling_config}
        :param startup_parameters: startup_parameters block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#startup_parameters SagemakerInferenceComponent#startup_parameters}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3cd1abb23f83d82b8528eebcaf919731ab04bc06fae19dbff4d55374d543a680)
            check_type(argname="argument base_inference_component_name", value=base_inference_component_name, expected_type=type_hints["base_inference_component_name"])
            check_type(argname="argument compute_resource_requirements", value=compute_resource_requirements, expected_type=type_hints["compute_resource_requirements"])
            check_type(argname="argument container", value=container, expected_type=type_hints["container"])
            check_type(argname="argument data_cache_config", value=data_cache_config, expected_type=type_hints["data_cache_config"])
            check_type(argname="argument instance_type", value=instance_type, expected_type=type_hints["instance_type"])
            check_type(argname="argument model_name", value=model_name, expected_type=type_hints["model_name"])
            check_type(argname="argument scheduling_config", value=scheduling_config, expected_type=type_hints["scheduling_config"])
            check_type(argname="argument startup_parameters", value=startup_parameters, expected_type=type_hints["startup_parameters"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if base_inference_component_name is not None:
            self._values["base_inference_component_name"] = base_inference_component_name
        if compute_resource_requirements is not None:
            self._values["compute_resource_requirements"] = compute_resource_requirements
        if container is not None:
            self._values["container"] = container
        if data_cache_config is not None:
            self._values["data_cache_config"] = data_cache_config
        if instance_type is not None:
            self._values["instance_type"] = instance_type
        if model_name is not None:
            self._values["model_name"] = model_name
        if scheduling_config is not None:
            self._values["scheduling_config"] = scheduling_config
        if startup_parameters is not None:
            self._values["startup_parameters"] = startup_parameters

    @builtins.property
    def base_inference_component_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#base_inference_component_name SagemakerInferenceComponent#base_inference_component_name}.'''
        result = self._values.get("base_inference_component_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def compute_resource_requirements(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]]:
        '''compute_resource_requirements block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#compute_resource_requirements SagemakerInferenceComponent#compute_resource_requirements}
        '''
        result = self._values.get("compute_resource_requirements")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]], result)

    @builtins.property
    def container(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainer"]]]:
        '''container block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container SagemakerInferenceComponent#container}
        '''
        result = self._values.get("container")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainer"]]], result)

    @builtins.property
    def data_cache_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsDataCacheConfig"]]]:
        '''data_cache_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#data_cache_config SagemakerInferenceComponent#data_cache_config}
        '''
        result = self._values.get("data_cache_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsDataCacheConfig"]]], result)

    @builtins.property
    def instance_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#instance_type SagemakerInferenceComponent#instance_type}.'''
        result = self._values.get("instance_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def model_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_name SagemakerInferenceComponent#model_name}.'''
        result = self._values.get("model_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def scheduling_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfig"]]]:
        '''scheduling_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#scheduling_config SagemakerInferenceComponent#scheduling_config}
        '''
        result = self._values.get("scheduling_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfig"]]], result)

    @builtins.property
    def startup_parameters(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsStartupParameters"]]]:
        '''startup_parameters block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#startup_parameters SagemakerInferenceComponent#startup_parameters}
        '''
        result = self._values.get("startup_parameters")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsStartupParameters"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecifications(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsComputeResourceRequirements",
    jsii_struct_bases=[],
    name_mapping={
        "min_memory_required_in_mb": "minMemoryRequiredInMb",
        "max_memory_required_in_mb": "maxMemoryRequiredInMb",
        "number_of_accelerator_devices_required": "numberOfAcceleratorDevicesRequired",
        "number_of_cpu_cores_required": "numberOfCpuCoresRequired",
    },
)
class SagemakerInferenceComponentSpecificationsComputeResourceRequirements:
    def __init__(
        self,
        *,
        min_memory_required_in_mb: jsii.Number,
        max_memory_required_in_mb: typing.Optional[jsii.Number] = None,
        number_of_accelerator_devices_required: typing.Optional[jsii.Number] = None,
        number_of_cpu_cores_required: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param min_memory_required_in_mb: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#min_memory_required_in_mb SagemakerInferenceComponent#min_memory_required_in_mb}.
        :param max_memory_required_in_mb: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_memory_required_in_mb SagemakerInferenceComponent#max_memory_required_in_mb}.
        :param number_of_accelerator_devices_required: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_accelerator_devices_required SagemakerInferenceComponent#number_of_accelerator_devices_required}.
        :param number_of_cpu_cores_required: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_cpu_cores_required SagemakerInferenceComponent#number_of_cpu_cores_required}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3ca66e660bd8ce329ad84f38f401be1e7076abbafe532fabfb4df1bc10d7f214)
            check_type(argname="argument min_memory_required_in_mb", value=min_memory_required_in_mb, expected_type=type_hints["min_memory_required_in_mb"])
            check_type(argname="argument max_memory_required_in_mb", value=max_memory_required_in_mb, expected_type=type_hints["max_memory_required_in_mb"])
            check_type(argname="argument number_of_accelerator_devices_required", value=number_of_accelerator_devices_required, expected_type=type_hints["number_of_accelerator_devices_required"])
            check_type(argname="argument number_of_cpu_cores_required", value=number_of_cpu_cores_required, expected_type=type_hints["number_of_cpu_cores_required"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "min_memory_required_in_mb": min_memory_required_in_mb,
        }
        if max_memory_required_in_mb is not None:
            self._values["max_memory_required_in_mb"] = max_memory_required_in_mb
        if number_of_accelerator_devices_required is not None:
            self._values["number_of_accelerator_devices_required"] = number_of_accelerator_devices_required
        if number_of_cpu_cores_required is not None:
            self._values["number_of_cpu_cores_required"] = number_of_cpu_cores_required

    @builtins.property
    def min_memory_required_in_mb(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#min_memory_required_in_mb SagemakerInferenceComponent#min_memory_required_in_mb}.'''
        result = self._values.get("min_memory_required_in_mb")
        assert result is not None, "Required property 'min_memory_required_in_mb' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def max_memory_required_in_mb(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_memory_required_in_mb SagemakerInferenceComponent#max_memory_required_in_mb}.'''
        result = self._values.get("max_memory_required_in_mb")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def number_of_accelerator_devices_required(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_accelerator_devices_required SagemakerInferenceComponent#number_of_accelerator_devices_required}.'''
        result = self._values.get("number_of_accelerator_devices_required")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def number_of_cpu_cores_required(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#number_of_cpu_cores_required SagemakerInferenceComponent#number_of_cpu_cores_required}.'''
        result = self._values.get("number_of_cpu_cores_required")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsComputeResourceRequirements(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationsComputeResourceRequirementsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsComputeResourceRequirementsList",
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
            type_hints = cached_type_hints(_typecheckingstub__e0ebe2297ee1a238e5456cdde427d22a4188c47df633a48690072eb6508b613b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsComputeResourceRequirementsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e8afe6482903f490697074be58205c489429c965881802825f9df5759d6d7a14)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsComputeResourceRequirementsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d7c28751f709f77ec64677ae76a60f2f62c5173b9d75d62c79c205cc09f6b846)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsComputeResourceRequirementsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsComputeResourceRequirementsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__030822de2209ecf6716e03dce7f790ecf8b15ca50192af79c369015b7a2e5ec0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMaxMemoryRequiredInMb")
    def reset_max_memory_required_in_mb(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxMemoryRequiredInMb", []))

    @jsii.member(jsii_name="resetNumberOfAcceleratorDevicesRequired")
    def reset_number_of_accelerator_devices_required(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNumberOfAcceleratorDevicesRequired", []))

    @jsii.member(jsii_name="resetNumberOfCpuCoresRequired")
    def reset_number_of_cpu_cores_required(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNumberOfCpuCoresRequired", []))

    @builtins.property
    @jsii.member(jsii_name="maxMemoryRequiredInMbInput")
    def max_memory_required_in_mb_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxMemoryRequiredInMbInput"))

    @builtins.property
    @jsii.member(jsii_name="minMemoryRequiredInMbInput")
    def min_memory_required_in_mb_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "minMemoryRequiredInMbInput"))

    @builtins.property
    @jsii.member(jsii_name="numberOfAcceleratorDevicesRequiredInput")
    def number_of_accelerator_devices_required_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "numberOfAcceleratorDevicesRequiredInput"))

    @builtins.property
    @jsii.member(jsii_name="numberOfCpuCoresRequiredInput")
    def number_of_cpu_cores_required_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "numberOfCpuCoresRequiredInput"))

    @builtins.property
    @jsii.member(jsii_name="maxMemoryRequiredInMb")
    def max_memory_required_in_mb(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxMemoryRequiredInMb"))

    @max_memory_required_in_mb.setter
    def max_memory_required_in_mb(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__206ed6097927a17c5f1ca3d5eb46a5e04c74a1ebc8a3f52e061ff12939edc6b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxMemoryRequiredInMb", value)

    @builtins.property
    @jsii.member(jsii_name="minMemoryRequiredInMb")
    def min_memory_required_in_mb(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "minMemoryRequiredInMb"))

    @min_memory_required_in_mb.setter
    def min_memory_required_in_mb(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30bb2bee0c6de9d4f58d46c4477dec98b3e61790a0a01ff8626ac6e6990ecbed)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "minMemoryRequiredInMb", value)

    @builtins.property
    @jsii.member(jsii_name="numberOfAcceleratorDevicesRequired")
    def number_of_accelerator_devices_required(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "numberOfAcceleratorDevicesRequired"))

    @number_of_accelerator_devices_required.setter
    def number_of_accelerator_devices_required(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e29cc430af8c819e0bc331db707c78299f7f5036ab02ccb300bcfb98a27c4d4a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "numberOfAcceleratorDevicesRequired", value)

    @builtins.property
    @jsii.member(jsii_name="numberOfCpuCoresRequired")
    def number_of_cpu_cores_required(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "numberOfCpuCoresRequired"))

    @number_of_cpu_cores_required.setter
    def number_of_cpu_cores_required(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2105715825bb295ca4d09723fb4e80afc9c5d683ac1aadf9f36f8a7e9fb40d52)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "numberOfCpuCoresRequired", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0bb22da2fa6ed47c0eccf81f23a0d094b9cded3603a2402ad315dc45606eb09b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainer",
    jsii_struct_bases=[],
    name_mapping={
        "artifact_url": "artifactUrl",
        "container_metrics_config": "containerMetricsConfig",
        "environment": "environment",
        "image": "image",
    },
)
class SagemakerInferenceComponentSpecificationsContainer:
    def __init__(
        self,
        *,
        artifact_url: typing.Optional[builtins.str] = None,
        container_metrics_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        image: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param artifact_url: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#artifact_url SagemakerInferenceComponent#artifact_url}.
        :param container_metrics_config: container_metrics_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_metrics_config SagemakerInferenceComponent#container_metrics_config}
        :param environment: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#environment SagemakerInferenceComponent#environment}.
        :param image: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#image SagemakerInferenceComponent#image}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1ff56303b2fe39f5ba1cbb9ee437c688a9b468fbf4ec226a27fce7e431f311c0)
            check_type(argname="argument artifact_url", value=artifact_url, expected_type=type_hints["artifact_url"])
            check_type(argname="argument container_metrics_config", value=container_metrics_config, expected_type=type_hints["container_metrics_config"])
            check_type(argname="argument environment", value=environment, expected_type=type_hints["environment"])
            check_type(argname="argument image", value=image, expected_type=type_hints["image"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if artifact_url is not None:
            self._values["artifact_url"] = artifact_url
        if container_metrics_config is not None:
            self._values["container_metrics_config"] = container_metrics_config
        if environment is not None:
            self._values["environment"] = environment
        if image is not None:
            self._values["image"] = image

    @builtins.property
    def artifact_url(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#artifact_url SagemakerInferenceComponent#artifact_url}.'''
        result = self._values.get("artifact_url")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def container_metrics_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]]:
        '''container_metrics_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_metrics_config SagemakerInferenceComponent#container_metrics_config}
        '''
        result = self._values.get("container_metrics_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]], result)

    @builtins.property
    def environment(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#environment SagemakerInferenceComponent#environment}.'''
        result = self._values.get("environment")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def image(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#image SagemakerInferenceComponent#image}.'''
        result = self._values.get("image")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsContainer(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig",
    jsii_struct_bases=[],
    name_mapping={"metrics_endpoint": "metricsEndpoint"},
)
class SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig:
    def __init__(
        self,
        *,
        metrics_endpoint: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param metrics_endpoint: metrics_endpoint block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint SagemakerInferenceComponent#metrics_endpoint}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e4bd04e50449b051425e7ac0199bfc4a9ea2f4a6f343598e8237e1369eb2a839)
            check_type(argname="argument metrics_endpoint", value=metrics_endpoint, expected_type=type_hints["metrics_endpoint"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if metrics_endpoint is not None:
            self._values["metrics_endpoint"] = metrics_endpoint

    @builtins.property
    def metrics_endpoint(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]]:
        '''metrics_endpoint block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint SagemakerInferenceComponent#metrics_endpoint}
        '''
        result = self._values.get("metrics_endpoint")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__a9444a95236d65cc85345121f84fe4d59aa731581d76e91e1548fd4eb6edd678)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__60a90d689c4f88c91056458ebab3fb8d1227de0e9127a4698ea1b8c7ff68ad7f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b27cd49cdd1419f00d8dc9450b7c123e42e78b132532b9f282e42bdcc074de80)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint",
    jsii_struct_bases=[],
    name_mapping={
        "metrics_endpoint_path": "metricsEndpointPath",
        "metric_publish_frequency_in_seconds": "metricPublishFrequencyInSeconds",
    },
)
class SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint:
    def __init__(
        self,
        *,
        metrics_endpoint_path: builtins.str,
        metric_publish_frequency_in_seconds: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param metrics_endpoint_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint_path SagemakerInferenceComponent#metrics_endpoint_path}.
        :param metric_publish_frequency_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metric_publish_frequency_in_seconds SagemakerInferenceComponent#metric_publish_frequency_in_seconds}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3895e5d55e5725707b9d3563a103822a740cd885b69795befd369cd1f2530601)
            check_type(argname="argument metrics_endpoint_path", value=metrics_endpoint_path, expected_type=type_hints["metrics_endpoint_path"])
            check_type(argname="argument metric_publish_frequency_in_seconds", value=metric_publish_frequency_in_seconds, expected_type=type_hints["metric_publish_frequency_in_seconds"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "metrics_endpoint_path": metrics_endpoint_path,
        }
        if metric_publish_frequency_in_seconds is not None:
            self._values["metric_publish_frequency_in_seconds"] = metric_publish_frequency_in_seconds

    @builtins.property
    def metrics_endpoint_path(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metrics_endpoint_path SagemakerInferenceComponent#metrics_endpoint_path}.'''
        result = self._values.get("metrics_endpoint_path")
        assert result is not None, "Required property 'metrics_endpoint_path' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def metric_publish_frequency_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#metric_publish_frequency_in_seconds SagemakerInferenceComponent#metric_publish_frequency_in_seconds}.'''
        result = self._values.get("metric_publish_frequency_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointList",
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
            type_hints = cached_type_hints(_typecheckingstub__a4a6b3a41d63eb7adb55bc7d0eebee516372652867e77a0c616380ea9c3e0021)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fe45af034b605d59fd5bee63c5f1f66e7f605c1cb5e82ca3ae9f7807dcb8a478)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ed855832cbb58a7b2b08e7c77a274cc03d69870cebd8b0113d752695bc7f7623)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__76ae254c2681c9b82b37774259f064f9660dbbf134feabb0e69350c4c860543b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMetricPublishFrequencyInSeconds")
    def reset_metric_publish_frequency_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMetricPublishFrequencyInSeconds", []))

    @builtins.property
    @jsii.member(jsii_name="metricPublishFrequencyInSecondsInput")
    def metric_publish_frequency_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "metricPublishFrequencyInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="metricsEndpointPathInput")
    def metrics_endpoint_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "metricsEndpointPathInput"))

    @builtins.property
    @jsii.member(jsii_name="metricPublishFrequencyInSeconds")
    def metric_publish_frequency_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "metricPublishFrequencyInSeconds"))

    @metric_publish_frequency_in_seconds.setter
    def metric_publish_frequency_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0086d2062bc7e069e7e48049ea25b9996767ccbe4bcc83613fc45f2ad28c182a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "metricPublishFrequencyInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="metricsEndpointPath")
    def metrics_endpoint_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "metricsEndpointPath"))

    @metrics_endpoint_path.setter
    def metrics_endpoint_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__94e9654e723bc0e40a65add778ad14ff45308f2204f6baef7c4c723d6110d085)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "metricsEndpointPath", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__21e8bb401d70291c2f3e4b80ff482fdc0d0cf5342c8bde0aaa6cfd49f3d1a1b2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__9c87a125e98e6bf0b5a186dab29132df2dd39650d67b059f4022f183b918dea9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putMetricsEndpoint")
    def put_metrics_endpoint(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f870cc9952ada517118884f463faafb2ccca0432d18cac03194bf82855eb48a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putMetricsEndpoint", [value]))

    @jsii.member(jsii_name="resetMetricsEndpoint")
    def reset_metrics_endpoint(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMetricsEndpoint", []))

    @builtins.property
    @jsii.member(jsii_name="metricsEndpoint")
    def metrics_endpoint(
        self,
    ) -> "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointList":
        return typing.cast("SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointList", jsii.get(self, "metricsEndpoint"))

    @builtins.property
    @jsii.member(jsii_name="metricsEndpointInput")
    def metrics_endpoint_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint"]]], jsii.get(self, "metricsEndpointInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__be722dfdcf65bd49cae8452d9294efff839ddb4ed24c91ad34862f8c45b99fac)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsContainerList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerList",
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
            type_hints = cached_type_hints(_typecheckingstub__f91f4017204c25f559fb3e3a7952a3b14b4bcb28630ad1303a042df2f230bdc5)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsContainerOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f9dab0cb830683c2d3d466e44ec152847f8fe41f0d8f8900dd7891115cf46c85)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsContainerOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainer"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainer"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainer"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8d9e882d9bad355d82a3e45ab6e6a7e3059b850ba4d758b61eb001368c0a0813)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsContainerOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsContainerOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__cf454f83519f722fcb486bd301b929f0a56b9e5516e06812e565e4223828c5ed)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putContainerMetricsConfig")
    def put_container_metrics_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__be16c6eb5b57fbf2e668a76e14230691fd43597a6fe84aedf56500c80c115967)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putContainerMetricsConfig", [value]))

    @jsii.member(jsii_name="resetArtifactUrl")
    def reset_artifact_url(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetArtifactUrl", []))

    @jsii.member(jsii_name="resetContainerMetricsConfig")
    def reset_container_metrics_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainerMetricsConfig", []))

    @jsii.member(jsii_name="resetEnvironment")
    def reset_environment(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnvironment", []))

    @jsii.member(jsii_name="resetImage")
    def reset_image(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetImage", []))

    @builtins.property
    @jsii.member(jsii_name="containerMetricsConfig")
    def container_metrics_config(
        self,
    ) -> "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigList":
        return typing.cast("SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigList", jsii.get(self, "containerMetricsConfig"))

    @builtins.property
    @jsii.member(jsii_name="resolvedImage")
    def resolved_image(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resolvedImage"))

    @builtins.property
    @jsii.member(jsii_name="artifactUrlInput")
    def artifact_url_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "artifactUrlInput"))

    @builtins.property
    @jsii.member(jsii_name="containerMetricsConfigInput")
    def container_metrics_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig"]]], jsii.get(self, "containerMetricsConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="environmentInput")
    def environment_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "environmentInput"))

    @builtins.property
    @jsii.member(jsii_name="imageInput")
    def image_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "imageInput"))

    @builtins.property
    @jsii.member(jsii_name="artifactUrl")
    def artifact_url(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "artifactUrl"))

    @artifact_url.setter
    def artifact_url(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__384d1506c82dee83f93538ad3d9e0504c5602535ff3902e782600bb1df3e8de5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "artifactUrl", value)

    @builtins.property
    @jsii.member(jsii_name="environment")
    def environment(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "environment"))

    @environment.setter
    def environment(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__550431a5598d735d6d0ed5873a60223093976f6f891955a4f66656cef84bae19)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "environment", value)

    @builtins.property
    @jsii.member(jsii_name="image")
    def image(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "image"))

    @image.setter
    def image(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4efde066078cb52adff6e94cd719e317140e4aeec79ce5ab795fe623fd9e107e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "image", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainer"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainer"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsContainer"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9f415bc4e845bab5a69ff492be887d300f2237633a7471d73d78500aa1cbc4bb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsDataCacheConfig",
    jsii_struct_bases=[],
    name_mapping={"enable_caching": "enableCaching"},
)
class SagemakerInferenceComponentSpecificationsDataCacheConfig:
    def __init__(
        self,
        *,
        enable_caching: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        '''
        :param enable_caching: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enable_caching SagemakerInferenceComponent#enable_caching}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f2032d77c7b8a2ac959562e6d1d34599b6b1ddb3e463dd69cb495708e041c5b)
            check_type(argname="argument enable_caching", value=enable_caching, expected_type=type_hints["enable_caching"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "enable_caching": enable_caching,
        }

    @builtins.property
    def enable_caching(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enable_caching SagemakerInferenceComponent#enable_caching}.'''
        result = self._values.get("enable_caching")
        assert result is not None, "Required property 'enable_caching' is missing"
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsDataCacheConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationsDataCacheConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsDataCacheConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__fe13f19af1bc6730842b127b34eb7b74aeebb1a52b468b26c979a83bf795333e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsDataCacheConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b27bb8f15d6033f0b07c4652682078c9302feecbf24144349265df6163e664eb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsDataCacheConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsDataCacheConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsDataCacheConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsDataCacheConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a293783f00601d3c444f94e5de4880b3858dc8eeb948277e510ab7b607f8ab43)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsDataCacheConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsDataCacheConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a5a115a5ca57d26f147abf971464d06aa189b74dc2b397c7d318e50b56bd4b26)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="enableCachingInput")
    def enable_caching_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableCachingInput"))

    @builtins.property
    @jsii.member(jsii_name="enableCaching")
    def enable_caching(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableCaching"))

    @enable_caching.setter
    def enable_caching(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9afbe10441b09faa0452b4d89c3b93e8f49e12ea52adaf2af787d39978c720fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableCaching", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsDataCacheConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsDataCacheConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsDataCacheConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5dbcdf406b78574bd46a426675e39bed4e9323853aff90088a24c5ef624fd634)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsList",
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
            type_hints = cached_type_hints(_typecheckingstub__732fa9be3c6e4d767a838daae3814eaa53bddad080109fcad28acff560ebcedf)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__de2e2d65b7a3975e0c05b7cef25f7c6bd7a1584dd9ea65d49cfd7597747f1f55)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecifications"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecifications"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecifications"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ff2cfa7368c1277229b6a19b77d8c6ad412994fa94b380f6ba76b462ede21867)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__67877f69a09fcc98df3e4a53e4463ccc9f7aee019503f2a5d242ecd9aaa59dba)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putComputeResourceRequirements")
    def put_compute_resource_requirements(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsComputeResourceRequirements", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f8de3e8abc3c61513d409482770b6de46ec6d5487ac8b3e416faccd677ac607b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putComputeResourceRequirements", [value]))

    @jsii.member(jsii_name="putContainer")
    def put_container(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsContainer", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d28e4764cfe1a8c007dbb4526afd091091cb1f75f166a20a702a79dcf2f85bf2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putContainer", [value]))

    @jsii.member(jsii_name="putDataCacheConfig")
    def put_data_cache_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsDataCacheConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a26649d8929ed1aba3b80b3199985cee5847c05bd1c51477ea8c6ec0a1d955ec)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDataCacheConfig", [value]))

    @jsii.member(jsii_name="putSchedulingConfig")
    def put_scheduling_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsSchedulingConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4608f4713749e37717ec0d14a9e077bbfd52fcc270a1d8790c93088647da405d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSchedulingConfig", [value]))

    @jsii.member(jsii_name="putStartupParameters")
    def put_startup_parameters(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsStartupParameters", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__76f55cc624d33cd5fec6dacfca117a9647c7236f05ad979eb4c7a4079c45a14e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStartupParameters", [value]))

    @jsii.member(jsii_name="resetBaseInferenceComponentName")
    def reset_base_inference_component_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBaseInferenceComponentName", []))

    @jsii.member(jsii_name="resetComputeResourceRequirements")
    def reset_compute_resource_requirements(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetComputeResourceRequirements", []))

    @jsii.member(jsii_name="resetContainer")
    def reset_container(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainer", []))

    @jsii.member(jsii_name="resetDataCacheConfig")
    def reset_data_cache_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataCacheConfig", []))

    @jsii.member(jsii_name="resetInstanceType")
    def reset_instance_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceType", []))

    @jsii.member(jsii_name="resetModelName")
    def reset_model_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModelName", []))

    @jsii.member(jsii_name="resetSchedulingConfig")
    def reset_scheduling_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSchedulingConfig", []))

    @jsii.member(jsii_name="resetStartupParameters")
    def reset_startup_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStartupParameters", []))

    @builtins.property
    @jsii.member(jsii_name="computeResourceRequirements")
    def compute_resource_requirements(
        self,
    ) -> "SagemakerInferenceComponentSpecificationsComputeResourceRequirementsList":
        return typing.cast("SagemakerInferenceComponentSpecificationsComputeResourceRequirementsList", jsii.get(self, "computeResourceRequirements"))

    @builtins.property
    @jsii.member(jsii_name="container")
    def container(self) -> "SagemakerInferenceComponentSpecificationsContainerList":
        return typing.cast("SagemakerInferenceComponentSpecificationsContainerList", jsii.get(self, "container"))

    @builtins.property
    @jsii.member(jsii_name="dataCacheConfig")
    def data_cache_config(
        self,
    ) -> "SagemakerInferenceComponentSpecificationsDataCacheConfigList":
        return typing.cast("SagemakerInferenceComponentSpecificationsDataCacheConfigList", jsii.get(self, "dataCacheConfig"))

    @builtins.property
    @jsii.member(jsii_name="schedulingConfig")
    def scheduling_config(
        self,
    ) -> "SagemakerInferenceComponentSpecificationsSchedulingConfigList":
        return typing.cast("SagemakerInferenceComponentSpecificationsSchedulingConfigList", jsii.get(self, "schedulingConfig"))

    @builtins.property
    @jsii.member(jsii_name="startupParameters")
    def startup_parameters(
        self,
    ) -> "SagemakerInferenceComponentSpecificationsStartupParametersList":
        return typing.cast("SagemakerInferenceComponentSpecificationsStartupParametersList", jsii.get(self, "startupParameters"))

    @builtins.property
    @jsii.member(jsii_name="baseInferenceComponentNameInput")
    def base_inference_component_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "baseInferenceComponentNameInput"))

    @builtins.property
    @jsii.member(jsii_name="computeResourceRequirementsInput")
    def compute_resource_requirements_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsComputeResourceRequirements"]]], jsii.get(self, "computeResourceRequirementsInput"))

    @builtins.property
    @jsii.member(jsii_name="containerInput")
    def container_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainer"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsContainer"]]], jsii.get(self, "containerInput"))

    @builtins.property
    @jsii.member(jsii_name="dataCacheConfigInput")
    def data_cache_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsDataCacheConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsDataCacheConfig"]]], jsii.get(self, "dataCacheConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceTypeInput")
    def instance_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "instanceTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="modelNameInput")
    def model_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "modelNameInput"))

    @builtins.property
    @jsii.member(jsii_name="schedulingConfigInput")
    def scheduling_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfig"]]], jsii.get(self, "schedulingConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="startupParametersInput")
    def startup_parameters_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsStartupParameters"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsStartupParameters"]]], jsii.get(self, "startupParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="baseInferenceComponentName")
    def base_inference_component_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "baseInferenceComponentName"))

    @base_inference_component_name.setter
    def base_inference_component_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__234a17b6ad4a6b63c73e37df7b1a3914371bdaa7cbfd37718acc32764dc8ae39)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "baseInferenceComponentName", value)

    @builtins.property
    @jsii.member(jsii_name="instanceType")
    def instance_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceType"))

    @instance_type.setter
    def instance_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d42ccfa27431266a4a6573c03a412897679fbdce5dd942014fa31e1113aac927)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceType", value)

    @builtins.property
    @jsii.member(jsii_name="modelName")
    def model_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "modelName"))

    @model_name.setter
    def model_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__77285465d7165341378ef654e7cfa5911808ce8deb3ecf10f701f7b840625873)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "modelName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecifications"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecifications"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecifications"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8b98586455705c19e2a9b8665b0d5303df06fa2d01fc8368523f258267192acf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsSchedulingConfig",
    jsii_struct_bases=[],
    name_mapping={
        "placement_strategy": "placementStrategy",
        "availability_zone_balance": "availabilityZoneBalance",
    },
)
class SagemakerInferenceComponentSpecificationsSchedulingConfig:
    def __init__(
        self,
        *,
        placement_strategy: builtins.str,
        availability_zone_balance: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param placement_strategy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#placement_strategy SagemakerInferenceComponent#placement_strategy}.
        :param availability_zone_balance: availability_zone_balance block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#availability_zone_balance SagemakerInferenceComponent#availability_zone_balance}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9f1faa6d0704e1c0802fe598cefc52b18adf41ca8ea8bf7469de079f574a47f5)
            check_type(argname="argument placement_strategy", value=placement_strategy, expected_type=type_hints["placement_strategy"])
            check_type(argname="argument availability_zone_balance", value=availability_zone_balance, expected_type=type_hints["availability_zone_balance"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "placement_strategy": placement_strategy,
        }
        if availability_zone_balance is not None:
            self._values["availability_zone_balance"] = availability_zone_balance

    @builtins.property
    def placement_strategy(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#placement_strategy SagemakerInferenceComponent#placement_strategy}.'''
        result = self._values.get("placement_strategy")
        assert result is not None, "Required property 'placement_strategy' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def availability_zone_balance(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]]:
        '''availability_zone_balance block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#availability_zone_balance SagemakerInferenceComponent#availability_zone_balance}
        '''
        result = self._values.get("availability_zone_balance")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsSchedulingConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance",
    jsii_struct_bases=[],
    name_mapping={
        "enforcement_mode": "enforcementMode",
        "max_imbalance": "maxImbalance",
    },
)
class SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance:
    def __init__(
        self,
        *,
        enforcement_mode: builtins.str,
        max_imbalance: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param enforcement_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enforcement_mode SagemakerInferenceComponent#enforcement_mode}.
        :param max_imbalance: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_imbalance SagemakerInferenceComponent#max_imbalance}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c5d0cf2a8771cac68ae68ba74fed7c4926f97ef78dc9e58a2c05c962580a05c)
            check_type(argname="argument enforcement_mode", value=enforcement_mode, expected_type=type_hints["enforcement_mode"])
            check_type(argname="argument max_imbalance", value=max_imbalance, expected_type=type_hints["max_imbalance"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "enforcement_mode": enforcement_mode,
        }
        if max_imbalance is not None:
            self._values["max_imbalance"] = max_imbalance

    @builtins.property
    def enforcement_mode(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#enforcement_mode SagemakerInferenceComponent#enforcement_mode}.'''
        result = self._values.get("enforcement_mode")
        assert result is not None, "Required property 'enforcement_mode' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def max_imbalance(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#max_imbalance SagemakerInferenceComponent#max_imbalance}.'''
        result = self._values.get("max_imbalance")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceList",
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
            type_hints = cached_type_hints(_typecheckingstub__68422fbfb5e7349b869c871121c51f7535a50eab3a1e0a46961d440908a6698a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__559b43dedffd8dd43862ebbef756fe6e9d3a732b80ef66e6ef09f70a2dcfbe49)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__12d99bcd250a87d915c3f3ad20a978c6e2e3f5b15c470edf506cdd38a56da390)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1ee63bcf423ec8e3c552010e8078c51af75a71eaa8a3529d2b4bc39f81f03098)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMaxImbalance")
    def reset_max_imbalance(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxImbalance", []))

    @builtins.property
    @jsii.member(jsii_name="enforcementModeInput")
    def enforcement_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "enforcementModeInput"))

    @builtins.property
    @jsii.member(jsii_name="maxImbalanceInput")
    def max_imbalance_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxImbalanceInput"))

    @builtins.property
    @jsii.member(jsii_name="enforcementMode")
    def enforcement_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "enforcementMode"))

    @enforcement_mode.setter
    def enforcement_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cb4fbccfd43462653534c7319cace418e224cad6e296cefa0ee869da8e8ccfc9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enforcementMode", value)

    @builtins.property
    @jsii.member(jsii_name="maxImbalance")
    def max_imbalance(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxImbalance"))

    @max_imbalance.setter
    def max_imbalance(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f06a0010af955f14979cbb6c12defab2b1db3b987e6ee69cc33af13b2419d23e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxImbalance", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b958cf961be35d94de3635703fc75af43aa7237f7a81fdac1f1ade81c6a98bdf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsSchedulingConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsSchedulingConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__a9989ec663d2afeff6d6b610ee9cf6dbab6695f813cca2a705361fff9ced265e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsSchedulingConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0a3d638ae9a90da4e58ec884fb7928b0d896c8691493f8e5905b3aea33430678)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsSchedulingConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3d2d0ea2d0e3558fc49bbbcf3c89f7dfe0e8a55b6b37d599441a73b248c8329)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsSchedulingConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsSchedulingConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__107714d0b82ef41c4ce21d79aadc2f6769c35f0ce9bee5fa05fb0ba89b62bdfd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAvailabilityZoneBalance")
    def put_availability_zone_balance(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ce197982b75f4a540e90d4f39bdb50e611c5fa84782bf34a3a4d50570489fccd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAvailabilityZoneBalance", [value]))

    @jsii.member(jsii_name="resetAvailabilityZoneBalance")
    def reset_availability_zone_balance(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAvailabilityZoneBalance", []))

    @builtins.property
    @jsii.member(jsii_name="availabilityZoneBalance")
    def availability_zone_balance(
        self,
    ) -> "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceList":
        return typing.cast("SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceList", jsii.get(self, "availabilityZoneBalance"))

    @builtins.property
    @jsii.member(jsii_name="availabilityZoneBalanceInput")
    def availability_zone_balance_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance"]]], jsii.get(self, "availabilityZoneBalanceInput"))

    @builtins.property
    @jsii.member(jsii_name="placementStrategyInput")
    def placement_strategy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "placementStrategyInput"))

    @builtins.property
    @jsii.member(jsii_name="placementStrategy")
    def placement_strategy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "placementStrategy"))

    @placement_strategy.setter
    def placement_strategy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7671a2bdb480a29b7e0b435db78d18346062d9289afd92c201c3ccdb266a7349)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "placementStrategy", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsSchedulingConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsSchedulingConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsSchedulingConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30bc0794aab1fd5601344315071feaece661dffa6a0b2b4bc27c191621efcd76)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsStartupParameters",
    jsii_struct_bases=[],
    name_mapping={
        "container_startup_health_check_timeout_in_seconds": "containerStartupHealthCheckTimeoutInSeconds",
        "model_data_download_timeout_in_seconds": "modelDataDownloadTimeoutInSeconds",
    },
)
class SagemakerInferenceComponentSpecificationsStartupParameters:
    def __init__(
        self,
        *,
        container_startup_health_check_timeout_in_seconds: typing.Optional[jsii.Number] = None,
        model_data_download_timeout_in_seconds: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param container_startup_health_check_timeout_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_startup_health_check_timeout_in_seconds SagemakerInferenceComponent#container_startup_health_check_timeout_in_seconds}.
        :param model_data_download_timeout_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_data_download_timeout_in_seconds SagemakerInferenceComponent#model_data_download_timeout_in_seconds}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__43ad68672cb1669eada159556ffb7d6eb3793e64789049f9b7e56bef88eb997b)
            check_type(argname="argument container_startup_health_check_timeout_in_seconds", value=container_startup_health_check_timeout_in_seconds, expected_type=type_hints["container_startup_health_check_timeout_in_seconds"])
            check_type(argname="argument model_data_download_timeout_in_seconds", value=model_data_download_timeout_in_seconds, expected_type=type_hints["model_data_download_timeout_in_seconds"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if container_startup_health_check_timeout_in_seconds is not None:
            self._values["container_startup_health_check_timeout_in_seconds"] = container_startup_health_check_timeout_in_seconds
        if model_data_download_timeout_in_seconds is not None:
            self._values["model_data_download_timeout_in_seconds"] = model_data_download_timeout_in_seconds

    @builtins.property
    def container_startup_health_check_timeout_in_seconds(
        self,
    ) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#container_startup_health_check_timeout_in_seconds SagemakerInferenceComponent#container_startup_health_check_timeout_in_seconds}.'''
        result = self._values.get("container_startup_health_check_timeout_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def model_data_download_timeout_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#model_data_download_timeout_in_seconds SagemakerInferenceComponent#model_data_download_timeout_in_seconds}.'''
        result = self._values.get("model_data_download_timeout_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentSpecificationsStartupParameters(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentSpecificationsStartupParametersList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsStartupParametersList",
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
            type_hints = cached_type_hints(_typecheckingstub__19c2174481696deda3c8280c8f15658c5c6973f646c975f2070f680cb84c2d87)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerInferenceComponentSpecificationsStartupParametersOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__75fd6cb6cd5f0e038c5c00ed42bb5ec20f90bdcb7df16fe2d3b45cb5431059d7)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerInferenceComponentSpecificationsStartupParametersOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsStartupParameters"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsStartupParameters"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerInferenceComponentSpecificationsStartupParameters"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4cb6e8b6f340f1dbc0f1c983ff42663e9c62d6f6fdd04726f605eca0da8e0019)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerInferenceComponentSpecificationsStartupParametersOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentSpecificationsStartupParametersOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e5457e93fed00e7c6b69f240861762867ba7543a0d48ebd8050e31054939e63f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetContainerStartupHealthCheckTimeoutInSeconds")
    def reset_container_startup_health_check_timeout_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainerStartupHealthCheckTimeoutInSeconds", []))

    @jsii.member(jsii_name="resetModelDataDownloadTimeoutInSeconds")
    def reset_model_data_download_timeout_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModelDataDownloadTimeoutInSeconds", []))

    @builtins.property
    @jsii.member(jsii_name="containerStartupHealthCheckTimeoutInSecondsInput")
    def container_startup_health_check_timeout_in_seconds_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "containerStartupHealthCheckTimeoutInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="modelDataDownloadTimeoutInSecondsInput")
    def model_data_download_timeout_in_seconds_input(
        self,
    ) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "modelDataDownloadTimeoutInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="containerStartupHealthCheckTimeoutInSeconds")
    def container_startup_health_check_timeout_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "containerStartupHealthCheckTimeoutInSeconds"))

    @container_startup_health_check_timeout_in_seconds.setter
    def container_startup_health_check_timeout_in_seconds(
        self,
        value: jsii.Number,
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__055bf0c87cec0a700bad37130aac2a3d20fd35224770d57154730289bdc5a10b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "containerStartupHealthCheckTimeoutInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="modelDataDownloadTimeoutInSeconds")
    def model_data_download_timeout_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "modelDataDownloadTimeoutInSeconds"))

    @model_data_download_timeout_in_seconds.setter
    def model_data_download_timeout_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ca9ad48fbe289d093092558a8e0c4cccaf21d5cb531a33b1b3e14d317d2e4f5b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "modelDataDownloadTimeoutInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsStartupParameters"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsStartupParameters"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentSpecificationsStartupParameters"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__51231851bcd18fa750607fb0e2b8270b0ded96d505961943a0b99e970682b87f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentTimeouts",
    jsii_struct_bases=[],
    name_mapping={"create": "create", "delete": "delete", "update": "update"},
)
class SagemakerInferenceComponentTimeouts:
    def __init__(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#create SagemakerInferenceComponent#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#delete SagemakerInferenceComponent#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#update SagemakerInferenceComponent#update}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a1a8fd2cd6a1ce77689f11a823c0c067e02a4d2c2d8aec8bb830cbec8cdbfe6d)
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

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#create SagemakerInferenceComponent#create}
        '''
        result = self._values.get("create")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def delete(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#delete SagemakerInferenceComponent#delete}
        '''
        result = self._values.get("delete")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def update(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_inference_component#update SagemakerInferenceComponent#update}
        '''
        result = self._values.get("update")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerInferenceComponentTimeouts(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerInferenceComponentTimeoutsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerInferenceComponent.SagemakerInferenceComponentTimeoutsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__30dbb386270320f5b0825fd767c618bc1bd2fd0c5249568d9cbc5149cda2de87)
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
            type_hints = cached_type_hints(_typecheckingstub__aef479b9bd9881e96ddabd8767a43815761ef4f37591b0eeae3fd701bd7f90c1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "create", value)

    @builtins.property
    @jsii.member(jsii_name="delete")
    def delete(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "delete"))

    @delete.setter
    def delete(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ab6ef764b680c892dc1da080ac51e01fcc716acd872c8cf0b500dd1bbc58523c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "delete", value)

    @builtins.property
    @jsii.member(jsii_name="update")
    def update(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "update"))

    @update.setter
    def update(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4ec29403c015f85f75f9c77018a3a7f0113327f0534f55ef546a13fe26233caf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "update", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentTimeouts"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerInferenceComponentTimeouts"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__db4dd0a3793fd9b0799a32f5b49fc03cf47fdb1daad2f92d40632510f5a1960d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "SagemakerInferenceComponent",
    "SagemakerInferenceComponentConfig",
    "SagemakerInferenceComponentDeploymentConfig",
    "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration",
    "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms",
    "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsList",
    "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarmsOutputReference",
    "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationList",
    "SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationOutputReference",
    "SagemakerInferenceComponentDeploymentConfigList",
    "SagemakerInferenceComponentDeploymentConfigOutputReference",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyList",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeList",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSizeOutputReference",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyOutputReference",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeList",
    "SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSizeOutputReference",
    "SagemakerInferenceComponentRuntimeConfig",
    "SagemakerInferenceComponentRuntimeConfigList",
    "SagemakerInferenceComponentRuntimeConfigOutputReference",
    "SagemakerInferenceComponentRuntimeConfigPlacementStatus",
    "SagemakerInferenceComponentRuntimeConfigPlacementStatusList",
    "SagemakerInferenceComponentRuntimeConfigPlacementStatusOutputReference",
    "SagemakerInferenceComponentSpecification",
    "SagemakerInferenceComponentSpecificationComputeResourceRequirements",
    "SagemakerInferenceComponentSpecificationComputeResourceRequirementsList",
    "SagemakerInferenceComponentSpecificationComputeResourceRequirementsOutputReference",
    "SagemakerInferenceComponentSpecificationContainer",
    "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig",
    "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigList",
    "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint",
    "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointList",
    "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpointOutputReference",
    "SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigOutputReference",
    "SagemakerInferenceComponentSpecificationContainerList",
    "SagemakerInferenceComponentSpecificationContainerOutputReference",
    "SagemakerInferenceComponentSpecificationDataCacheConfig",
    "SagemakerInferenceComponentSpecificationDataCacheConfigList",
    "SagemakerInferenceComponentSpecificationDataCacheConfigOutputReference",
    "SagemakerInferenceComponentSpecificationList",
    "SagemakerInferenceComponentSpecificationOutputReference",
    "SagemakerInferenceComponentSpecificationSchedulingConfig",
    "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance",
    "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceList",
    "SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalanceOutputReference",
    "SagemakerInferenceComponentSpecificationSchedulingConfigList",
    "SagemakerInferenceComponentSpecificationSchedulingConfigOutputReference",
    "SagemakerInferenceComponentSpecificationStartupParameters",
    "SagemakerInferenceComponentSpecificationStartupParametersList",
    "SagemakerInferenceComponentSpecificationStartupParametersOutputReference",
    "SagemakerInferenceComponentSpecifications",
    "SagemakerInferenceComponentSpecificationsComputeResourceRequirements",
    "SagemakerInferenceComponentSpecificationsComputeResourceRequirementsList",
    "SagemakerInferenceComponentSpecificationsComputeResourceRequirementsOutputReference",
    "SagemakerInferenceComponentSpecificationsContainer",
    "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig",
    "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigList",
    "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint",
    "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointList",
    "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpointOutputReference",
    "SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigOutputReference",
    "SagemakerInferenceComponentSpecificationsContainerList",
    "SagemakerInferenceComponentSpecificationsContainerOutputReference",
    "SagemakerInferenceComponentSpecificationsDataCacheConfig",
    "SagemakerInferenceComponentSpecificationsDataCacheConfigList",
    "SagemakerInferenceComponentSpecificationsDataCacheConfigOutputReference",
    "SagemakerInferenceComponentSpecificationsList",
    "SagemakerInferenceComponentSpecificationsOutputReference",
    "SagemakerInferenceComponentSpecificationsSchedulingConfig",
    "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance",
    "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceList",
    "SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalanceOutputReference",
    "SagemakerInferenceComponentSpecificationsSchedulingConfigList",
    "SagemakerInferenceComponentSpecificationsSchedulingConfigOutputReference",
    "SagemakerInferenceComponentSpecificationsStartupParameters",
    "SagemakerInferenceComponentSpecificationsStartupParametersList",
    "SagemakerInferenceComponentSpecificationsStartupParametersOutputReference",
    "SagemakerInferenceComponentTimeouts",
    "SagemakerInferenceComponentTimeoutsOutputReference",
]

publication.publish()

def _typecheckingstub__8c8e634987e71d45fa7adb13968d33698a4336433519aa018bc745e720fa32d6(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    endpoint_name: builtins.str,
    name: builtins.str,
    deployment_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    runtime_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentRuntimeConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    specification: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecification, typing.Dict[builtins.str, typing.Any]]]]] = None,
    specifications: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecifications, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[SagemakerInferenceComponentTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    variant_name: typing.Optional[builtins.str] = None,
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

def _typecheckingstub__5dac0a2d280e3f5406c7260ca876760820b5ccc2e8f8c96cf11eca18366ddfdf(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3d3521a4673087a86b510ba52f06155b435d5aef02c565f899f4f7e9eca92ad(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c61eaf139a45d5eb9b0f0508fa52f9c2f45703bef6fa7aec0507c059a388a250(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentRuntimeConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a7eca503c99a77d91a5746270b5842e87d8ff9a89b5497f0c10bc9ff5c0d86af(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecification, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bedd58fcb2c241384ce9b6261c77fb5593c036f2b05800bdfedac809c0323dd9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecifications, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2eda48bd9d64c9fd4c766589ee44f985b2ea0e65e9355cb69b4dc7b98cfaa21d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ae5accbb838fa545790dc8061dd24e72378206a2e5cf0f6ca0b101ac3c0c9070(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b6d343619e3b65a90852f5dbadbd638468bfcb433f48eb1d68b3de0fafbbace(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bee112bd6c5255b37d3e8cbb306f27a07ec67ec03dabfe18f1ee6312ca954ac6(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1170ef25c963bbcb7be1fd44c9156a223dfc0a0901e19876d3f150f19c15ba01(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e27bdfdc037bcdb8e5ea404eecf1745a15550d95234e86f2654bf7086e912fa(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    endpoint_name: builtins.str,
    name: builtins.str,
    deployment_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    runtime_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentRuntimeConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    specification: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecification, typing.Dict[builtins.str, typing.Any]]]]] = None,
    specifications: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecifications, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[SagemakerInferenceComponentTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    variant_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e2d89ee8d0c085ca2ce4caf63a2037c542cdf9516d2ff46b25940c6864511dd(
    *,
    auto_rollback_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    rolling_update_policy: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e25c2e9cd6447339964173d3aa2e37108135bc2550cbd29c14975970a3268a50(
    *,
    alarms: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f667328f8a066882a735be489430311de4907756e28d8ff37dfe37d819236c37(
    *,
    alarm_name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ed7c4ec43adce946e81cec0a055eac0b2e84f3817f27b348b84694484871dac(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb7e1d06bf4eab4974910ac9211c0bdc89bb47164f81e6ad544c4d15eae5c0e9(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef3643d72dd2285ce89c87aeb864bca84e0cf23418e05f0dffd12cdb431dd536(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1af1780f4d4a707bd102b66cc9f91031ce94d13e5abff404574b30b64b323bda(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2cf2f1656cf3a78a1d2df5dbe95dacc42e50470681fa0e77a965fbca49e18c30(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__43a1f5f0bcd8363c067496df5ce2a348c0f6412c58405e21532db77c361ca0ec(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a14e2a595793633ec6acc0ab6bd71f10da9b9cc712db78a98fe3d4aba058926b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__475a82f7a47478b9993ff7c690818fe9a13acf61c5083f7ceb302ea92d4f5478(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__823e94e2f35075944ae58cef28b0e9fd19ea28c771feac925a5c7f94c6fdacf7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__294afada4a89a805dfb2aa1e3ddb1ca822d953b94d18d889efa79ace48533720(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9ac38c7172f6f14c4a81a1dc222d58e4c16c370ebad5dfa3e87e838f2fdc24fe(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigAutoRollbackConfigurationAlarms, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__271d93977e22f094030466e21fd84046a7ea1f7183c8c1514457b6342ce4b5b8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__996e74c78952827050204bab985994d98214bacdac05bd3c9490d1c628b01133(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d46830384f400b2ba80c8dede845bc52cf8489c8e9194b62d658cc6759a31308(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__053c88cc21ea7de9adf02670b86d98d2d15293ff6f1379de018373c740b0a33b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentDeploymentConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11b4791eb3dc9b5f67e0921435d2e17e70c5f74d9e2e8a02be59f89186d4f6dd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14922d53a793cbc67b55f7fc3a4082509cdf57cea6f19aa057fab910937d0088(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigAutoRollbackConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d86165494128d8670cd0cc2da9d00d6a14769df44f1202ada61000b4b0e3c309(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__54b2ffe82c32ef6f5f29702a44f9e8abda5d9a2744b658ae2ab894c99b09d7b4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentDeploymentConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cad4001226d1d344b265ab4307d779f86224456ad248552a4948eaf10e4b4703(
    *,
    wait_interval_in_seconds: jsii.Number,
    maximum_batch_size: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize, typing.Dict[builtins.str, typing.Any]]]]] = None,
    maximum_execution_timeout_in_seconds: typing.Optional[jsii.Number] = None,
    rollback_maximum_batch_size: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ec9d7f3b12c71d9532a3320a107deb84464e299da482d7b2a8979e5a782bc353(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9bc615d1a044af0046b6d765755dd12a09225a27247de7e93acf4f8374aed7d5(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f97e0a3d5fa73cb6099d3abf779332b1295677f9b1c6472801a072334348fef4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a17f782133f30a4fda88bd9a96e5fdbcf764486f14e6fc453a9c3bf5d3302bf0(
    *,
    type: builtins.str,
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b50c660b0965d080a0580d57f649035721e3f4974a5d1a35ac63ada10f5da207(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a0195dab19219901a80b5128ba86f95038cd9fee5f51f1ac374d2c64b6fc2cf3(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca1e1d3e03114f4dbb04573037031d8745f20cf25668ef5d285975c1fb6dc910(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6762be05bc4aef56886a121318e3759cf9c4b9a7048850981307ad1a9412bce7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f55820b5f237efc370ad6eb317e762fcacb9e399883c56e431d39b65a9f57d44(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1e57c41074f49ac03f4e1ece1493cd69fa5832d0dc1e613502474360166da923(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a0f80cf6bf3e045023526adc135ea7ab3319b6c5507563c560c38d49d6644cb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c9d057f3bd9a615f67d534cf2b9e8f6a83a4ead4324ccd88b2ff1cfe3fb285a7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__89456ac9464331503082f987e7df62cd01e74e3d1505cd2c3cf1d6badc24b09a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyMaximumBatchSize, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__629cbbc4e6f2e16943d7f05a70842973604ebc0477acf109483c8398cdf08028(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a595eaaeb4abaa7bdfea7c44fd12c80bcb60df90acc2ed0cb1ebf905574482be(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__51407518d3e89e23784b71f185a3cc8a99c2d5a8dca97f5aa0bd082c401ea793(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__73ffc0e62b62c67479032e8d2f8ec577307dc0d52bb6793c826e1cdd4e9c0263(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicy]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__27470edd7dfd76605c3cb5f6fb12cf548d90ee7b35a6762b7b785be49a965598(
    *,
    type: builtins.str,
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fee809fc428e40bc511417d8f4a9aed52e08d29652140674f10c1aa714dffc2e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a9337ef95b3fd21086c6c1ad911a1c6072c8567fac73c2a08b7423f3c5042502(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__47cad48cf5b0011b272486ed5d3cd7b09efb517cf3251e172a2eee2cdbe63a54(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bc81b670d2f8b60e22eb550016c45faa5496ab2f28267db6081ca4ca38350b2e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a0c41c79a2b2f1c122a708add7a32fe085759a99010d9b7e8744099d42f70c13(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__80ea0bcb4d00c5c7f8d7da339bc8efaaba6a7050ca4bcc35df5a5faa7052277a(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d32c066bd0a73f7c1c4073a66374871e648f98e53ec6b295e076829429a322b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentDeploymentConfigRollingUpdatePolicyRollbackMaximumBatchSize]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__988e2decb7b80045cacc23c8951850c7bc0f3df43d1d7f38a1c76ddeaa9d1266(
    *,
    copy_count: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f861064cdb4c2097393761b827a1c1eb6f9883366b70366e8da3ff179e34146(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__18117a2e8837ff8f6c6e859d601aabd1682e565fa73f04157fc43f795c0c8d32(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__715720fa5ba75cf00d3bb47693fad1c4d747d8d403148b7b014fce6e66923cbc(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentRuntimeConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa13c3de91a907446e183c55fa53b433962a572bb338a392ae20c5e6146ba178(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__21e725eae15d98e955dc21bb3f6e2b00287fca8efb98392fd3d7e29fae0ecc80(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c1ec6c7f7c5597511c2b105e340dc66eac6f60d40389af97f2b7d66a7d7ad6c8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentRuntimeConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dab5573dee088c4ab97384f15795caa5d16d01bfd40a5fc15e1841a5f9ae5af9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d09c4aab8d008a8c63e558195adc30ab7d13786cbd79ebddc898767ab08b1835(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1108ef24acdc23a82595397845e4d16fe93129dd502bfc33d5ca164bc432f92d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__acafbf1928a1ac0a5f2a8911ca22d5d2419f6e0955edfd56df3fbed5d1af4b54(
    value: typing.Optional[SagemakerInferenceComponentRuntimeConfigPlacementStatus],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79a77112892bac74d263716c0d44ea27f60df94e1520b82c9bcd7aab005435bb(
    *,
    base_inference_component_name: typing.Optional[builtins.str] = None,
    compute_resource_requirements: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationComputeResourceRequirements, typing.Dict[builtins.str, typing.Any]]]]] = None,
    container: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationContainer, typing.Dict[builtins.str, typing.Any]]]]] = None,
    data_cache_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationDataCacheConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    instance_type: typing.Optional[builtins.str] = None,
    model_name: typing.Optional[builtins.str] = None,
    scheduling_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationSchedulingConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    startup_parameters: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationStartupParameters, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__875b4de6f8a0db832ce5427fa917e4b45702a8938929d0fce951a5f7601c375f(
    *,
    min_memory_required_in_mb: jsii.Number,
    max_memory_required_in_mb: typing.Optional[jsii.Number] = None,
    number_of_accelerator_devices_required: typing.Optional[jsii.Number] = None,
    number_of_cpu_cores_required: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c719860e9ba2159eb496d8113f9872b8d35b3ad6ce3a35027b0b6f772d8fd165(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ffd15dff5e98e44cb93a95f681b06f82250efefdd3723315e398345ec37659d1(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6e3464f5d51ed1f041c7055c43dd74127b5304180caf58d96f000e3c3dc89dff(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationComputeResourceRequirements]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ecbe6c770c582274975bea0a6bad949489442f4e77d870433489d829ecbd540(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__09afad3b7d6c3c7123e10f8c1a959c57bc49d1007323190ce5802ec6f3bf66fb(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2066962f990c5b41479880ffbc755d47b186eb3a3385c1cea1d4926f6e73851(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83d21a650dcd19d693bba1f4c617ccc334fe4f2ebd0734e6699f541b2a5ce938(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e5f208b377a9a6c296fcdf8a4cec0f3644f880ee8244366581c54d231c97f988(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4d8f7877cc4453918f814659255a468ca0fd6c6bf45442b91eeb43d7db1b46f6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationComputeResourceRequirements]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ebc3a953fe3dc9ed2825aca3e34886c95e7ec99e8164ad916774b6c9c34d3c7(
    *,
    artifact_url: typing.Optional[builtins.str] = None,
    container_metrics_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    image: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__acf5dfc97b25243af73272ed555b731ebe11e06b8e0c8fae01883937c5e660b5(
    *,
    metrics_endpoint: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__81db89785bceef9eda5ef8f5a4434d83fa6ad7141cdef2c7272542b003e699cc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cda81861657041b3602b65894b8fb2f826762be1fa23eacd1602e58cb704108c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5989bf4df8bc1d28c605fb2ad6c02476eabd1086c350b2f678939dd3c6506562(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__47a379017ef11bb73e8d937e916a35addb9742fe79c1381851f820a683ad6e09(
    *,
    metrics_endpoint_path: builtins.str,
    metric_publish_frequency_in_seconds: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__13e1d42e02e50d13bca71b4f552c3a6abddaa17c809777987d8439327dd6a5e0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c3a949d4c41cca59c0374c727dec0cb157c1a0a7a54eaac449fd55cf68a5f5c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ef53e421c05207f3c6f1e49b11ce3f3d4a498812b7dee0285b14882bf7ef558(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ddf94a492f828bc83fb5c88ed37929ee94696588deeb65ce65ae1945a25dc517(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e7fe99a930bcc8e10055fde60c565957b4904b1f1dcfeacc18e9cab7bedfeae8(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8dc5de7c7fc5aed10f4df32b7127abb20eb610ef0ce1b1e2bb208ca29744517(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d508e1831754f47bd4e995f410518069ea534edba29ecc56b5f49fd12f59df82(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a64d9968305ccb4532d8ef40d8d47372535e7a46c502810d850c6c39b706c79d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0036d27d7ee16b4199bad7bc94c22140508f11f605951c13492836c1e4710d08(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationContainerContainerMetricsConfigMetricsEndpoint, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0667675786f693c14b2d9c1f23e6e1a60990f022c1b67a2309aa1a809af7efe2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__680ff1bb543ace34af4b6acbfd0aa654f42abd53c25a8e7962a809c14010d36a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f0ec3fd3baae8bc81b40105f50ec730f328b8bf4c3f7d57d74b073d7f780f1f0(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0685e4d34027e03a6d2aefbcb4213ac89ca0f7e2dfa673ad754de6baaaddea33(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationContainer]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bb853145db8e33dfbfab512aac42ccd6aeb22318ff089edc1504f578fc89941a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6e1a7f5fa0b8c5f6b05f0ddc87eb721146cf534c7f3e17befcd4eb5b437d65df(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationContainerContainerMetricsConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56d0ddbeafe0fd13929fe14716b4e80015ae31f557cfae8d2587764cf2674d44(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c510575ab75dddfb8cf2158483ad5c88f452e20c0813fcd8a25470267677007(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0b3ac34df410acca3c20500ccbde591ecd95179dc0cbc2bf2ea6a68fa3770e87(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__680f1cfdcc1c3bdaa767040a40791fee7f3256a1b0401b6c9e74dc5e0daa4788(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationContainer]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fcdbeb47c3cee5a2218b67f35d0c13cd33ec00f7ab4f0cc017aaf6df1c5b2dda(
    *,
    enable_caching: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ce545c1ba67b0c7df6883288d9728491219f21a515c063616081925cc33806a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d62237450b0cfd23506ca6cf104bc3352c01240005f5049b930e350b789acf77(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2fe58bcf1672ff26b0e8dcbb6da08c683c974b954ad1abfd8a8bed4cffd01bbc(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationDataCacheConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2da98972ef0182e80a3c193a9c88558f154bbb02d2fbdbcc472e612963b5f683(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9fb3139d7cc5e353aaff4a1c612f8ca6d5385e56eb31e8b5295733cda52fd419(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bce93e6cb057dc9a21020b8fae80257e0d4955a847c918779ccd948bb7389692(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationDataCacheConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd198993291583bd884e05c6583577166d738333919b008c059316de95cb677c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f900e1314f42360a86896b6fa5c9cfcfa1ca011544867f3d1025017937bf72ad(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__356c5f824ac6707a53e2e642f572d1de4eb5d8906de4f508d669e2a6e589b3ad(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecification]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d1c3444bef3af0cc10b9aa610b96dc98d4446566fa4c77085924c5809b3878e6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0faaa3b49171d9e3443dd574a772a0e9b41e1b078612534ac74f19edf2e5a8be(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationComputeResourceRequirements, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d2ae4980948e03bdd911d7ef269e13b8dd150b9612a2b8b2f31a7e6f3b5f3efc(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationContainer, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__493f6b312d9dd1add73f55cc1ad3078f9f742017fd8bd66d2468a015a5b4ba80(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationDataCacheConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__08a8ff7bfae1d24302d2447aec2ce457861da297384a7e600c5f4b07ed4852b1(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationSchedulingConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a70c78a314560ad744d4bef589f5748f1dafec2234fbbcf244a89abc2cd4baba(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationStartupParameters, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__49568eb28e11f91addf76c25d3e0fd3a981b9c60fd41991f3b040cc1aa25e5f3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5cd707afced8da1b5045746f7bc7d08e28bb83493568c0ae53e6e9f69dd3781b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f4e4c2ecdd1539e5fabcc16c780e5cfbfdcb98d6d19273fdcc19c26ee57f5876(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d3385ef8557ca9d87cc838c5aae89e639f0f98b22a7c4edc44a0735ab3f0d14(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecification]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__67bca2209c95157b986bb83d667e2456ebcd836296087e688c8b49d809bc4e4d(
    *,
    placement_strategy: builtins.str,
    availability_zone_balance: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eef6275acf5f2eac0b078e7d73cc5adba0ab244a3c0eac93dedff5bc66e8177c(
    *,
    enforcement_mode: builtins.str,
    max_imbalance: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1301b221e7ba0f0beb8f1ccdc058f34cc4e044e54d1b18f4b7b65a375ca8f3dc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ad83afd8eb40d6159f6da373f320d0653317f3cfd90ca1d42d81e97f09dc2732(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d607ae4faf01e0933eeccc7115eeed89469772b247b21a13837d61829adfac11(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b450a24d649390a3d55a96a85101ca5e24640bf7c2ec5b319b14e722336d34c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__371a1620585ad7748aa5a9a1be441b905670f0c71370b0e2ce74c9e7807c37e5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8dd0dfb1e8fa13c523c921ef865d4b21625b63c6fd9592939b16ddcb78f8b79(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__46c350c8d93028993d51a551a3280bd491f6c44a2161125fb9fe4f77525b26e0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__292dae0cac488158287fb09c9e010ac74f89cbc3bddab86aca80fc5f6ccf6786(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bc982a93be9b4eb996551addd6a15c261c37a7eab167b0fca22f9768398e61bf(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e67da060972ca0caeda5af319693efdb78bd42f2311bf84c0fed4edd66772f8b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationSchedulingConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__275a90378362b036c04b2daf184cdb59b64d741c9b6c30e1bb57564340d9c330(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e6bb520e2e8fa0aa31e5d7c4704b34f0f49f575cba4b8a3b340a07c4a45c3e15(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationSchedulingConfigAvailabilityZoneBalance, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f3d070aee522f1908b00a1b6b4824bda82703b853f28893dda3b4ff9b524805(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2155f2fbcfc6311a87f17899aecb32f4c86fc80271a2d62491659c5dca00f0e0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationSchedulingConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f24aa523215306af7f206fc0bdf61624f7a6a1ff769a2406b4765b9b6ca4339a(
    *,
    container_startup_health_check_timeout_in_seconds: typing.Optional[jsii.Number] = None,
    model_data_download_timeout_in_seconds: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4f98a72cfc4b117402b5852e05b06864a8f2b86d65d12f9360b2b27a5a29492(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1fbaef17082706afc58cce79513b65daa2f2c910edf09afa12b6ab018313b9ae(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d18c9f32d903c5737071a1b4213479c9b8973e975d9c0dde560bfbfb38b6f2a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationStartupParameters]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eb5f231790bdf5a7f9010941ecb6053b4676f3afd2b2a508fd692714c499c7e1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d532ba3e11d48ea3e7b976babcb6bd606812b34f4b60fa3f68e164f5b2e8a569(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4e8e7675a5aa11811b81b780b6aa76d598e968ccdb8de6ecd2f8b4938792bae2(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b48f6cca63956e081cde1636b1ad8d0cca51639aa95206713ff84fe06b7bd8f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationStartupParameters]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3cd1abb23f83d82b8528eebcaf919731ab04bc06fae19dbff4d55374d543a680(
    *,
    base_inference_component_name: typing.Optional[builtins.str] = None,
    compute_resource_requirements: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsComputeResourceRequirements, typing.Dict[builtins.str, typing.Any]]]]] = None,
    container: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsContainer, typing.Dict[builtins.str, typing.Any]]]]] = None,
    data_cache_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsDataCacheConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    instance_type: typing.Optional[builtins.str] = None,
    model_name: typing.Optional[builtins.str] = None,
    scheduling_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsSchedulingConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    startup_parameters: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsStartupParameters, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3ca66e660bd8ce329ad84f38f401be1e7076abbafe532fabfb4df1bc10d7f214(
    *,
    min_memory_required_in_mb: jsii.Number,
    max_memory_required_in_mb: typing.Optional[jsii.Number] = None,
    number_of_accelerator_devices_required: typing.Optional[jsii.Number] = None,
    number_of_cpu_cores_required: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e0ebe2297ee1a238e5456cdde427d22a4188c47df633a48690072eb6508b613b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e8afe6482903f490697074be58205c489429c965881802825f9df5759d6d7a14(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d7c28751f709f77ec64677ae76a60f2f62c5173b9d75d62c79c205cc09f6b846(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsComputeResourceRequirements]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__030822de2209ecf6716e03dce7f790ecf8b15ca50192af79c369015b7a2e5ec0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__206ed6097927a17c5f1ca3d5eb46a5e04c74a1ebc8a3f52e061ff12939edc6b1(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30bb2bee0c6de9d4f58d46c4477dec98b3e61790a0a01ff8626ac6e6990ecbed(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e29cc430af8c819e0bc331db707c78299f7f5036ab02ccb300bcfb98a27c4d4a(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2105715825bb295ca4d09723fb4e80afc9c5d683ac1aadf9f36f8a7e9fb40d52(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0bb22da2fa6ed47c0eccf81f23a0d094b9cded3603a2402ad315dc45606eb09b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsComputeResourceRequirements]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ff56303b2fe39f5ba1cbb9ee437c688a9b468fbf4ec226a27fce7e431f311c0(
    *,
    artifact_url: typing.Optional[builtins.str] = None,
    container_metrics_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    image: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4bd04e50449b051425e7ac0199bfc4a9ea2f4a6f343598e8237e1369eb2a839(
    *,
    metrics_endpoint: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a9444a95236d65cc85345121f84fe4d59aa731581d76e91e1548fd4eb6edd678(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60a90d689c4f88c91056458ebab3fb8d1227de0e9127a4698ea1b8c7ff68ad7f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b27cd49cdd1419f00d8dc9450b7c123e42e78b132532b9f282e42bdcc074de80(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3895e5d55e5725707b9d3563a103822a740cd885b69795befd369cd1f2530601(
    *,
    metrics_endpoint_path: builtins.str,
    metric_publish_frequency_in_seconds: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a4a6b3a41d63eb7adb55bc7d0eebee516372652867e77a0c616380ea9c3e0021(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fe45af034b605d59fd5bee63c5f1f66e7f605c1cb5e82ca3ae9f7807dcb8a478(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ed855832cbb58a7b2b08e7c77a274cc03d69870cebd8b0113d752695bc7f7623(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__76ae254c2681c9b82b37774259f064f9660dbbf134feabb0e69350c4c860543b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0086d2062bc7e069e7e48049ea25b9996767ccbe4bcc83613fc45f2ad28c182a(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__94e9654e723bc0e40a65add778ad14ff45308f2204f6baef7c4c723d6110d085(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__21e8bb401d70291c2f3e4b80ff482fdc0d0cf5342c8bde0aaa6cfd49f3d1a1b2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c87a125e98e6bf0b5a186dab29132df2dd39650d67b059f4022f183b918dea9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f870cc9952ada517118884f463faafb2ccca0432d18cac03194bf82855eb48a4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfigMetricsEndpoint, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__be722dfdcf65bd49cae8452d9294efff839ddb4ed24c91ad34862f8c45b99fac(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f91f4017204c25f559fb3e3a7952a3b14b4bcb28630ad1303a042df2f230bdc5(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f9dab0cb830683c2d3d466e44ec152847f8fe41f0d8f8900dd7891115cf46c85(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d9e882d9bad355d82a3e45ab6e6a7e3059b850ba4d758b61eb001368c0a0813(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsContainer]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf454f83519f722fcb486bd301b929f0a56b9e5516e06812e565e4223828c5ed(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__be16c6eb5b57fbf2e668a76e14230691fd43597a6fe84aedf56500c80c115967(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsContainerContainerMetricsConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__384d1506c82dee83f93538ad3d9e0504c5602535ff3902e782600bb1df3e8de5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__550431a5598d735d6d0ed5873a60223093976f6f891955a4f66656cef84bae19(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4efde066078cb52adff6e94cd719e317140e4aeec79ce5ab795fe623fd9e107e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f415bc4e845bab5a69ff492be887d300f2237633a7471d73d78500aa1cbc4bb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsContainer]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f2032d77c7b8a2ac959562e6d1d34599b6b1ddb3e463dd69cb495708e041c5b(
    *,
    enable_caching: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fe13f19af1bc6730842b127b34eb7b74aeebb1a52b468b26c979a83bf795333e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b27bb8f15d6033f0b07c4652682078c9302feecbf24144349265df6163e664eb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a293783f00601d3c444f94e5de4880b3858dc8eeb948277e510ab7b607f8ab43(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsDataCacheConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a5a115a5ca57d26f147abf971464d06aa189b74dc2b397c7d318e50b56bd4b26(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9afbe10441b09faa0452b4d89c3b93e8f49e12ea52adaf2af787d39978c720fd(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5dbcdf406b78574bd46a426675e39bed4e9323853aff90088a24c5ef624fd634(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsDataCacheConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__732fa9be3c6e4d767a838daae3814eaa53bddad080109fcad28acff560ebcedf(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__de2e2d65b7a3975e0c05b7cef25f7c6bd7a1584dd9ea65d49cfd7597747f1f55(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ff2cfa7368c1277229b6a19b77d8c6ad412994fa94b380f6ba76b462ede21867(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecifications]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__67877f69a09fcc98df3e4a53e4463ccc9f7aee019503f2a5d242ecd9aaa59dba(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f8de3e8abc3c61513d409482770b6de46ec6d5487ac8b3e416faccd677ac607b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsComputeResourceRequirements, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d28e4764cfe1a8c007dbb4526afd091091cb1f75f166a20a702a79dcf2f85bf2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsContainer, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a26649d8929ed1aba3b80b3199985cee5847c05bd1c51477ea8c6ec0a1d955ec(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsDataCacheConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4608f4713749e37717ec0d14a9e077bbfd52fcc270a1d8790c93088647da405d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsSchedulingConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__76f55cc624d33cd5fec6dacfca117a9647c7236f05ad979eb4c7a4079c45a14e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsStartupParameters, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__234a17b6ad4a6b63c73e37df7b1a3914371bdaa7cbfd37718acc32764dc8ae39(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d42ccfa27431266a4a6573c03a412897679fbdce5dd942014fa31e1113aac927(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__77285465d7165341378ef654e7cfa5911808ce8deb3ecf10f701f7b840625873(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8b98586455705c19e2a9b8665b0d5303df06fa2d01fc8368523f258267192acf(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecifications]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f1faa6d0704e1c0802fe598cefc52b18adf41ca8ea8bf7469de079f574a47f5(
    *,
    placement_strategy: builtins.str,
    availability_zone_balance: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8c5d0cf2a8771cac68ae68ba74fed7c4926f97ef78dc9e58a2c05c962580a05c(
    *,
    enforcement_mode: builtins.str,
    max_imbalance: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__68422fbfb5e7349b869c871121c51f7535a50eab3a1e0a46961d440908a6698a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__559b43dedffd8dd43862ebbef756fe6e9d3a732b80ef66e6ef09f70a2dcfbe49(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__12d99bcd250a87d915c3f3ad20a978c6e2e3f5b15c470edf506cdd38a56da390(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ee63bcf423ec8e3c552010e8078c51af75a71eaa8a3529d2b4bc39f81f03098(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb4fbccfd43462653534c7319cace418e224cad6e296cefa0ee869da8e8ccfc9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f06a0010af955f14979cbb6c12defab2b1db3b987e6ee69cc33af13b2419d23e(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b958cf961be35d94de3635703fc75af43aa7237f7a81fdac1f1ade81c6a98bdf(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a9989ec663d2afeff6d6b610ee9cf6dbab6695f813cca2a705361fff9ced265e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0a3d638ae9a90da4e58ec884fb7928b0d896c8691493f8e5905b3aea33430678(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3d2d0ea2d0e3558fc49bbbcf3c89f7dfe0e8a55b6b37d599441a73b248c8329(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsSchedulingConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__107714d0b82ef41c4ce21d79aadc2f6769c35f0ce9bee5fa05fb0ba89b62bdfd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ce197982b75f4a540e90d4f39bdb50e611c5fa84782bf34a3a4d50570489fccd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerInferenceComponentSpecificationsSchedulingConfigAvailabilityZoneBalance, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7671a2bdb480a29b7e0b435db78d18346062d9289afd92c201c3ccdb266a7349(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30bc0794aab1fd5601344315071feaece661dffa6a0b2b4bc27c191621efcd76(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsSchedulingConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__43ad68672cb1669eada159556ffb7d6eb3793e64789049f9b7e56bef88eb997b(
    *,
    container_startup_health_check_timeout_in_seconds: typing.Optional[jsii.Number] = None,
    model_data_download_timeout_in_seconds: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__19c2174481696deda3c8280c8f15658c5c6973f646c975f2070f680cb84c2d87(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__75fd6cb6cd5f0e038c5c00ed42bb5ec20f90bdcb7df16fe2d3b45cb5431059d7(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4cb6e8b6f340f1dbc0f1c983ff42663e9c62d6f6fdd04726f605eca0da8e0019(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerInferenceComponentSpecificationsStartupParameters]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e5457e93fed00e7c6b69f240861762867ba7543a0d48ebd8050e31054939e63f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__055bf0c87cec0a700bad37130aac2a3d20fd35224770d57154730289bdc5a10b(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca9ad48fbe289d093092558a8e0c4cccaf21d5cb531a33b1b3e14d317d2e4f5b(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__51231851bcd18fa750607fb0e2b8270b0ded96d505961943a0b99e970682b87f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentSpecificationsStartupParameters]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a1a8fd2cd6a1ce77689f11a823c0c067e02a4d2c2d8aec8bb830cbec8cdbfe6d(
    *,
    create: typing.Optional[builtins.str] = None,
    delete: typing.Optional[builtins.str] = None,
    update: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30dbb386270320f5b0825fd767c618bc1bd2fd0c5249568d9cbc5149cda2de87(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aef479b9bd9881e96ddabd8767a43815761ef4f37591b0eeae3fd701bd7f90c1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab6ef764b680c892dc1da080ac51e01fcc716acd872c8cf0b500dd1bbc58523c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4ec29403c015f85f75f9c77018a3a7f0113327f0534f55ef546a13fe26233caf(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__db4dd0a3793fd9b0799a32f5b49fc03cf47fdb1daad2f92d40632510f5a1960d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerInferenceComponentTimeouts]],
) -> None:
    """Type checking stubs"""
    pass
