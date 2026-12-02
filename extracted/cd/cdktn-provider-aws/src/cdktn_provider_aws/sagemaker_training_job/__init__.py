r'''
# `aws_sagemaker_training_job`

Refer to the Terraform Registry for docs: [`aws_sagemaker_training_job`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job).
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


class SagemakerTrainingJob(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJob",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job aws_sagemaker_training_job}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        role_arn: builtins.str,
        training_job_name: builtins.str,
        algorithm_specification: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecification", typing.Dict[builtins.str, typing.Any]]]]] = None,
        checkpoint_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobCheckpointConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        debug_hook_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugHookConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        debug_rule_configurations: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugRuleConfigurations", typing.Dict[builtins.str, typing.Any]]]]] = None,
        delete_model_packages_on_destroy: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        delete_vpc_enis_on_destroy: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        enable_inter_container_traffic_encryption: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        enable_managed_spot_training: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        enable_network_isolation: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        experiment_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobExperimentConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        hyper_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        infra_check_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInfraCheckConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        input_data_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        mlflow_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobMlflowConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        model_package_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobModelPackageConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        output_data_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobOutputDataConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        profiler_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobProfilerConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        profiler_rule_configurations: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobProfilerRuleConfigurations", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        remote_debug_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobRemoteDebugConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        resource_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        retry_strategy: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobRetryStrategy", typing.Dict[builtins.str, typing.Any]]]]] = None,
        serverless_job_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobServerlessJobConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        session_chaining_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobSessionChainingConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        stopping_condition: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobStoppingCondition", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        tensor_board_output_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobTensorBoardOutputConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        timeouts: typing.Optional[typing.Union["SagemakerTrainingJobTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        vpc_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobVpcConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job aws_sagemaker_training_job} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#role_arn SagemakerTrainingJob#role_arn}.
        :param training_job_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_job_name SagemakerTrainingJob#training_job_name}.
        :param algorithm_specification: algorithm_specification block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#algorithm_specification SagemakerTrainingJob#algorithm_specification}
        :param checkpoint_config: checkpoint_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#checkpoint_config SagemakerTrainingJob#checkpoint_config}
        :param debug_hook_config: debug_hook_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#debug_hook_config SagemakerTrainingJob#debug_hook_config}
        :param debug_rule_configurations: debug_rule_configurations block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#debug_rule_configurations SagemakerTrainingJob#debug_rule_configurations}
        :param delete_model_packages_on_destroy: Whether to delete model packages in the configured model package group when destroying the training job. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete_model_packages_on_destroy SagemakerTrainingJob#delete_model_packages_on_destroy}
        :param delete_vpc_enis_on_destroy: Whether to delete detached VPC ENIs that SageMaker may leave behind when destroying the training job. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete_vpc_enis_on_destroy SagemakerTrainingJob#delete_vpc_enis_on_destroy}
        :param enable_inter_container_traffic_encryption: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_inter_container_traffic_encryption SagemakerTrainingJob#enable_inter_container_traffic_encryption}.
        :param enable_managed_spot_training: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_managed_spot_training SagemakerTrainingJob#enable_managed_spot_training}.
        :param enable_network_isolation: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_network_isolation SagemakerTrainingJob#enable_network_isolation}.
        :param environment: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#environment SagemakerTrainingJob#environment}.
        :param experiment_config: experiment_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#experiment_config SagemakerTrainingJob#experiment_config}
        :param hyper_parameters: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hyper_parameters SagemakerTrainingJob#hyper_parameters}.
        :param infra_check_config: infra_check_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#infra_check_config SagemakerTrainingJob#infra_check_config}
        :param input_data_config: input_data_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#input_data_config SagemakerTrainingJob#input_data_config}
        :param mlflow_config: mlflow_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_config SagemakerTrainingJob#mlflow_config}
        :param model_package_config: model_package_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#model_package_config SagemakerTrainingJob#model_package_config}
        :param output_data_config: output_data_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#output_data_config SagemakerTrainingJob#output_data_config}
        :param profiler_config: profiler_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiler_config SagemakerTrainingJob#profiler_config}
        :param profiler_rule_configurations: profiler_rule_configurations block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiler_rule_configurations SagemakerTrainingJob#profiler_rule_configurations}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#region SagemakerTrainingJob#region}
        :param remote_debug_config: remote_debug_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#remote_debug_config SagemakerTrainingJob#remote_debug_config}
        :param resource_config: resource_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#resource_config SagemakerTrainingJob#resource_config}
        :param retry_strategy: retry_strategy block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#retry_strategy SagemakerTrainingJob#retry_strategy}
        :param serverless_job_config: serverless_job_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#serverless_job_config SagemakerTrainingJob#serverless_job_config}
        :param session_chaining_config: session_chaining_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#session_chaining_config SagemakerTrainingJob#session_chaining_config}
        :param stopping_condition: stopping_condition block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#stopping_condition SagemakerTrainingJob#stopping_condition}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#tags SagemakerTrainingJob#tags}.
        :param tensor_board_output_config: tensor_board_output_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#tensor_board_output_config SagemakerTrainingJob#tensor_board_output_config}
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#timeouts SagemakerTrainingJob#timeouts}
        :param vpc_config: vpc_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#vpc_config SagemakerTrainingJob#vpc_config}
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0324fdc3f185c3377d75e85f0e6cec6c6d3a9cbbb7afa7b656a6c0c5cd252286)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = SagemakerTrainingJobConfig(
            role_arn=role_arn,
            training_job_name=training_job_name,
            algorithm_specification=algorithm_specification,
            checkpoint_config=checkpoint_config,
            debug_hook_config=debug_hook_config,
            debug_rule_configurations=debug_rule_configurations,
            delete_model_packages_on_destroy=delete_model_packages_on_destroy,
            delete_vpc_enis_on_destroy=delete_vpc_enis_on_destroy,
            enable_inter_container_traffic_encryption=enable_inter_container_traffic_encryption,
            enable_managed_spot_training=enable_managed_spot_training,
            enable_network_isolation=enable_network_isolation,
            environment=environment,
            experiment_config=experiment_config,
            hyper_parameters=hyper_parameters,
            infra_check_config=infra_check_config,
            input_data_config=input_data_config,
            mlflow_config=mlflow_config,
            model_package_config=model_package_config,
            output_data_config=output_data_config,
            profiler_config=profiler_config,
            profiler_rule_configurations=profiler_rule_configurations,
            region=region,
            remote_debug_config=remote_debug_config,
            resource_config=resource_config,
            retry_strategy=retry_strategy,
            serverless_job_config=serverless_job_config,
            session_chaining_config=session_chaining_config,
            stopping_condition=stopping_condition,
            tags=tags,
            tensor_board_output_config=tensor_board_output_config,
            timeouts=timeouts,
            vpc_config=vpc_config,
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
        '''Generates CDKTN code for importing a SagemakerTrainingJob resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the SagemakerTrainingJob to import.
        :param import_from_id: The id of the existing SagemakerTrainingJob that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the SagemakerTrainingJob to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8452b705907eca0fdafb78423441cc0f79f379996630a2ba544759a7cad478ea)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putAlgorithmSpecification")
    def put_algorithm_specification(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecification", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2dc3f92c8ab25393d856edcec19fc68d8f4afca8b782825450bda84440421676)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAlgorithmSpecification", [value]))

    @jsii.member(jsii_name="putCheckpointConfig")
    def put_checkpoint_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobCheckpointConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__904b5cc6ba3acf065d535c1a54931130e6d88f06031de8259582f363c26aca91)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCheckpointConfig", [value]))

    @jsii.member(jsii_name="putDebugHookConfig")
    def put_debug_hook_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugHookConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__97501af7db405b8d4d575617da15b0e32fc9e6db469a166034db740bb129d7f5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDebugHookConfig", [value]))

    @jsii.member(jsii_name="putDebugRuleConfigurations")
    def put_debug_rule_configurations(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugRuleConfigurations", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f22a73e4b009e98ee098fa5eaedb7c603321b4b7111955d1f09749443dafa9cf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDebugRuleConfigurations", [value]))

    @jsii.member(jsii_name="putExperimentConfig")
    def put_experiment_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobExperimentConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9c3c8b4ddc8be96431de37d11edb6390b5a3f8c916b3014bce84d623263f0ffb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putExperimentConfig", [value]))

    @jsii.member(jsii_name="putInfraCheckConfig")
    def put_infra_check_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInfraCheckConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aa077d679bae2fbceb420346c753d5644ebf96854bd6850c99d43af1653da7e3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putInfraCheckConfig", [value]))

    @jsii.member(jsii_name="putInputDataConfig")
    def put_input_data_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__92deb6df7c0996f5c518b888a1b421250f6cb5c615f68d974ba1a8e64a031fc3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putInputDataConfig", [value]))

    @jsii.member(jsii_name="putMlflowConfig")
    def put_mlflow_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobMlflowConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2b7e4be577b7c048dc8a0fd27115c20a9339ac82e22d2a044912176c05c2561c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putMlflowConfig", [value]))

    @jsii.member(jsii_name="putModelPackageConfig")
    def put_model_package_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobModelPackageConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a7acda97d3c5354637fbfc0739dcb3859d2c6d413ece6a77bf4cc23d6d3e08a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putModelPackageConfig", [value]))

    @jsii.member(jsii_name="putOutputDataConfig")
    def put_output_data_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobOutputDataConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f9948718edfda23f90a9be1bada1b6b170711d0a87cde920e1bf55cac79e87c9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putOutputDataConfig", [value]))

    @jsii.member(jsii_name="putProfilerConfig")
    def put_profiler_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobProfilerConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa2ae9388a14455ab25c4137c14c7dd5a8cfe2885071d1e3d5beb0ee521b9164)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putProfilerConfig", [value]))

    @jsii.member(jsii_name="putProfilerRuleConfigurations")
    def put_profiler_rule_configurations(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobProfilerRuleConfigurations", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7622c205e0227d72b31137f1653c29531e95f61c030b1ee4c7f9fe88c9e2cc7f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putProfilerRuleConfigurations", [value]))

    @jsii.member(jsii_name="putRemoteDebugConfig")
    def put_remote_debug_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobRemoteDebugConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__95c4fe416cbd16060af0a42782cc7f05c7e56babc0e4ab7cf6616cb977948a95)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRemoteDebugConfig", [value]))

    @jsii.member(jsii_name="putResourceConfig")
    def put_resource_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__acb4633caf87c2cd68319928dd1bce3d87939422b0d4f3ab6f7f35e9823a5bce)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putResourceConfig", [value]))

    @jsii.member(jsii_name="putRetryStrategy")
    def put_retry_strategy(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobRetryStrategy", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79a0957f8fff13833e3c7b537c45a29cefa3b89b89461934759bbd326f8dfe10)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRetryStrategy", [value]))

    @jsii.member(jsii_name="putServerlessJobConfig")
    def put_serverless_job_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobServerlessJobConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__234969f9fe404139ce6932aec632f9c67ba3577071a94a938a815dfcaad0e1f7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putServerlessJobConfig", [value]))

    @jsii.member(jsii_name="putSessionChainingConfig")
    def put_session_chaining_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobSessionChainingConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__293a61a0e383f31a7696a5caf8b561358abb6073132d3e7e778c46bf9b356d15)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSessionChainingConfig", [value]))

    @jsii.member(jsii_name="putStoppingCondition")
    def put_stopping_condition(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobStoppingCondition", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__15a88a2395a7c78bd83d5ab58767078e53e00f249fff492da98bfd9da6598e34)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStoppingCondition", [value]))

    @jsii.member(jsii_name="putTensorBoardOutputConfig")
    def put_tensor_board_output_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobTensorBoardOutputConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b35a83de3c003abecc1dfe3522f7a2fbc043feb5abfc3cb5e2ca5c516d835593)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTensorBoardOutputConfig", [value]))

    @jsii.member(jsii_name="putTimeouts")
    def put_timeouts(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#create SagemakerTrainingJob#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete SagemakerTrainingJob#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#update SagemakerTrainingJob#update}
        '''
        value = SagemakerTrainingJobTimeouts(
            create=create, delete=delete, update=update
        )

        return typing.cast(None, jsii.invoke(self, "putTimeouts", [value]))

    @jsii.member(jsii_name="putVpcConfig")
    def put_vpc_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobVpcConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__219073d641f6ea04b9f7be8b3aec6a87c3b7fb81c58b38513294c1d6213d683b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVpcConfig", [value]))

    @jsii.member(jsii_name="resetAlgorithmSpecification")
    def reset_algorithm_specification(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAlgorithmSpecification", []))

    @jsii.member(jsii_name="resetCheckpointConfig")
    def reset_checkpoint_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCheckpointConfig", []))

    @jsii.member(jsii_name="resetDebugHookConfig")
    def reset_debug_hook_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDebugHookConfig", []))

    @jsii.member(jsii_name="resetDebugRuleConfigurations")
    def reset_debug_rule_configurations(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDebugRuleConfigurations", []))

    @jsii.member(jsii_name="resetDeleteModelPackagesOnDestroy")
    def reset_delete_model_packages_on_destroy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeleteModelPackagesOnDestroy", []))

    @jsii.member(jsii_name="resetDeleteVpcEnisOnDestroy")
    def reset_delete_vpc_enis_on_destroy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeleteVpcEnisOnDestroy", []))

    @jsii.member(jsii_name="resetEnableInterContainerTrafficEncryption")
    def reset_enable_inter_container_traffic_encryption(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableInterContainerTrafficEncryption", []))

    @jsii.member(jsii_name="resetEnableManagedSpotTraining")
    def reset_enable_managed_spot_training(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableManagedSpotTraining", []))

    @jsii.member(jsii_name="resetEnableNetworkIsolation")
    def reset_enable_network_isolation(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableNetworkIsolation", []))

    @jsii.member(jsii_name="resetEnvironment")
    def reset_environment(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnvironment", []))

    @jsii.member(jsii_name="resetExperimentConfig")
    def reset_experiment_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExperimentConfig", []))

    @jsii.member(jsii_name="resetHyperParameters")
    def reset_hyper_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetHyperParameters", []))

    @jsii.member(jsii_name="resetInfraCheckConfig")
    def reset_infra_check_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInfraCheckConfig", []))

    @jsii.member(jsii_name="resetInputDataConfig")
    def reset_input_data_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInputDataConfig", []))

    @jsii.member(jsii_name="resetMlflowConfig")
    def reset_mlflow_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMlflowConfig", []))

    @jsii.member(jsii_name="resetModelPackageConfig")
    def reset_model_package_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModelPackageConfig", []))

    @jsii.member(jsii_name="resetOutputDataConfig")
    def reset_output_data_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOutputDataConfig", []))

    @jsii.member(jsii_name="resetProfilerConfig")
    def reset_profiler_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetProfilerConfig", []))

    @jsii.member(jsii_name="resetProfilerRuleConfigurations")
    def reset_profiler_rule_configurations(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetProfilerRuleConfigurations", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetRemoteDebugConfig")
    def reset_remote_debug_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRemoteDebugConfig", []))

    @jsii.member(jsii_name="resetResourceConfig")
    def reset_resource_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetResourceConfig", []))

    @jsii.member(jsii_name="resetRetryStrategy")
    def reset_retry_strategy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRetryStrategy", []))

    @jsii.member(jsii_name="resetServerlessJobConfig")
    def reset_serverless_job_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetServerlessJobConfig", []))

    @jsii.member(jsii_name="resetSessionChainingConfig")
    def reset_session_chaining_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSessionChainingConfig", []))

    @jsii.member(jsii_name="resetStoppingCondition")
    def reset_stopping_condition(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStoppingCondition", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

    @jsii.member(jsii_name="resetTensorBoardOutputConfig")
    def reset_tensor_board_output_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTensorBoardOutputConfig", []))

    @jsii.member(jsii_name="resetTimeouts")
    def reset_timeouts(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeouts", []))

    @jsii.member(jsii_name="resetVpcConfig")
    def reset_vpc_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVpcConfig", []))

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
    @jsii.member(jsii_name="algorithmSpecification")
    def algorithm_specification(
        self,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationList":
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationList", jsii.get(self, "algorithmSpecification"))

    @builtins.property
    @jsii.member(jsii_name="arn")
    def arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "arn"))

    @builtins.property
    @jsii.member(jsii_name="checkpointConfig")
    def checkpoint_config(self) -> "SagemakerTrainingJobCheckpointConfigList":
        return typing.cast("SagemakerTrainingJobCheckpointConfigList", jsii.get(self, "checkpointConfig"))

    @builtins.property
    @jsii.member(jsii_name="debugHookConfig")
    def debug_hook_config(self) -> "SagemakerTrainingJobDebugHookConfigList":
        return typing.cast("SagemakerTrainingJobDebugHookConfigList", jsii.get(self, "debugHookConfig"))

    @builtins.property
    @jsii.member(jsii_name="debugRuleConfigurations")
    def debug_rule_configurations(
        self,
    ) -> "SagemakerTrainingJobDebugRuleConfigurationsList":
        return typing.cast("SagemakerTrainingJobDebugRuleConfigurationsList", jsii.get(self, "debugRuleConfigurations"))

    @builtins.property
    @jsii.member(jsii_name="experimentConfig")
    def experiment_config(self) -> "SagemakerTrainingJobExperimentConfigList":
        return typing.cast("SagemakerTrainingJobExperimentConfigList", jsii.get(self, "experimentConfig"))

    @builtins.property
    @jsii.member(jsii_name="infraCheckConfig")
    def infra_check_config(self) -> "SagemakerTrainingJobInfraCheckConfigList":
        return typing.cast("SagemakerTrainingJobInfraCheckConfigList", jsii.get(self, "infraCheckConfig"))

    @builtins.property
    @jsii.member(jsii_name="inputDataConfig")
    def input_data_config(self) -> "SagemakerTrainingJobInputDataConfigList":
        return typing.cast("SagemakerTrainingJobInputDataConfigList", jsii.get(self, "inputDataConfig"))

    @builtins.property
    @jsii.member(jsii_name="mlflowConfig")
    def mlflow_config(self) -> "SagemakerTrainingJobMlflowConfigList":
        return typing.cast("SagemakerTrainingJobMlflowConfigList", jsii.get(self, "mlflowConfig"))

    @builtins.property
    @jsii.member(jsii_name="modelPackageConfig")
    def model_package_config(self) -> "SagemakerTrainingJobModelPackageConfigList":
        return typing.cast("SagemakerTrainingJobModelPackageConfigList", jsii.get(self, "modelPackageConfig"))

    @builtins.property
    @jsii.member(jsii_name="outputDataConfig")
    def output_data_config(self) -> "SagemakerTrainingJobOutputDataConfigList":
        return typing.cast("SagemakerTrainingJobOutputDataConfigList", jsii.get(self, "outputDataConfig"))

    @builtins.property
    @jsii.member(jsii_name="profilerConfig")
    def profiler_config(self) -> "SagemakerTrainingJobProfilerConfigList":
        return typing.cast("SagemakerTrainingJobProfilerConfigList", jsii.get(self, "profilerConfig"))

    @builtins.property
    @jsii.member(jsii_name="profilerRuleConfigurations")
    def profiler_rule_configurations(
        self,
    ) -> "SagemakerTrainingJobProfilerRuleConfigurationsList":
        return typing.cast("SagemakerTrainingJobProfilerRuleConfigurationsList", jsii.get(self, "profilerRuleConfigurations"))

    @builtins.property
    @jsii.member(jsii_name="remoteDebugConfig")
    def remote_debug_config(self) -> "SagemakerTrainingJobRemoteDebugConfigList":
        return typing.cast("SagemakerTrainingJobRemoteDebugConfigList", jsii.get(self, "remoteDebugConfig"))

    @builtins.property
    @jsii.member(jsii_name="resourceConfig")
    def resource_config(self) -> "SagemakerTrainingJobResourceConfigList":
        return typing.cast("SagemakerTrainingJobResourceConfigList", jsii.get(self, "resourceConfig"))

    @builtins.property
    @jsii.member(jsii_name="retryStrategy")
    def retry_strategy(self) -> "SagemakerTrainingJobRetryStrategyList":
        return typing.cast("SagemakerTrainingJobRetryStrategyList", jsii.get(self, "retryStrategy"))

    @builtins.property
    @jsii.member(jsii_name="serverlessJobConfig")
    def serverless_job_config(self) -> "SagemakerTrainingJobServerlessJobConfigList":
        return typing.cast("SagemakerTrainingJobServerlessJobConfigList", jsii.get(self, "serverlessJobConfig"))

    @builtins.property
    @jsii.member(jsii_name="sessionChainingConfig")
    def session_chaining_config(
        self,
    ) -> "SagemakerTrainingJobSessionChainingConfigList":
        return typing.cast("SagemakerTrainingJobSessionChainingConfigList", jsii.get(self, "sessionChainingConfig"))

    @builtins.property
    @jsii.member(jsii_name="stoppingCondition")
    def stopping_condition(self) -> "SagemakerTrainingJobStoppingConditionList":
        return typing.cast("SagemakerTrainingJobStoppingConditionList", jsii.get(self, "stoppingCondition"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="tensorBoardOutputConfig")
    def tensor_board_output_config(
        self,
    ) -> "SagemakerTrainingJobTensorBoardOutputConfigList":
        return typing.cast("SagemakerTrainingJobTensorBoardOutputConfigList", jsii.get(self, "tensorBoardOutputConfig"))

    @builtins.property
    @jsii.member(jsii_name="timeouts")
    def timeouts(self) -> "SagemakerTrainingJobTimeoutsOutputReference":
        return typing.cast("SagemakerTrainingJobTimeoutsOutputReference", jsii.get(self, "timeouts"))

    @builtins.property
    @jsii.member(jsii_name="vpcConfig")
    def vpc_config(self) -> "SagemakerTrainingJobVpcConfigList":
        return typing.cast("SagemakerTrainingJobVpcConfigList", jsii.get(self, "vpcConfig"))

    @builtins.property
    @jsii.member(jsii_name="algorithmSpecificationInput")
    def algorithm_specification_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecification"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecification"]]], jsii.get(self, "algorithmSpecificationInput"))

    @builtins.property
    @jsii.member(jsii_name="checkpointConfigInput")
    def checkpoint_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobCheckpointConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobCheckpointConfig"]]], jsii.get(self, "checkpointConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="debugHookConfigInput")
    def debug_hook_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfig"]]], jsii.get(self, "debugHookConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="debugRuleConfigurationsInput")
    def debug_rule_configurations_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugRuleConfigurations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugRuleConfigurations"]]], jsii.get(self, "debugRuleConfigurationsInput"))

    @builtins.property
    @jsii.member(jsii_name="deleteModelPackagesOnDestroyInput")
    def delete_model_packages_on_destroy_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "deleteModelPackagesOnDestroyInput"))

    @builtins.property
    @jsii.member(jsii_name="deleteVpcEnisOnDestroyInput")
    def delete_vpc_enis_on_destroy_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "deleteVpcEnisOnDestroyInput"))

    @builtins.property
    @jsii.member(jsii_name="enableInterContainerTrafficEncryptionInput")
    def enable_inter_container_traffic_encryption_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableInterContainerTrafficEncryptionInput"))

    @builtins.property
    @jsii.member(jsii_name="enableManagedSpotTrainingInput")
    def enable_managed_spot_training_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableManagedSpotTrainingInput"))

    @builtins.property
    @jsii.member(jsii_name="enableNetworkIsolationInput")
    def enable_network_isolation_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableNetworkIsolationInput"))

    @builtins.property
    @jsii.member(jsii_name="environmentInput")
    def environment_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "environmentInput"))

    @builtins.property
    @jsii.member(jsii_name="experimentConfigInput")
    def experiment_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobExperimentConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobExperimentConfig"]]], jsii.get(self, "experimentConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="hyperParametersInput")
    def hyper_parameters_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "hyperParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="infraCheckConfigInput")
    def infra_check_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInfraCheckConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInfraCheckConfig"]]], jsii.get(self, "infraCheckConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="inputDataConfigInput")
    def input_data_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfig"]]], jsii.get(self, "inputDataConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="mlflowConfigInput")
    def mlflow_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobMlflowConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobMlflowConfig"]]], jsii.get(self, "mlflowConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="modelPackageConfigInput")
    def model_package_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobModelPackageConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobModelPackageConfig"]]], jsii.get(self, "modelPackageConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="outputDataConfigInput")
    def output_data_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobOutputDataConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobOutputDataConfig"]]], jsii.get(self, "outputDataConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="profilerConfigInput")
    def profiler_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerConfig"]]], jsii.get(self, "profilerConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="profilerRuleConfigurationsInput")
    def profiler_rule_configurations_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerRuleConfigurations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerRuleConfigurations"]]], jsii.get(self, "profilerRuleConfigurationsInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="remoteDebugConfigInput")
    def remote_debug_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRemoteDebugConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRemoteDebugConfig"]]], jsii.get(self, "remoteDebugConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="resourceConfigInput")
    def resource_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfig"]]], jsii.get(self, "resourceConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="retryStrategyInput")
    def retry_strategy_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRetryStrategy"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRetryStrategy"]]], jsii.get(self, "retryStrategyInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="serverlessJobConfigInput")
    def serverless_job_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobServerlessJobConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobServerlessJobConfig"]]], jsii.get(self, "serverlessJobConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="sessionChainingConfigInput")
    def session_chaining_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobSessionChainingConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobSessionChainingConfig"]]], jsii.get(self, "sessionChainingConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="stoppingConditionInput")
    def stopping_condition_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobStoppingCondition"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobStoppingCondition"]]], jsii.get(self, "stoppingConditionInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="tensorBoardOutputConfigInput")
    def tensor_board_output_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobTensorBoardOutputConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobTensorBoardOutputConfig"]]], jsii.get(self, "tensorBoardOutputConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="timeoutsInput")
    def timeouts_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTimeouts"]], jsii.get(self, "timeoutsInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingJobNameInput")
    def training_job_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trainingJobNameInput"))

    @builtins.property
    @jsii.member(jsii_name="vpcConfigInput")
    def vpc_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobVpcConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobVpcConfig"]]], jsii.get(self, "vpcConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="deleteModelPackagesOnDestroy")
    def delete_model_packages_on_destroy(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "deleteModelPackagesOnDestroy"))

    @delete_model_packages_on_destroy.setter
    def delete_model_packages_on_destroy(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c950f567c2c97d588106ea0fa2d58c5d29be3fde4fc4c3f2b53164d2bac7f934)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "deleteModelPackagesOnDestroy", value)

    @builtins.property
    @jsii.member(jsii_name="deleteVpcEnisOnDestroy")
    def delete_vpc_enis_on_destroy(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "deleteVpcEnisOnDestroy"))

    @delete_vpc_enis_on_destroy.setter
    def delete_vpc_enis_on_destroy(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__946794352783c5ab004ec9eaa90445f37068c111788d1cb1a0a869fe1f6a3d04)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "deleteVpcEnisOnDestroy", value)

    @builtins.property
    @jsii.member(jsii_name="enableInterContainerTrafficEncryption")
    def enable_inter_container_traffic_encryption(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableInterContainerTrafficEncryption"))

    @enable_inter_container_traffic_encryption.setter
    def enable_inter_container_traffic_encryption(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7389a4286c2d40fc88ce8238f8bb4860ade23a9b5f32ad0e4ce1e80412ba4b4c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableInterContainerTrafficEncryption", value)

    @builtins.property
    @jsii.member(jsii_name="enableManagedSpotTraining")
    def enable_managed_spot_training(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableManagedSpotTraining"))

    @enable_managed_spot_training.setter
    def enable_managed_spot_training(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d36cfb93dfa2b09c802bfca2f3eae02b064a6046b2f2efa3c4820dfe85144219)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableManagedSpotTraining", value)

    @builtins.property
    @jsii.member(jsii_name="enableNetworkIsolation")
    def enable_network_isolation(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableNetworkIsolation"))

    @enable_network_isolation.setter
    def enable_network_isolation(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f86812ce95318e4e4ad69df444fca31c13b389eaf5c54aea58a71b26f7f26d53)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableNetworkIsolation", value)

    @builtins.property
    @jsii.member(jsii_name="environment")
    def environment(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "environment"))

    @environment.setter
    def environment(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__109b08e8f77046ce1c3cbefee62122dcdbaf0a2d8772e9818e5f19c5c9d126bf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "environment", value)

    @builtins.property
    @jsii.member(jsii_name="hyperParameters")
    def hyper_parameters(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "hyperParameters"))

    @hyper_parameters.setter
    def hyper_parameters(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__45843395fb2345de14d009013a356fc5c0500717ce56c6084d67fff3c40c999a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "hyperParameters", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1ade9c3e3a75e48af0d25314e21573a9f6527a5ba4e9e0973bd7461f4505f05f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__84b064aeac420e9f13b614fb0627f1cbb22c7f4fff320fec7fe53fff3155cd17)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bad15b0a53bd855851888c10df9de7d911f7f4963e1c01c34c2ca1a4209faa67)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)

    @builtins.property
    @jsii.member(jsii_name="trainingJobName")
    def training_job_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trainingJobName"))

    @training_job_name.setter
    def training_job_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d5be906f541f1f281d4a02640f59c06df29ef5974affc129278f8ae51acfd73c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trainingJobName", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecification",
    jsii_struct_bases=[],
    name_mapping={
        "algorithm_name": "algorithmName",
        "container_arguments": "containerArguments",
        "container_entrypoint": "containerEntrypoint",
        "enable_sagemaker_metrics_time_series": "enableSagemakerMetricsTimeSeries",
        "metric_definitions": "metricDefinitions",
        "training_image": "trainingImage",
        "training_image_config": "trainingImageConfig",
        "training_input_mode": "trainingInputMode",
    },
)
class SagemakerTrainingJobAlgorithmSpecification:
    def __init__(
        self,
        *,
        algorithm_name: typing.Optional[builtins.str] = None,
        container_arguments: typing.Optional[typing.Sequence[builtins.str]] = None,
        container_entrypoint: typing.Optional[typing.Sequence[builtins.str]] = None,
        enable_sagemaker_metrics_time_series: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        metric_definitions: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions", typing.Dict[builtins.str, typing.Any]]]]] = None,
        training_image: typing.Optional[builtins.str] = None,
        training_image_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        training_input_mode: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param algorithm_name: Name or ARN of a SageMaker algorithm resource. Exactly one of ``algorithm_name`` or ``training_image`` must be set. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#algorithm_name SagemakerTrainingJob#algorithm_name}
        :param container_arguments: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#container_arguments SagemakerTrainingJob#container_arguments}.
        :param container_entrypoint: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#container_entrypoint SagemakerTrainingJob#container_entrypoint}.
        :param enable_sagemaker_metrics_time_series: Whether SageMaker AI should publish time-series metrics. SageMaker enables this automatically for built-in algorithms, supported prebuilt images, and jobs with explicit ``metric_definitions``. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_sagemaker_metrics_time_series SagemakerTrainingJob#enable_sagemaker_metrics_time_series}
        :param metric_definitions: metric_definitions block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#metric_definitions SagemakerTrainingJob#metric_definitions}
        :param training_image: Registry path of the training image. Exactly one of ``algorithm_name`` or ``training_image`` must be set. Use ``metric_definitions`` only when you need to extract custom metrics from your own training container logs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_image SagemakerTrainingJob#training_image}
        :param training_image_config: training_image_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_image_config SagemakerTrainingJob#training_image_config}
        :param training_input_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_input_mode SagemakerTrainingJob#training_input_mode}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__004ad8abe4ef807821b23394664b15e5d073800ea1ef88dd0a41d477c2dd88b2)
            check_type(argname="argument algorithm_name", value=algorithm_name, expected_type=type_hints["algorithm_name"])
            check_type(argname="argument container_arguments", value=container_arguments, expected_type=type_hints["container_arguments"])
            check_type(argname="argument container_entrypoint", value=container_entrypoint, expected_type=type_hints["container_entrypoint"])
            check_type(argname="argument enable_sagemaker_metrics_time_series", value=enable_sagemaker_metrics_time_series, expected_type=type_hints["enable_sagemaker_metrics_time_series"])
            check_type(argname="argument metric_definitions", value=metric_definitions, expected_type=type_hints["metric_definitions"])
            check_type(argname="argument training_image", value=training_image, expected_type=type_hints["training_image"])
            check_type(argname="argument training_image_config", value=training_image_config, expected_type=type_hints["training_image_config"])
            check_type(argname="argument training_input_mode", value=training_input_mode, expected_type=type_hints["training_input_mode"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if algorithm_name is not None:
            self._values["algorithm_name"] = algorithm_name
        if container_arguments is not None:
            self._values["container_arguments"] = container_arguments
        if container_entrypoint is not None:
            self._values["container_entrypoint"] = container_entrypoint
        if enable_sagemaker_metrics_time_series is not None:
            self._values["enable_sagemaker_metrics_time_series"] = enable_sagemaker_metrics_time_series
        if metric_definitions is not None:
            self._values["metric_definitions"] = metric_definitions
        if training_image is not None:
            self._values["training_image"] = training_image
        if training_image_config is not None:
            self._values["training_image_config"] = training_image_config
        if training_input_mode is not None:
            self._values["training_input_mode"] = training_input_mode

    @builtins.property
    def algorithm_name(self) -> typing.Optional[builtins.str]:
        '''Name or ARN of a SageMaker algorithm resource. Exactly one of ``algorithm_name`` or ``training_image`` must be set.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#algorithm_name SagemakerTrainingJob#algorithm_name}
        '''
        result = self._values.get("algorithm_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def container_arguments(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#container_arguments SagemakerTrainingJob#container_arguments}.'''
        result = self._values.get("container_arguments")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def container_entrypoint(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#container_entrypoint SagemakerTrainingJob#container_entrypoint}.'''
        result = self._values.get("container_entrypoint")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def enable_sagemaker_metrics_time_series(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether SageMaker AI should publish time-series metrics.

        SageMaker enables this automatically for built-in algorithms, supported prebuilt images, and jobs with explicit ``metric_definitions``.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_sagemaker_metrics_time_series SagemakerTrainingJob#enable_sagemaker_metrics_time_series}
        '''
        result = self._values.get("enable_sagemaker_metrics_time_series")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def metric_definitions(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]]:
        '''metric_definitions block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#metric_definitions SagemakerTrainingJob#metric_definitions}
        '''
        result = self._values.get("metric_definitions")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]], result)

    @builtins.property
    def training_image(self) -> typing.Optional[builtins.str]:
        '''Registry path of the training image.

        Exactly one of ``algorithm_name`` or ``training_image`` must be set. Use ``metric_definitions`` only when you need to extract custom metrics from your own training container logs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_image SagemakerTrainingJob#training_image}
        '''
        result = self._values.get("training_image")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def training_image_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]]:
        '''training_image_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_image_config SagemakerTrainingJob#training_image_config}
        '''
        result = self._values.get("training_image_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]], result)

    @builtins.property
    def training_input_mode(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_input_mode SagemakerTrainingJob#training_input_mode}.'''
        result = self._values.get("training_input_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobAlgorithmSpecification(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobAlgorithmSpecificationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationList",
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
            type_hints = cached_type_hints(_typecheckingstub__650f90acfbbc12e87276210f34c3ee22536d5f020822333c5931e0d6953ce875)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__16bcc0c97d252ac1bb82c54f4485448cd94851c91ffc5f4d92b1cbb2443ce9ae)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecification"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecification"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecification"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3ebbbf7317e7dce8f1509bdd8305d9c8513637c213af0fe0404ff4c41b2743b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions",
    jsii_struct_bases=[],
    name_mapping={"name": "name", "regex": "regex"},
)
class SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions:
    def __init__(self, *, name: builtins.str, regex: builtins.str) -> None:
        '''
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#name SagemakerTrainingJob#name}.
        :param regex: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#regex SagemakerTrainingJob#regex}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9eb26ad5088f6acf8167dda7d8fe5322500424be764867d1d28fa3d81a4c5fe7)
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument regex", value=regex, expected_type=type_hints["regex"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
            "regex": regex,
        }

    @builtins.property
    def name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#name SagemakerTrainingJob#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def regex(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#regex SagemakerTrainingJob#regex}.'''
        result = self._values.get("regex")
        assert result is not None, "Required property 'regex' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsList",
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
            type_hints = cached_type_hints(_typecheckingstub__432befdcb45f6e234c2c70ba9b76a05b3162817770f87f42dc8bfcd786d86632)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__411601aba70b9f3f47448c47c962bc20d46437cc13f872a21a6de4c6836512f3)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cd14e86f6f46ba6ba726fb2f8cd970746b8f64da28f501c77c2d72e00a5087c4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__6b53486de674cdb2a6093763be2ca36c84b037221c00dcaf29d3c7ee29a19be4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="regexInput")
    def regex_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regexInput"))

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e043aea4ea58901904e723f73d44c5d88cb21585ad391020c891e194f0c10229)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="regex")
    def regex(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "regex"))

    @regex.setter
    def regex(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bf8d405b527487fa88d71290610cc70011f0de9e2bcb3d1eceb8aea7efd975d0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "regex", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e0b37220e96e1fb1597ce20fa6a0bdbaf02577e87905ef93e4f0879cd12145f3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobAlgorithmSpecificationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__891ea3d8dfd770219a0e542c10130e8677a8748a19fb91078fdb5a9860689a98)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putMetricDefinitions")
    def put_metric_definitions(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f4f8cb045f72cc937eb56cd0d6b32851a30edc339e4525bf58a5b0f071958c8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putMetricDefinitions", [value]))

    @jsii.member(jsii_name="putTrainingImageConfig")
    def put_training_image_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d5fb5d35020c6d5f494b214640189d2dcc90ed9aeb06c208c87e42002d3dac5c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTrainingImageConfig", [value]))

    @jsii.member(jsii_name="resetAlgorithmName")
    def reset_algorithm_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAlgorithmName", []))

    @jsii.member(jsii_name="resetContainerArguments")
    def reset_container_arguments(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainerArguments", []))

    @jsii.member(jsii_name="resetContainerEntrypoint")
    def reset_container_entrypoint(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContainerEntrypoint", []))

    @jsii.member(jsii_name="resetEnableSagemakerMetricsTimeSeries")
    def reset_enable_sagemaker_metrics_time_series(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableSagemakerMetricsTimeSeries", []))

    @jsii.member(jsii_name="resetMetricDefinitions")
    def reset_metric_definitions(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMetricDefinitions", []))

    @jsii.member(jsii_name="resetTrainingImage")
    def reset_training_image(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrainingImage", []))

    @jsii.member(jsii_name="resetTrainingImageConfig")
    def reset_training_image_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrainingImageConfig", []))

    @jsii.member(jsii_name="resetTrainingInputMode")
    def reset_training_input_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrainingInputMode", []))

    @builtins.property
    @jsii.member(jsii_name="metricDefinitions")
    def metric_definitions(
        self,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsList":
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsList", jsii.get(self, "metricDefinitions"))

    @builtins.property
    @jsii.member(jsii_name="trainingImageConfig")
    def training_image_config(
        self,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigList":
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigList", jsii.get(self, "trainingImageConfig"))

    @builtins.property
    @jsii.member(jsii_name="algorithmNameInput")
    def algorithm_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "algorithmNameInput"))

    @builtins.property
    @jsii.member(jsii_name="containerArgumentsInput")
    def container_arguments_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "containerArgumentsInput"))

    @builtins.property
    @jsii.member(jsii_name="containerEntrypointInput")
    def container_entrypoint_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "containerEntrypointInput"))

    @builtins.property
    @jsii.member(jsii_name="enableSagemakerMetricsTimeSeriesInput")
    def enable_sagemaker_metrics_time_series_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableSagemakerMetricsTimeSeriesInput"))

    @builtins.property
    @jsii.member(jsii_name="metricDefinitionsInput")
    def metric_definitions_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions"]]], jsii.get(self, "metricDefinitionsInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingImageConfigInput")
    def training_image_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]], jsii.get(self, "trainingImageConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingImageInput")
    def training_image_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trainingImageInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingInputModeInput")
    def training_input_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trainingInputModeInput"))

    @builtins.property
    @jsii.member(jsii_name="algorithmName")
    def algorithm_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "algorithmName"))

    @algorithm_name.setter
    def algorithm_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4fcd7575b4366da461ca6e3dbe9fd043034ea6638080addd0484096b7bcefe0a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "algorithmName", value)

    @builtins.property
    @jsii.member(jsii_name="containerArguments")
    def container_arguments(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "containerArguments"))

    @container_arguments.setter
    def container_arguments(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2198532643c99bdc2fd282611073cc2f2ad529ac8fc0247adcb4ed6a7d06f559)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "containerArguments", value)

    @builtins.property
    @jsii.member(jsii_name="containerEntrypoint")
    def container_entrypoint(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "containerEntrypoint"))

    @container_entrypoint.setter
    def container_entrypoint(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3cc314d7b4ab24945e3270a30663f13160cc9d96c06b82426f08053915676ce9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "containerEntrypoint", value)

    @builtins.property
    @jsii.member(jsii_name="enableSagemakerMetricsTimeSeries")
    def enable_sagemaker_metrics_time_series(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableSagemakerMetricsTimeSeries"))

    @enable_sagemaker_metrics_time_series.setter
    def enable_sagemaker_metrics_time_series(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__afa5a881bc4ce7e6f823e64b26dbb96d8cdfcc787ad2bb9be73103a16c5a7bf9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableSagemakerMetricsTimeSeries", value)

    @builtins.property
    @jsii.member(jsii_name="trainingImage")
    def training_image(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trainingImage"))

    @training_image.setter
    def training_image(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b992a56a11e71f38f4c133f4a743fea5e983fcb9d6c2eb4c83ecdb77aaf4e9b6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trainingImage", value)

    @builtins.property
    @jsii.member(jsii_name="trainingInputMode")
    def training_input_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trainingInputMode"))

    @training_input_mode.setter
    def training_input_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6d813efeff26070db748997f049b2a58b8992630f0e5d686d9b55099e9d64761)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trainingInputMode", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecification"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecification"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecification"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f6fd2e4ab960e3c07ce4933bd19a753e61b87dd459b5e9a60a5f08b7ed379dde)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig",
    jsii_struct_bases=[],
    name_mapping={
        "training_repository_access_mode": "trainingRepositoryAccessMode",
        "training_repository_auth_config": "trainingRepositoryAuthConfig",
    },
)
class SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig:
    def __init__(
        self,
        *,
        training_repository_access_mode: typing.Optional[builtins.str] = None,
        training_repository_auth_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param training_repository_access_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_repository_access_mode SagemakerTrainingJob#training_repository_access_mode}.
        :param training_repository_auth_config: training_repository_auth_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_repository_auth_config SagemakerTrainingJob#training_repository_auth_config}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__27c0706b3ed2f64ddb60f603fc9978795bd48d653080a45f6adc9eea93eb1538)
            check_type(argname="argument training_repository_access_mode", value=training_repository_access_mode, expected_type=type_hints["training_repository_access_mode"])
            check_type(argname="argument training_repository_auth_config", value=training_repository_auth_config, expected_type=type_hints["training_repository_auth_config"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if training_repository_access_mode is not None:
            self._values["training_repository_access_mode"] = training_repository_access_mode
        if training_repository_auth_config is not None:
            self._values["training_repository_auth_config"] = training_repository_auth_config

    @builtins.property
    def training_repository_access_mode(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_repository_access_mode SagemakerTrainingJob#training_repository_access_mode}.'''
        result = self._values.get("training_repository_access_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def training_repository_auth_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]]:
        '''training_repository_auth_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_repository_auth_config SagemakerTrainingJob#training_repository_auth_config}
        '''
        result = self._values.get("training_repository_auth_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__752ce32e99490031258c792cfe2bcd2c72decd47cae3b05d707ca607d78f2862)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0504a4f8fec01c8f99a63d7aa5d087bc808fc9d3d72c729da9f4433e025b8910)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26c8999ae90d5af64bc41311bc31d8064da6205cad12f7f239039e206c6a4ce3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b02d671a2cca1184cd71cabfd017e545083d6ccd553ec9366b154c402b2bbb3a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putTrainingRepositoryAuthConfig")
    def put_training_repository_auth_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1473ae55f6b0f71983b05eabbe04660748cf3952ee7f178603507079cedea1ba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTrainingRepositoryAuthConfig", [value]))

    @jsii.member(jsii_name="resetTrainingRepositoryAccessMode")
    def reset_training_repository_access_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrainingRepositoryAccessMode", []))

    @jsii.member(jsii_name="resetTrainingRepositoryAuthConfig")
    def reset_training_repository_auth_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrainingRepositoryAuthConfig", []))

    @builtins.property
    @jsii.member(jsii_name="trainingRepositoryAuthConfig")
    def training_repository_auth_config(
        self,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigList":
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigList", jsii.get(self, "trainingRepositoryAuthConfig"))

    @builtins.property
    @jsii.member(jsii_name="trainingRepositoryAccessModeInput")
    def training_repository_access_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trainingRepositoryAccessModeInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingRepositoryAuthConfigInput")
    def training_repository_auth_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]], jsii.get(self, "trainingRepositoryAuthConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingRepositoryAccessMode")
    def training_repository_access_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trainingRepositoryAccessMode"))

    @training_repository_access_mode.setter
    def training_repository_access_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eb4586cbd568e9bcc1f507cf446d5ce490c2526a0b03d055328ef1bee611628c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trainingRepositoryAccessMode", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3fb24e64ca76ce91b14f30077f956f8223cd68e50d660d8c3bef5a0df07133c3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig",
    jsii_struct_bases=[],
    name_mapping={
        "training_repository_credentials_provider_arn": "trainingRepositoryCredentialsProviderArn",
    },
)
class SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig:
    def __init__(
        self,
        *,
        training_repository_credentials_provider_arn: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param training_repository_credentials_provider_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_repository_credentials_provider_arn SagemakerTrainingJob#training_repository_credentials_provider_arn}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5fa5a08ef222dc75a4462a2d3e2bf375ec8b9e92be6f7e5c6b1c5c6ae07a64fd)
            check_type(argname="argument training_repository_credentials_provider_arn", value=training_repository_credentials_provider_arn, expected_type=type_hints["training_repository_credentials_provider_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if training_repository_credentials_provider_arn is not None:
            self._values["training_repository_credentials_provider_arn"] = training_repository_credentials_provider_arn

    @builtins.property
    def training_repository_credentials_provider_arn(
        self,
    ) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_repository_credentials_provider_arn SagemakerTrainingJob#training_repository_credentials_provider_arn}.'''
        result = self._values.get("training_repository_credentials_provider_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__e616e9101c3f02f38a3afe4f16252a23c8813b6c4f18173ea697a2890fc0157d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__42f2fda2a991539935b509e32932bc6ca394e395a08cdebc1adbec85da1f9c5a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d3b93de78c2f72189928eb6e32cfb2938f8845d792ec91ae95c6a712c5c01f86)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__203433fe48c7576fcb4ea7e22f196d176895755cd889cb250802ba3cc7664408)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetTrainingRepositoryCredentialsProviderArn")
    def reset_training_repository_credentials_provider_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrainingRepositoryCredentialsProviderArn", []))

    @builtins.property
    @jsii.member(jsii_name="trainingRepositoryCredentialsProviderArnInput")
    def training_repository_credentials_provider_arn_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trainingRepositoryCredentialsProviderArnInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingRepositoryCredentialsProviderArn")
    def training_repository_credentials_provider_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trainingRepositoryCredentialsProviderArn"))

    @training_repository_credentials_provider_arn.setter
    def training_repository_credentials_provider_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cbd7cb7412891b06c4dd5061bff67b8f1296b8d81da1563cf9c66f535ff67ebe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trainingRepositoryCredentialsProviderArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__16ada247f47388de9218ae7e55db3b23ea1ad7e192e8744260adb2651efd9713)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobCheckpointConfig",
    jsii_struct_bases=[],
    name_mapping={"s3_uri": "s3Uri", "local_path": "localPath"},
)
class SagemakerTrainingJobCheckpointConfig:
    def __init__(
        self,
        *,
        s3_uri: builtins.str,
        local_path: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param s3_uri: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_uri SagemakerTrainingJob#s3_uri}.
        :param local_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f55215a499cb5a1c87f4d701dc028a81315c6126be579304af7adbff3854d304)
            check_type(argname="argument s3_uri", value=s3_uri, expected_type=type_hints["s3_uri"])
            check_type(argname="argument local_path", value=local_path, expected_type=type_hints["local_path"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "s3_uri": s3_uri,
        }
        if local_path is not None:
            self._values["local_path"] = local_path

    @builtins.property
    def s3_uri(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_uri SagemakerTrainingJob#s3_uri}.'''
        result = self._values.get("s3_uri")
        assert result is not None, "Required property 's3_uri' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def local_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.'''
        result = self._values.get("local_path")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobCheckpointConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobCheckpointConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobCheckpointConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__031b6d43e8ba7f15df9397b76f606a6db41670d295954a088c55b8afd0885e77)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobCheckpointConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d47c4917225b511eeba0319078880163d07319fa751ae26479a7c764f42c5d65)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobCheckpointConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobCheckpointConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobCheckpointConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobCheckpointConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f2643de6810fe5810d05db53d77763d3c6b66f01ee21460679ccfaa88cd7144)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobCheckpointConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobCheckpointConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__77be7e1cd81ebaae74d7fe0d703c8fe698540999cd5274dc3c8fd0f5d9ca0148)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetLocalPath")
    def reset_local_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLocalPath", []))

    @builtins.property
    @jsii.member(jsii_name="localPathInput")
    def local_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "localPathInput"))

    @builtins.property
    @jsii.member(jsii_name="s3UriInput")
    def s3_uri_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3UriInput"))

    @builtins.property
    @jsii.member(jsii_name="localPath")
    def local_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "localPath"))

    @local_path.setter
    def local_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7f7318e9ed2ec682fd1b990223c9d8f1cd265713be3c1c4e9bd6d19ee85916b3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "localPath", value)

    @builtins.property
    @jsii.member(jsii_name="s3Uri")
    def s3_uri(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3Uri"))

    @s3_uri.setter
    def s3_uri(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__39345195ccda35c24a7aead62a224681b03583fa7c9dc1145c4d7968bbca69a8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3Uri", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobCheckpointConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobCheckpointConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobCheckpointConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2f222aa3434953dc7c7c8b82ac883d0790377f777f5f4fc24ebd48ea3c32ca07)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "role_arn": "roleArn",
        "training_job_name": "trainingJobName",
        "algorithm_specification": "algorithmSpecification",
        "checkpoint_config": "checkpointConfig",
        "debug_hook_config": "debugHookConfig",
        "debug_rule_configurations": "debugRuleConfigurations",
        "delete_model_packages_on_destroy": "deleteModelPackagesOnDestroy",
        "delete_vpc_enis_on_destroy": "deleteVpcEnisOnDestroy",
        "enable_inter_container_traffic_encryption": "enableInterContainerTrafficEncryption",
        "enable_managed_spot_training": "enableManagedSpotTraining",
        "enable_network_isolation": "enableNetworkIsolation",
        "environment": "environment",
        "experiment_config": "experimentConfig",
        "hyper_parameters": "hyperParameters",
        "infra_check_config": "infraCheckConfig",
        "input_data_config": "inputDataConfig",
        "mlflow_config": "mlflowConfig",
        "model_package_config": "modelPackageConfig",
        "output_data_config": "outputDataConfig",
        "profiler_config": "profilerConfig",
        "profiler_rule_configurations": "profilerRuleConfigurations",
        "region": "region",
        "remote_debug_config": "remoteDebugConfig",
        "resource_config": "resourceConfig",
        "retry_strategy": "retryStrategy",
        "serverless_job_config": "serverlessJobConfig",
        "session_chaining_config": "sessionChainingConfig",
        "stopping_condition": "stoppingCondition",
        "tags": "tags",
        "tensor_board_output_config": "tensorBoardOutputConfig",
        "timeouts": "timeouts",
        "vpc_config": "vpcConfig",
    },
)
class SagemakerTrainingJobConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        role_arn: builtins.str,
        training_job_name: builtins.str,
        algorithm_specification: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobAlgorithmSpecification", typing.Dict[builtins.str, typing.Any]]]]] = None,
        checkpoint_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobCheckpointConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        debug_hook_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugHookConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        debug_rule_configurations: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugRuleConfigurations", typing.Dict[builtins.str, typing.Any]]]]] = None,
        delete_model_packages_on_destroy: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        delete_vpc_enis_on_destroy: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        enable_inter_container_traffic_encryption: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        enable_managed_spot_training: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        enable_network_isolation: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        experiment_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobExperimentConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        hyper_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        infra_check_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInfraCheckConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        input_data_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        mlflow_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobMlflowConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        model_package_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobModelPackageConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        output_data_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobOutputDataConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        profiler_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobProfilerConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        profiler_rule_configurations: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobProfilerRuleConfigurations", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        remote_debug_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobRemoteDebugConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        resource_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        retry_strategy: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobRetryStrategy", typing.Dict[builtins.str, typing.Any]]]]] = None,
        serverless_job_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobServerlessJobConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        session_chaining_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobSessionChainingConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        stopping_condition: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobStoppingCondition", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        tensor_board_output_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobTensorBoardOutputConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        timeouts: typing.Optional[typing.Union["SagemakerTrainingJobTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        vpc_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobVpcConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#role_arn SagemakerTrainingJob#role_arn}.
        :param training_job_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_job_name SagemakerTrainingJob#training_job_name}.
        :param algorithm_specification: algorithm_specification block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#algorithm_specification SagemakerTrainingJob#algorithm_specification}
        :param checkpoint_config: checkpoint_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#checkpoint_config SagemakerTrainingJob#checkpoint_config}
        :param debug_hook_config: debug_hook_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#debug_hook_config SagemakerTrainingJob#debug_hook_config}
        :param debug_rule_configurations: debug_rule_configurations block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#debug_rule_configurations SagemakerTrainingJob#debug_rule_configurations}
        :param delete_model_packages_on_destroy: Whether to delete model packages in the configured model package group when destroying the training job. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete_model_packages_on_destroy SagemakerTrainingJob#delete_model_packages_on_destroy}
        :param delete_vpc_enis_on_destroy: Whether to delete detached VPC ENIs that SageMaker may leave behind when destroying the training job. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete_vpc_enis_on_destroy SagemakerTrainingJob#delete_vpc_enis_on_destroy}
        :param enable_inter_container_traffic_encryption: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_inter_container_traffic_encryption SagemakerTrainingJob#enable_inter_container_traffic_encryption}.
        :param enable_managed_spot_training: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_managed_spot_training SagemakerTrainingJob#enable_managed_spot_training}.
        :param enable_network_isolation: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_network_isolation SagemakerTrainingJob#enable_network_isolation}.
        :param environment: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#environment SagemakerTrainingJob#environment}.
        :param experiment_config: experiment_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#experiment_config SagemakerTrainingJob#experiment_config}
        :param hyper_parameters: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hyper_parameters SagemakerTrainingJob#hyper_parameters}.
        :param infra_check_config: infra_check_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#infra_check_config SagemakerTrainingJob#infra_check_config}
        :param input_data_config: input_data_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#input_data_config SagemakerTrainingJob#input_data_config}
        :param mlflow_config: mlflow_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_config SagemakerTrainingJob#mlflow_config}
        :param model_package_config: model_package_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#model_package_config SagemakerTrainingJob#model_package_config}
        :param output_data_config: output_data_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#output_data_config SagemakerTrainingJob#output_data_config}
        :param profiler_config: profiler_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiler_config SagemakerTrainingJob#profiler_config}
        :param profiler_rule_configurations: profiler_rule_configurations block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiler_rule_configurations SagemakerTrainingJob#profiler_rule_configurations}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#region SagemakerTrainingJob#region}
        :param remote_debug_config: remote_debug_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#remote_debug_config SagemakerTrainingJob#remote_debug_config}
        :param resource_config: resource_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#resource_config SagemakerTrainingJob#resource_config}
        :param retry_strategy: retry_strategy block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#retry_strategy SagemakerTrainingJob#retry_strategy}
        :param serverless_job_config: serverless_job_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#serverless_job_config SagemakerTrainingJob#serverless_job_config}
        :param session_chaining_config: session_chaining_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#session_chaining_config SagemakerTrainingJob#session_chaining_config}
        :param stopping_condition: stopping_condition block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#stopping_condition SagemakerTrainingJob#stopping_condition}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#tags SagemakerTrainingJob#tags}.
        :param tensor_board_output_config: tensor_board_output_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#tensor_board_output_config SagemakerTrainingJob#tensor_board_output_config}
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#timeouts SagemakerTrainingJob#timeouts}
        :param vpc_config: vpc_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#vpc_config SagemakerTrainingJob#vpc_config}
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if isinstance(timeouts, dict):
            timeouts = SagemakerTrainingJobTimeouts(**timeouts)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__027fa85df7d1e6e484b5ecca6ae8a585269cf4fcbea46899f35f9c851899b04e)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument training_job_name", value=training_job_name, expected_type=type_hints["training_job_name"])
            check_type(argname="argument algorithm_specification", value=algorithm_specification, expected_type=type_hints["algorithm_specification"])
            check_type(argname="argument checkpoint_config", value=checkpoint_config, expected_type=type_hints["checkpoint_config"])
            check_type(argname="argument debug_hook_config", value=debug_hook_config, expected_type=type_hints["debug_hook_config"])
            check_type(argname="argument debug_rule_configurations", value=debug_rule_configurations, expected_type=type_hints["debug_rule_configurations"])
            check_type(argname="argument delete_model_packages_on_destroy", value=delete_model_packages_on_destroy, expected_type=type_hints["delete_model_packages_on_destroy"])
            check_type(argname="argument delete_vpc_enis_on_destroy", value=delete_vpc_enis_on_destroy, expected_type=type_hints["delete_vpc_enis_on_destroy"])
            check_type(argname="argument enable_inter_container_traffic_encryption", value=enable_inter_container_traffic_encryption, expected_type=type_hints["enable_inter_container_traffic_encryption"])
            check_type(argname="argument enable_managed_spot_training", value=enable_managed_spot_training, expected_type=type_hints["enable_managed_spot_training"])
            check_type(argname="argument enable_network_isolation", value=enable_network_isolation, expected_type=type_hints["enable_network_isolation"])
            check_type(argname="argument environment", value=environment, expected_type=type_hints["environment"])
            check_type(argname="argument experiment_config", value=experiment_config, expected_type=type_hints["experiment_config"])
            check_type(argname="argument hyper_parameters", value=hyper_parameters, expected_type=type_hints["hyper_parameters"])
            check_type(argname="argument infra_check_config", value=infra_check_config, expected_type=type_hints["infra_check_config"])
            check_type(argname="argument input_data_config", value=input_data_config, expected_type=type_hints["input_data_config"])
            check_type(argname="argument mlflow_config", value=mlflow_config, expected_type=type_hints["mlflow_config"])
            check_type(argname="argument model_package_config", value=model_package_config, expected_type=type_hints["model_package_config"])
            check_type(argname="argument output_data_config", value=output_data_config, expected_type=type_hints["output_data_config"])
            check_type(argname="argument profiler_config", value=profiler_config, expected_type=type_hints["profiler_config"])
            check_type(argname="argument profiler_rule_configurations", value=profiler_rule_configurations, expected_type=type_hints["profiler_rule_configurations"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument remote_debug_config", value=remote_debug_config, expected_type=type_hints["remote_debug_config"])
            check_type(argname="argument resource_config", value=resource_config, expected_type=type_hints["resource_config"])
            check_type(argname="argument retry_strategy", value=retry_strategy, expected_type=type_hints["retry_strategy"])
            check_type(argname="argument serverless_job_config", value=serverless_job_config, expected_type=type_hints["serverless_job_config"])
            check_type(argname="argument session_chaining_config", value=session_chaining_config, expected_type=type_hints["session_chaining_config"])
            check_type(argname="argument stopping_condition", value=stopping_condition, expected_type=type_hints["stopping_condition"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
            check_type(argname="argument tensor_board_output_config", value=tensor_board_output_config, expected_type=type_hints["tensor_board_output_config"])
            check_type(argname="argument timeouts", value=timeouts, expected_type=type_hints["timeouts"])
            check_type(argname="argument vpc_config", value=vpc_config, expected_type=type_hints["vpc_config"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "role_arn": role_arn,
            "training_job_name": training_job_name,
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
        if algorithm_specification is not None:
            self._values["algorithm_specification"] = algorithm_specification
        if checkpoint_config is not None:
            self._values["checkpoint_config"] = checkpoint_config
        if debug_hook_config is not None:
            self._values["debug_hook_config"] = debug_hook_config
        if debug_rule_configurations is not None:
            self._values["debug_rule_configurations"] = debug_rule_configurations
        if delete_model_packages_on_destroy is not None:
            self._values["delete_model_packages_on_destroy"] = delete_model_packages_on_destroy
        if delete_vpc_enis_on_destroy is not None:
            self._values["delete_vpc_enis_on_destroy"] = delete_vpc_enis_on_destroy
        if enable_inter_container_traffic_encryption is not None:
            self._values["enable_inter_container_traffic_encryption"] = enable_inter_container_traffic_encryption
        if enable_managed_spot_training is not None:
            self._values["enable_managed_spot_training"] = enable_managed_spot_training
        if enable_network_isolation is not None:
            self._values["enable_network_isolation"] = enable_network_isolation
        if environment is not None:
            self._values["environment"] = environment
        if experiment_config is not None:
            self._values["experiment_config"] = experiment_config
        if hyper_parameters is not None:
            self._values["hyper_parameters"] = hyper_parameters
        if infra_check_config is not None:
            self._values["infra_check_config"] = infra_check_config
        if input_data_config is not None:
            self._values["input_data_config"] = input_data_config
        if mlflow_config is not None:
            self._values["mlflow_config"] = mlflow_config
        if model_package_config is not None:
            self._values["model_package_config"] = model_package_config
        if output_data_config is not None:
            self._values["output_data_config"] = output_data_config
        if profiler_config is not None:
            self._values["profiler_config"] = profiler_config
        if profiler_rule_configurations is not None:
            self._values["profiler_rule_configurations"] = profiler_rule_configurations
        if region is not None:
            self._values["region"] = region
        if remote_debug_config is not None:
            self._values["remote_debug_config"] = remote_debug_config
        if resource_config is not None:
            self._values["resource_config"] = resource_config
        if retry_strategy is not None:
            self._values["retry_strategy"] = retry_strategy
        if serverless_job_config is not None:
            self._values["serverless_job_config"] = serverless_job_config
        if session_chaining_config is not None:
            self._values["session_chaining_config"] = session_chaining_config
        if stopping_condition is not None:
            self._values["stopping_condition"] = stopping_condition
        if tags is not None:
            self._values["tags"] = tags
        if tensor_board_output_config is not None:
            self._values["tensor_board_output_config"] = tensor_board_output_config
        if timeouts is not None:
            self._values["timeouts"] = timeouts
        if vpc_config is not None:
            self._values["vpc_config"] = vpc_config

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
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#role_arn SagemakerTrainingJob#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def training_job_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_job_name SagemakerTrainingJob#training_job_name}.'''
        result = self._values.get("training_job_name")
        assert result is not None, "Required property 'training_job_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def algorithm_specification(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecification"]]]:
        '''algorithm_specification block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#algorithm_specification SagemakerTrainingJob#algorithm_specification}
        '''
        result = self._values.get("algorithm_specification")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobAlgorithmSpecification"]]], result)

    @builtins.property
    def checkpoint_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobCheckpointConfig"]]]:
        '''checkpoint_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#checkpoint_config SagemakerTrainingJob#checkpoint_config}
        '''
        result = self._values.get("checkpoint_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobCheckpointConfig"]]], result)

    @builtins.property
    def debug_hook_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfig"]]]:
        '''debug_hook_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#debug_hook_config SagemakerTrainingJob#debug_hook_config}
        '''
        result = self._values.get("debug_hook_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfig"]]], result)

    @builtins.property
    def debug_rule_configurations(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugRuleConfigurations"]]]:
        '''debug_rule_configurations block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#debug_rule_configurations SagemakerTrainingJob#debug_rule_configurations}
        '''
        result = self._values.get("debug_rule_configurations")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugRuleConfigurations"]]], result)

    @builtins.property
    def delete_model_packages_on_destroy(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether to delete model packages in the configured model package group when destroying the training job.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete_model_packages_on_destroy SagemakerTrainingJob#delete_model_packages_on_destroy}
        '''
        result = self._values.get("delete_model_packages_on_destroy")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def delete_vpc_enis_on_destroy(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Whether to delete detached VPC ENIs that SageMaker may leave behind when destroying the training job.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete_vpc_enis_on_destroy SagemakerTrainingJob#delete_vpc_enis_on_destroy}
        '''
        result = self._values.get("delete_vpc_enis_on_destroy")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def enable_inter_container_traffic_encryption(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_inter_container_traffic_encryption SagemakerTrainingJob#enable_inter_container_traffic_encryption}.'''
        result = self._values.get("enable_inter_container_traffic_encryption")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def enable_managed_spot_training(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_managed_spot_training SagemakerTrainingJob#enable_managed_spot_training}.'''
        result = self._values.get("enable_managed_spot_training")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def enable_network_isolation(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_network_isolation SagemakerTrainingJob#enable_network_isolation}.'''
        result = self._values.get("enable_network_isolation")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def environment(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#environment SagemakerTrainingJob#environment}.'''
        result = self._values.get("environment")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def experiment_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobExperimentConfig"]]]:
        '''experiment_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#experiment_config SagemakerTrainingJob#experiment_config}
        '''
        result = self._values.get("experiment_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobExperimentConfig"]]], result)

    @builtins.property
    def hyper_parameters(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hyper_parameters SagemakerTrainingJob#hyper_parameters}.'''
        result = self._values.get("hyper_parameters")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def infra_check_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInfraCheckConfig"]]]:
        '''infra_check_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#infra_check_config SagemakerTrainingJob#infra_check_config}
        '''
        result = self._values.get("infra_check_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInfraCheckConfig"]]], result)

    @builtins.property
    def input_data_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfig"]]]:
        '''input_data_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#input_data_config SagemakerTrainingJob#input_data_config}
        '''
        result = self._values.get("input_data_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfig"]]], result)

    @builtins.property
    def mlflow_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobMlflowConfig"]]]:
        '''mlflow_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_config SagemakerTrainingJob#mlflow_config}
        '''
        result = self._values.get("mlflow_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobMlflowConfig"]]], result)

    @builtins.property
    def model_package_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobModelPackageConfig"]]]:
        '''model_package_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#model_package_config SagemakerTrainingJob#model_package_config}
        '''
        result = self._values.get("model_package_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobModelPackageConfig"]]], result)

    @builtins.property
    def output_data_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobOutputDataConfig"]]]:
        '''output_data_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#output_data_config SagemakerTrainingJob#output_data_config}
        '''
        result = self._values.get("output_data_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobOutputDataConfig"]]], result)

    @builtins.property
    def profiler_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerConfig"]]]:
        '''profiler_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiler_config SagemakerTrainingJob#profiler_config}
        '''
        result = self._values.get("profiler_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerConfig"]]], result)

    @builtins.property
    def profiler_rule_configurations(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerRuleConfigurations"]]]:
        '''profiler_rule_configurations block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiler_rule_configurations SagemakerTrainingJob#profiler_rule_configurations}
        '''
        result = self._values.get("profiler_rule_configurations")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerRuleConfigurations"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#region SagemakerTrainingJob#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def remote_debug_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRemoteDebugConfig"]]]:
        '''remote_debug_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#remote_debug_config SagemakerTrainingJob#remote_debug_config}
        '''
        result = self._values.get("remote_debug_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRemoteDebugConfig"]]], result)

    @builtins.property
    def resource_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfig"]]]:
        '''resource_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#resource_config SagemakerTrainingJob#resource_config}
        '''
        result = self._values.get("resource_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfig"]]], result)

    @builtins.property
    def retry_strategy(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRetryStrategy"]]]:
        '''retry_strategy block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#retry_strategy SagemakerTrainingJob#retry_strategy}
        '''
        result = self._values.get("retry_strategy")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRetryStrategy"]]], result)

    @builtins.property
    def serverless_job_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobServerlessJobConfig"]]]:
        '''serverless_job_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#serverless_job_config SagemakerTrainingJob#serverless_job_config}
        '''
        result = self._values.get("serverless_job_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobServerlessJobConfig"]]], result)

    @builtins.property
    def session_chaining_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobSessionChainingConfig"]]]:
        '''session_chaining_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#session_chaining_config SagemakerTrainingJob#session_chaining_config}
        '''
        result = self._values.get("session_chaining_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobSessionChainingConfig"]]], result)

    @builtins.property
    def stopping_condition(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobStoppingCondition"]]]:
        '''stopping_condition block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#stopping_condition SagemakerTrainingJob#stopping_condition}
        '''
        result = self._values.get("stopping_condition")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobStoppingCondition"]]], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#tags SagemakerTrainingJob#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def tensor_board_output_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobTensorBoardOutputConfig"]]]:
        '''tensor_board_output_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#tensor_board_output_config SagemakerTrainingJob#tensor_board_output_config}
        '''
        result = self._values.get("tensor_board_output_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobTensorBoardOutputConfig"]]], result)

    @builtins.property
    def timeouts(self) -> typing.Optional["SagemakerTrainingJobTimeouts"]:
        '''timeouts block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#timeouts SagemakerTrainingJob#timeouts}
        '''
        result = self._values.get("timeouts")
        return typing.cast(typing.Optional["SagemakerTrainingJobTimeouts"], result)

    @builtins.property
    def vpc_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobVpcConfig"]]]:
        '''vpc_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#vpc_config SagemakerTrainingJob#vpc_config}
        '''
        result = self._values.get("vpc_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobVpcConfig"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugHookConfig",
    jsii_struct_bases=[],
    name_mapping={
        "s3_output_path": "s3OutputPath",
        "collection_configurations": "collectionConfigurations",
        "hook_parameters": "hookParameters",
        "local_path": "localPath",
    },
)
class SagemakerTrainingJobDebugHookConfig:
    def __init__(
        self,
        *,
        s3_output_path: builtins.str,
        collection_configurations: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugHookConfigCollectionConfigurations", typing.Dict[builtins.str, typing.Any]]]]] = None,
        hook_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        local_path: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param s3_output_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.
        :param collection_configurations: collection_configurations block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#collection_configurations SagemakerTrainingJob#collection_configurations}
        :param hook_parameters: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hook_parameters SagemakerTrainingJob#hook_parameters}.
        :param local_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__01a686ad2b0e9a7c327feb7924c3a6a510f58b0b36c45ed05db509a9d84a4add)
            check_type(argname="argument s3_output_path", value=s3_output_path, expected_type=type_hints["s3_output_path"])
            check_type(argname="argument collection_configurations", value=collection_configurations, expected_type=type_hints["collection_configurations"])
            check_type(argname="argument hook_parameters", value=hook_parameters, expected_type=type_hints["hook_parameters"])
            check_type(argname="argument local_path", value=local_path, expected_type=type_hints["local_path"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "s3_output_path": s3_output_path,
        }
        if collection_configurations is not None:
            self._values["collection_configurations"] = collection_configurations
        if hook_parameters is not None:
            self._values["hook_parameters"] = hook_parameters
        if local_path is not None:
            self._values["local_path"] = local_path

    @builtins.property
    def s3_output_path(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.'''
        result = self._values.get("s3_output_path")
        assert result is not None, "Required property 's3_output_path' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def collection_configurations(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]]:
        '''collection_configurations block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#collection_configurations SagemakerTrainingJob#collection_configurations}
        '''
        result = self._values.get("collection_configurations")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]], result)

    @builtins.property
    def hook_parameters(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hook_parameters SagemakerTrainingJob#hook_parameters}.'''
        result = self._values.get("hook_parameters")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def local_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.'''
        result = self._values.get("local_path")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobDebugHookConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugHookConfigCollectionConfigurations",
    jsii_struct_bases=[],
    name_mapping={
        "collection_name": "collectionName",
        "collection_parameters": "collectionParameters",
    },
)
class SagemakerTrainingJobDebugHookConfigCollectionConfigurations:
    def __init__(
        self,
        *,
        collection_name: typing.Optional[builtins.str] = None,
        collection_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    ) -> None:
        '''
        :param collection_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#collection_name SagemakerTrainingJob#collection_name}.
        :param collection_parameters: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#collection_parameters SagemakerTrainingJob#collection_parameters}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e191b2a763629ec6eb96ac556d0a473e55bb2d47bc0a86dfcaf9c7c8f80b5aa1)
            check_type(argname="argument collection_name", value=collection_name, expected_type=type_hints["collection_name"])
            check_type(argname="argument collection_parameters", value=collection_parameters, expected_type=type_hints["collection_parameters"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if collection_name is not None:
            self._values["collection_name"] = collection_name
        if collection_parameters is not None:
            self._values["collection_parameters"] = collection_parameters

    @builtins.property
    def collection_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#collection_name SagemakerTrainingJob#collection_name}.'''
        result = self._values.get("collection_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def collection_parameters(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#collection_parameters SagemakerTrainingJob#collection_parameters}.'''
        result = self._values.get("collection_parameters")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobDebugHookConfigCollectionConfigurations(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobDebugHookConfigCollectionConfigurationsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugHookConfigCollectionConfigurationsList",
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
            type_hints = cached_type_hints(_typecheckingstub__2927a41c752af224a76f9fa64db52d49238096c2b4b04a24b739f924cc90390e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobDebugHookConfigCollectionConfigurationsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__48484eb73fcda6c633163c8f1b77252fe3e8a29c6724aac8624b22bbba0fcf66)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobDebugHookConfigCollectionConfigurationsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__462891ab34118a0d27c023d8af7839b278b94d414dbdf85cd2a1c80347903aa8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobDebugHookConfigCollectionConfigurationsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugHookConfigCollectionConfigurationsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0a83259b9877d0cc633f0a4f60fae3b9110d420d3df5071bf2a98ae44e9aa2f2)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetCollectionName")
    def reset_collection_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCollectionName", []))

    @jsii.member(jsii_name="resetCollectionParameters")
    def reset_collection_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCollectionParameters", []))

    @builtins.property
    @jsii.member(jsii_name="collectionNameInput")
    def collection_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "collectionNameInput"))

    @builtins.property
    @jsii.member(jsii_name="collectionParametersInput")
    def collection_parameters_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "collectionParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="collectionName")
    def collection_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "collectionName"))

    @collection_name.setter
    def collection_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a4902d3cffa18dd43f3b029a34e7596edb8b4f9f80506d39fe2100b0172c0a86)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "collectionName", value)

    @builtins.property
    @jsii.member(jsii_name="collectionParameters")
    def collection_parameters(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "collectionParameters"))

    @collection_parameters.setter
    def collection_parameters(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__162770b239c5d6a6c4124d5cdd3208dbefc77e5f5eff8f2fe79ac6020e0e95b2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "collectionParameters", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__170f64f109d9ce5e607b05409ef5d4fd41428ca4b3205bdc8202fe4ef3974c6b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobDebugHookConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugHookConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__5cb028da9e80c2d9e042216a6dd54468309e6819cfab073db91a985f1a206db9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobDebugHookConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ef01fbdefa2726418aaecd7af764fe45e7e376235938367b8e79b8fdf580ccaa)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobDebugHookConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5abeec59b1480b903b9cd8c7144197ebd9e3ce2354d7ab2a4f1306aa219bc524)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobDebugHookConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugHookConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__42bc5efe72d298f0c6fa06e9890f439a34e6c413d342f36d71ca9b39fb0886a9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCollectionConfigurations")
    def put_collection_configurations(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobDebugHookConfigCollectionConfigurations", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__509dfed8e9d10a61cd0a1340429e83bf8692083a13dc5bd7ee96dc89295dcbfd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCollectionConfigurations", [value]))

    @jsii.member(jsii_name="resetCollectionConfigurations")
    def reset_collection_configurations(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCollectionConfigurations", []))

    @jsii.member(jsii_name="resetHookParameters")
    def reset_hook_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetHookParameters", []))

    @jsii.member(jsii_name="resetLocalPath")
    def reset_local_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLocalPath", []))

    @builtins.property
    @jsii.member(jsii_name="collectionConfigurations")
    def collection_configurations(
        self,
    ) -> "SagemakerTrainingJobDebugHookConfigCollectionConfigurationsList":
        return typing.cast("SagemakerTrainingJobDebugHookConfigCollectionConfigurationsList", jsii.get(self, "collectionConfigurations"))

    @builtins.property
    @jsii.member(jsii_name="collectionConfigurationsInput")
    def collection_configurations_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugHookConfigCollectionConfigurations"]]], jsii.get(self, "collectionConfigurationsInput"))

    @builtins.property
    @jsii.member(jsii_name="hookParametersInput")
    def hook_parameters_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "hookParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="localPathInput")
    def local_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "localPathInput"))

    @builtins.property
    @jsii.member(jsii_name="s3OutputPathInput")
    def s3_output_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3OutputPathInput"))

    @builtins.property
    @jsii.member(jsii_name="hookParameters")
    def hook_parameters(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "hookParameters"))

    @hook_parameters.setter
    def hook_parameters(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d29c218bdb7160a5ed54049b11a19ef2bd5489cb1c859d518bc72b241204ca2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "hookParameters", value)

    @builtins.property
    @jsii.member(jsii_name="localPath")
    def local_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "localPath"))

    @local_path.setter
    def local_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3ea346f74277fc6492adf001496690fde15607a2438c20de4ff4acbf27d090f1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "localPath", value)

    @builtins.property
    @jsii.member(jsii_name="s3OutputPath")
    def s3_output_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3OutputPath"))

    @s3_output_path.setter
    def s3_output_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__177b97e7799f75ec3ce45d14c4017c5332b3d6a09ac85e6b229d451e398a6a5b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3OutputPath", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugHookConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugHookConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugHookConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__57c35d4d682f0cb237bdf1f1eb9319fd68244cbb98b9d6ceead1b621049f5786)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugRuleConfigurations",
    jsii_struct_bases=[],
    name_mapping={
        "rule_configuration_name": "ruleConfigurationName",
        "rule_evaluator_image": "ruleEvaluatorImage",
        "instance_type": "instanceType",
        "local_path": "localPath",
        "rule_parameters": "ruleParameters",
        "s3_output_path": "s3OutputPath",
        "volume_size_in_gb": "volumeSizeInGb",
    },
)
class SagemakerTrainingJobDebugRuleConfigurations:
    def __init__(
        self,
        *,
        rule_configuration_name: builtins.str,
        rule_evaluator_image: builtins.str,
        instance_type: typing.Optional[builtins.str] = None,
        local_path: typing.Optional[builtins.str] = None,
        rule_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        s3_output_path: typing.Optional[builtins.str] = None,
        volume_size_in_gb: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param rule_configuration_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_configuration_name SagemakerTrainingJob#rule_configuration_name}.
        :param rule_evaluator_image: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_evaluator_image SagemakerTrainingJob#rule_evaluator_image}.
        :param instance_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.
        :param local_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.
        :param rule_parameters: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_parameters SagemakerTrainingJob#rule_parameters}.
        :param s3_output_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.
        :param volume_size_in_gb: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_size_in_gb SagemakerTrainingJob#volume_size_in_gb}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__84c52e04b92bc853ea6e013bc6fadc7431f8135a26ed6836df642c1566a4422b)
            check_type(argname="argument rule_configuration_name", value=rule_configuration_name, expected_type=type_hints["rule_configuration_name"])
            check_type(argname="argument rule_evaluator_image", value=rule_evaluator_image, expected_type=type_hints["rule_evaluator_image"])
            check_type(argname="argument instance_type", value=instance_type, expected_type=type_hints["instance_type"])
            check_type(argname="argument local_path", value=local_path, expected_type=type_hints["local_path"])
            check_type(argname="argument rule_parameters", value=rule_parameters, expected_type=type_hints["rule_parameters"])
            check_type(argname="argument s3_output_path", value=s3_output_path, expected_type=type_hints["s3_output_path"])
            check_type(argname="argument volume_size_in_gb", value=volume_size_in_gb, expected_type=type_hints["volume_size_in_gb"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "rule_configuration_name": rule_configuration_name,
            "rule_evaluator_image": rule_evaluator_image,
        }
        if instance_type is not None:
            self._values["instance_type"] = instance_type
        if local_path is not None:
            self._values["local_path"] = local_path
        if rule_parameters is not None:
            self._values["rule_parameters"] = rule_parameters
        if s3_output_path is not None:
            self._values["s3_output_path"] = s3_output_path
        if volume_size_in_gb is not None:
            self._values["volume_size_in_gb"] = volume_size_in_gb

    @builtins.property
    def rule_configuration_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_configuration_name SagemakerTrainingJob#rule_configuration_name}.'''
        result = self._values.get("rule_configuration_name")
        assert result is not None, "Required property 'rule_configuration_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def rule_evaluator_image(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_evaluator_image SagemakerTrainingJob#rule_evaluator_image}.'''
        result = self._values.get("rule_evaluator_image")
        assert result is not None, "Required property 'rule_evaluator_image' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def instance_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.'''
        result = self._values.get("instance_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def local_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.'''
        result = self._values.get("local_path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def rule_parameters(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_parameters SagemakerTrainingJob#rule_parameters}.'''
        result = self._values.get("rule_parameters")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def s3_output_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.'''
        result = self._values.get("s3_output_path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def volume_size_in_gb(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_size_in_gb SagemakerTrainingJob#volume_size_in_gb}.'''
        result = self._values.get("volume_size_in_gb")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobDebugRuleConfigurations(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobDebugRuleConfigurationsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugRuleConfigurationsList",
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
            type_hints = cached_type_hints(_typecheckingstub__25324591b6e267671e9237c7ce9906337a6df322d19112062233d5cd0a78a29a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobDebugRuleConfigurationsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__61c4c1e789147c123c9043626cd0343c0fb5b02f5be9e072c4cafb85ec939cc8)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobDebugRuleConfigurationsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugRuleConfigurations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugRuleConfigurations"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobDebugRuleConfigurations"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__45a0196fd0f1e344ce2e96f11d9c33b0037f5a721d12497c6ec7de441efe6064)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobDebugRuleConfigurationsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobDebugRuleConfigurationsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__608b6eb56bca491663e649fad622551b14ad3e60b6947a3bcd3b0b375f55457a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetInstanceType")
    def reset_instance_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceType", []))

    @jsii.member(jsii_name="resetLocalPath")
    def reset_local_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLocalPath", []))

    @jsii.member(jsii_name="resetRuleParameters")
    def reset_rule_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRuleParameters", []))

    @jsii.member(jsii_name="resetS3OutputPath")
    def reset_s3_output_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3OutputPath", []))

    @jsii.member(jsii_name="resetVolumeSizeInGb")
    def reset_volume_size_in_gb(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVolumeSizeInGb", []))

    @builtins.property
    @jsii.member(jsii_name="instanceTypeInput")
    def instance_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "instanceTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="localPathInput")
    def local_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "localPathInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleConfigurationNameInput")
    def rule_configuration_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ruleConfigurationNameInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleEvaluatorImageInput")
    def rule_evaluator_image_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ruleEvaluatorImageInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleParametersInput")
    def rule_parameters_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "ruleParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="s3OutputPathInput")
    def s3_output_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3OutputPathInput"))

    @builtins.property
    @jsii.member(jsii_name="volumeSizeInGbInput")
    def volume_size_in_gb_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "volumeSizeInGbInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceType")
    def instance_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceType"))

    @instance_type.setter
    def instance_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b1158927cbbe72e40f06dcbaeef3b8a44de440a9dcc9022750a35216a49ba55)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceType", value)

    @builtins.property
    @jsii.member(jsii_name="localPath")
    def local_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "localPath"))

    @local_path.setter
    def local_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0e4bd18919d0d1f5b449b3c0651c01eb9da1e53fd7c3528e023f72ccae51e2cc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "localPath", value)

    @builtins.property
    @jsii.member(jsii_name="ruleConfigurationName")
    def rule_configuration_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ruleConfigurationName"))

    @rule_configuration_name.setter
    def rule_configuration_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f65e20f0cee71d2e15b3929da89f95a6f9fc10b9449d09b732fc21d5cd205e78)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ruleConfigurationName", value)

    @builtins.property
    @jsii.member(jsii_name="ruleEvaluatorImage")
    def rule_evaluator_image(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ruleEvaluatorImage"))

    @rule_evaluator_image.setter
    def rule_evaluator_image(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c823ef0042ad278d5f333ccb6b3a0b9ed9620529d2912897981d3f2d5625eb3d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ruleEvaluatorImage", value)

    @builtins.property
    @jsii.member(jsii_name="ruleParameters")
    def rule_parameters(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "ruleParameters"))

    @rule_parameters.setter
    def rule_parameters(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7cff67a6aa66f84eded0e1923de07f2e20771580b5640ea32721470b604d40d0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ruleParameters", value)

    @builtins.property
    @jsii.member(jsii_name="s3OutputPath")
    def s3_output_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3OutputPath"))

    @s3_output_path.setter
    def s3_output_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d2dca2e58718fa8de232b1a4fff42e0f099a045192463926a3a039a8442c6b37)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3OutputPath", value)

    @builtins.property
    @jsii.member(jsii_name="volumeSizeInGb")
    def volume_size_in_gb(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "volumeSizeInGb"))

    @volume_size_in_gb.setter
    def volume_size_in_gb(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d983e040251d4ad2bd460aebeedf12eee5679f26a29f34f329d70f321d6214c2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "volumeSizeInGb", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugRuleConfigurations"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugRuleConfigurations"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobDebugRuleConfigurations"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__50b92b066291671550b0f41b0e27bc3780e5d69f6de4f14ed5b5d16486e4d173)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobExperimentConfig",
    jsii_struct_bases=[],
    name_mapping={
        "experiment_name": "experimentName",
        "run_name": "runName",
        "trial_component_display_name": "trialComponentDisplayName",
        "trial_name": "trialName",
    },
)
class SagemakerTrainingJobExperimentConfig:
    def __init__(
        self,
        *,
        experiment_name: typing.Optional[builtins.str] = None,
        run_name: typing.Optional[builtins.str] = None,
        trial_component_display_name: typing.Optional[builtins.str] = None,
        trial_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param experiment_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#experiment_name SagemakerTrainingJob#experiment_name}.
        :param run_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#run_name SagemakerTrainingJob#run_name}.
        :param trial_component_display_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#trial_component_display_name SagemakerTrainingJob#trial_component_display_name}.
        :param trial_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#trial_name SagemakerTrainingJob#trial_name}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2505ea17cade666152990f23dda798984159c28896922deff1cfbfbd0b30ec1c)
            check_type(argname="argument experiment_name", value=experiment_name, expected_type=type_hints["experiment_name"])
            check_type(argname="argument run_name", value=run_name, expected_type=type_hints["run_name"])
            check_type(argname="argument trial_component_display_name", value=trial_component_display_name, expected_type=type_hints["trial_component_display_name"])
            check_type(argname="argument trial_name", value=trial_name, expected_type=type_hints["trial_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if experiment_name is not None:
            self._values["experiment_name"] = experiment_name
        if run_name is not None:
            self._values["run_name"] = run_name
        if trial_component_display_name is not None:
            self._values["trial_component_display_name"] = trial_component_display_name
        if trial_name is not None:
            self._values["trial_name"] = trial_name

    @builtins.property
    def experiment_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#experiment_name SagemakerTrainingJob#experiment_name}.'''
        result = self._values.get("experiment_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def run_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#run_name SagemakerTrainingJob#run_name}.'''
        result = self._values.get("run_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def trial_component_display_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#trial_component_display_name SagemakerTrainingJob#trial_component_display_name}.'''
        result = self._values.get("trial_component_display_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def trial_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#trial_name SagemakerTrainingJob#trial_name}.'''
        result = self._values.get("trial_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobExperimentConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobExperimentConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobExperimentConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__e896ac90d7525fb58bf2c654d56dbf7969c845f3e37e99d5921f981bc52bb612)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobExperimentConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4a5bc8a94186aa40ddeff73eef217837d6cb64cadb3a1d1f87b332328e5c3ab2)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobExperimentConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobExperimentConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobExperimentConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobExperimentConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5537101cddbf81acdf3bb5fc84f2198d15f737ce286a3aeade5d60e3ceddd4f8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobExperimentConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobExperimentConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__7278de389f7c3ffebd1422a704e2c8fd7d5d4e2a8180ad24b7ab8158d9414a74)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetExperimentName")
    def reset_experiment_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExperimentName", []))

    @jsii.member(jsii_name="resetRunName")
    def reset_run_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRunName", []))

    @jsii.member(jsii_name="resetTrialComponentDisplayName")
    def reset_trial_component_display_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrialComponentDisplayName", []))

    @jsii.member(jsii_name="resetTrialName")
    def reset_trial_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrialName", []))

    @builtins.property
    @jsii.member(jsii_name="experimentNameInput")
    def experiment_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "experimentNameInput"))

    @builtins.property
    @jsii.member(jsii_name="runNameInput")
    def run_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "runNameInput"))

    @builtins.property
    @jsii.member(jsii_name="trialComponentDisplayNameInput")
    def trial_component_display_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trialComponentDisplayNameInput"))

    @builtins.property
    @jsii.member(jsii_name="trialNameInput")
    def trial_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trialNameInput"))

    @builtins.property
    @jsii.member(jsii_name="experimentName")
    def experiment_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "experimentName"))

    @experiment_name.setter
    def experiment_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__29230e0764ba4db451d814f86f7e362bbb9b6f608edecab4fe78e1afd5f9ab48)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "experimentName", value)

    @builtins.property
    @jsii.member(jsii_name="runName")
    def run_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "runName"))

    @run_name.setter
    def run_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__91db53e840da8c986d7f2aaf6e211d96938f2785918d72878033ba4d2a87506a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "runName", value)

    @builtins.property
    @jsii.member(jsii_name="trialComponentDisplayName")
    def trial_component_display_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trialComponentDisplayName"))

    @trial_component_display_name.setter
    def trial_component_display_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e31f063407b0fbe592e7431c3914c2c0cfeb0d933d09c2f75a38acba5fdc36ea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trialComponentDisplayName", value)

    @builtins.property
    @jsii.member(jsii_name="trialName")
    def trial_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trialName"))

    @trial_name.setter
    def trial_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__01df34840d7e4d20a3ca3dc0be9ae88b73447d6e9c48929ac15c180b8ab54ff1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trialName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobExperimentConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobExperimentConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobExperimentConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79d75f73f34a689d738000ba3d7af552fe660e67275be7568add77600abe13e0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInfraCheckConfig",
    jsii_struct_bases=[],
    name_mapping={"enable_infra_check": "enableInfraCheck"},
)
class SagemakerTrainingJobInfraCheckConfig:
    def __init__(
        self,
        *,
        enable_infra_check: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param enable_infra_check: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_infra_check SagemakerTrainingJob#enable_infra_check}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__13c5f4fd2bb71b5356c38ea229ad0794fc6723d376c6755e5aad35e5a5b9eaed)
            check_type(argname="argument enable_infra_check", value=enable_infra_check, expected_type=type_hints["enable_infra_check"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if enable_infra_check is not None:
            self._values["enable_infra_check"] = enable_infra_check

    @builtins.property
    def enable_infra_check(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_infra_check SagemakerTrainingJob#enable_infra_check}.'''
        result = self._values.get("enable_infra_check")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInfraCheckConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobInfraCheckConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInfraCheckConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__6181f07c58b2e147fcde5072ffe76928d4097393c4d51bc0abde3cc04eca21a4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInfraCheckConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__64ebde8704926267b3823fc5ed9347e2710b9d113551af135fa4faf2ba2f7238)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInfraCheckConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInfraCheckConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInfraCheckConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInfraCheckConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e7c0f437cba7a43acc1b50497411f97b9c01006335c598a4b47b663d73b92684)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInfraCheckConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInfraCheckConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b46a5299deae98003e6cb8b4deb109449b0c5455c06652f8472f02ce20188e04)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetEnableInfraCheck")
    def reset_enable_infra_check(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableInfraCheck", []))

    @builtins.property
    @jsii.member(jsii_name="enableInfraCheckInput")
    def enable_infra_check_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableInfraCheckInput"))

    @builtins.property
    @jsii.member(jsii_name="enableInfraCheck")
    def enable_infra_check(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableInfraCheck"))

    @enable_infra_check.setter
    def enable_infra_check(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c40fb0852b70e2eea7804132e2088f7db02769a839e3d16bc26fe57f95ff36e0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableInfraCheck", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInfraCheckConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInfraCheckConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInfraCheckConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5344f740f0a179dbed5856736fdcd690c20f4618b38617274c5e189039fae672)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfig",
    jsii_struct_bases=[],
    name_mapping={
        "channel_name": "channelName",
        "compression_type": "compressionType",
        "content_type": "contentType",
        "data_source": "dataSource",
        "input_mode": "inputMode",
        "record_wrapper_type": "recordWrapperType",
        "shuffle_config": "shuffleConfig",
    },
)
class SagemakerTrainingJobInputDataConfig:
    def __init__(
        self,
        *,
        channel_name: builtins.str,
        compression_type: typing.Optional[builtins.str] = None,
        content_type: typing.Optional[builtins.str] = None,
        data_source: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSource", typing.Dict[builtins.str, typing.Any]]]]] = None,
        input_mode: typing.Optional[builtins.str] = None,
        record_wrapper_type: typing.Optional[builtins.str] = None,
        shuffle_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigShuffleConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param channel_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#channel_name SagemakerTrainingJob#channel_name}.
        :param compression_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#compression_type SagemakerTrainingJob#compression_type}.
        :param content_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#content_type SagemakerTrainingJob#content_type}.
        :param data_source: data_source block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#data_source SagemakerTrainingJob#data_source}
        :param input_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#input_mode SagemakerTrainingJob#input_mode}.
        :param record_wrapper_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#record_wrapper_type SagemakerTrainingJob#record_wrapper_type}.
        :param shuffle_config: shuffle_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#shuffle_config SagemakerTrainingJob#shuffle_config}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9a43d878e9f27fdd3e29074dcf2f6bdbc9f77e931c8e644cbe59fb5943e011b0)
            check_type(argname="argument channel_name", value=channel_name, expected_type=type_hints["channel_name"])
            check_type(argname="argument compression_type", value=compression_type, expected_type=type_hints["compression_type"])
            check_type(argname="argument content_type", value=content_type, expected_type=type_hints["content_type"])
            check_type(argname="argument data_source", value=data_source, expected_type=type_hints["data_source"])
            check_type(argname="argument input_mode", value=input_mode, expected_type=type_hints["input_mode"])
            check_type(argname="argument record_wrapper_type", value=record_wrapper_type, expected_type=type_hints["record_wrapper_type"])
            check_type(argname="argument shuffle_config", value=shuffle_config, expected_type=type_hints["shuffle_config"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "channel_name": channel_name,
        }
        if compression_type is not None:
            self._values["compression_type"] = compression_type
        if content_type is not None:
            self._values["content_type"] = content_type
        if data_source is not None:
            self._values["data_source"] = data_source
        if input_mode is not None:
            self._values["input_mode"] = input_mode
        if record_wrapper_type is not None:
            self._values["record_wrapper_type"] = record_wrapper_type
        if shuffle_config is not None:
            self._values["shuffle_config"] = shuffle_config

    @builtins.property
    def channel_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#channel_name SagemakerTrainingJob#channel_name}.'''
        result = self._values.get("channel_name")
        assert result is not None, "Required property 'channel_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def compression_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#compression_type SagemakerTrainingJob#compression_type}.'''
        result = self._values.get("compression_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def content_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#content_type SagemakerTrainingJob#content_type}.'''
        result = self._values.get("content_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def data_source(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSource"]]]:
        '''data_source block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#data_source SagemakerTrainingJob#data_source}
        '''
        result = self._values.get("data_source")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSource"]]], result)

    @builtins.property
    def input_mode(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#input_mode SagemakerTrainingJob#input_mode}.'''
        result = self._values.get("input_mode")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def record_wrapper_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#record_wrapper_type SagemakerTrainingJob#record_wrapper_type}.'''
        result = self._values.get("record_wrapper_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def shuffle_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigShuffleConfig"]]]:
        '''shuffle_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#shuffle_config SagemakerTrainingJob#shuffle_config}
        '''
        result = self._values.get("shuffle_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigShuffleConfig"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInputDataConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSource",
    jsii_struct_bases=[],
    name_mapping={
        "file_system_data_source": "fileSystemDataSource",
        "s3_data_source": "s3DataSource",
    },
)
class SagemakerTrainingJobInputDataConfigDataSource:
    def __init__(
        self,
        *,
        file_system_data_source: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource", typing.Dict[builtins.str, typing.Any]]]]] = None,
        s3_data_source: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param file_system_data_source: file_system_data_source block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_data_source SagemakerTrainingJob#file_system_data_source}
        :param s3_data_source: s3_data_source block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_data_source SagemakerTrainingJob#s3_data_source}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ea6200aef83de42d93cc62b6e25dacc751421154df70cf0057fc5c37da812ac)
            check_type(argname="argument file_system_data_source", value=file_system_data_source, expected_type=type_hints["file_system_data_source"])
            check_type(argname="argument s3_data_source", value=s3_data_source, expected_type=type_hints["s3_data_source"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if file_system_data_source is not None:
            self._values["file_system_data_source"] = file_system_data_source
        if s3_data_source is not None:
            self._values["s3_data_source"] = s3_data_source

    @builtins.property
    def file_system_data_source(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]]:
        '''file_system_data_source block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_data_source SagemakerTrainingJob#file_system_data_source}
        '''
        result = self._values.get("file_system_data_source")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]], result)

    @builtins.property
    def s3_data_source(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]]:
        '''s3_data_source block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_data_source SagemakerTrainingJob#s3_data_source}
        '''
        result = self._values.get("s3_data_source")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInputDataConfigDataSource(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource",
    jsii_struct_bases=[],
    name_mapping={
        "directory_path": "directoryPath",
        "file_system_access_mode": "fileSystemAccessMode",
        "file_system_id": "fileSystemId",
        "file_system_type": "fileSystemType",
    },
)
class SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource:
    def __init__(
        self,
        *,
        directory_path: builtins.str,
        file_system_access_mode: builtins.str,
        file_system_id: builtins.str,
        file_system_type: builtins.str,
    ) -> None:
        '''
        :param directory_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#directory_path SagemakerTrainingJob#directory_path}.
        :param file_system_access_mode: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_access_mode SagemakerTrainingJob#file_system_access_mode}.
        :param file_system_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_id SagemakerTrainingJob#file_system_id}.
        :param file_system_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_type SagemakerTrainingJob#file_system_type}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d0828ebb413c285f9ee2c0b636b37a4d3625fda056779f8b0dfe7ee84b0ec277)
            check_type(argname="argument directory_path", value=directory_path, expected_type=type_hints["directory_path"])
            check_type(argname="argument file_system_access_mode", value=file_system_access_mode, expected_type=type_hints["file_system_access_mode"])
            check_type(argname="argument file_system_id", value=file_system_id, expected_type=type_hints["file_system_id"])
            check_type(argname="argument file_system_type", value=file_system_type, expected_type=type_hints["file_system_type"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "directory_path": directory_path,
            "file_system_access_mode": file_system_access_mode,
            "file_system_id": file_system_id,
            "file_system_type": file_system_type,
        }

    @builtins.property
    def directory_path(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#directory_path SagemakerTrainingJob#directory_path}.'''
        result = self._values.get("directory_path")
        assert result is not None, "Required property 'directory_path' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def file_system_access_mode(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_access_mode SagemakerTrainingJob#file_system_access_mode}.'''
        result = self._values.get("file_system_access_mode")
        assert result is not None, "Required property 'file_system_access_mode' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def file_system_id(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_id SagemakerTrainingJob#file_system_id}.'''
        result = self._values.get("file_system_id")
        assert result is not None, "Required property 'file_system_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def file_system_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#file_system_type SagemakerTrainingJob#file_system_type}.'''
        result = self._values.get("file_system_type")
        assert result is not None, "Required property 'file_system_type' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceList",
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
            type_hints = cached_type_hints(_typecheckingstub__2c5e207ce24db785e687ba27d5771b25046aa66996a41a37f6d7958cdd4a4679)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__01940edd85af264cba914938bbf3ec6a5ad915c756dc2ed9b1a6947a692ba4f8)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02171c2fe1d53905e3af3277f74acd38f349578dd677fdedcaf76ec08ad7e475)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e77030922c693c260a44c754fe452f4ef0800c8f5197632297003079877ab1e1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="directoryPathInput")
    def directory_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "directoryPathInput"))

    @builtins.property
    @jsii.member(jsii_name="fileSystemAccessModeInput")
    def file_system_access_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "fileSystemAccessModeInput"))

    @builtins.property
    @jsii.member(jsii_name="fileSystemIdInput")
    def file_system_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "fileSystemIdInput"))

    @builtins.property
    @jsii.member(jsii_name="fileSystemTypeInput")
    def file_system_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "fileSystemTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="directoryPath")
    def directory_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "directoryPath"))

    @directory_path.setter
    def directory_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__af9144ac0e966209a7acf2e8fae4e4be6fa177bca6b66bdfe291e13e0879c690)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "directoryPath", value)

    @builtins.property
    @jsii.member(jsii_name="fileSystemAccessMode")
    def file_system_access_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "fileSystemAccessMode"))

    @file_system_access_mode.setter
    def file_system_access_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2a2025e451765a80e20a85cbbcf75b4c646996088fd20d9722526f62f926631)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "fileSystemAccessMode", value)

    @builtins.property
    @jsii.member(jsii_name="fileSystemId")
    def file_system_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "fileSystemId"))

    @file_system_id.setter
    def file_system_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__af54ff789da40f5f857d848ab0f91d5fa257d8cbaccee985e400205f45799e9c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "fileSystemId", value)

    @builtins.property
    @jsii.member(jsii_name="fileSystemType")
    def file_system_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "fileSystemType"))

    @file_system_type.setter
    def file_system_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c7d2ae1b151f8cac3b7e27f28e6ce42a49e890746830bc51d1d3610f93d8cbf1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "fileSystemType", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c4686996e618bf3b21724855e0bb143a28548dc69bb7c5ea9869329b5b29f9b8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigDataSourceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceList",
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
            type_hints = cached_type_hints(_typecheckingstub__e4c5663defdb95f95d6a2d421c6b9eb803bf3dbf4caf92fab221b51ceabd3aed)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7856bb7b1e31835e482486bff898d98f0325f6dd5ca37825f8c05c3cd0a94615)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSource"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSource"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cee365ab668b4adaa4a5c8908b9d44ae469ff44f312e9aec9f25ac6403fb75ed)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigDataSourceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0fdbff49bfa438d93c4283f40a462713f136bac89a877ef78bc964ff6b2645c6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putFileSystemDataSource")
    def put_file_system_data_source(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5ab9be9145426d0deed164a1e9452b7fad14b5fa96790f84b4d35681b5a02147)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFileSystemDataSource", [value]))

    @jsii.member(jsii_name="putS3DataSource")
    def put_s3_data_source(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b513309325020a46335000bf9e1efcc91709c3732c7fb0e11798100b8d95254)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putS3DataSource", [value]))

    @jsii.member(jsii_name="resetFileSystemDataSource")
    def reset_file_system_data_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFileSystemDataSource", []))

    @jsii.member(jsii_name="resetS3DataSource")
    def reset_s3_data_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3DataSource", []))

    @builtins.property
    @jsii.member(jsii_name="fileSystemDataSource")
    def file_system_data_source(
        self,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceList":
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceList", jsii.get(self, "fileSystemDataSource"))

    @builtins.property
    @jsii.member(jsii_name="s3DataSource")
    def s3_data_source(
        self,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceList":
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceList", jsii.get(self, "s3DataSource"))

    @builtins.property
    @jsii.member(jsii_name="fileSystemDataSourceInput")
    def file_system_data_source_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource"]]], jsii.get(self, "fileSystemDataSourceInput"))

    @builtins.property
    @jsii.member(jsii_name="s3DataSourceInput")
    def s3_data_source_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]], jsii.get(self, "s3DataSourceInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSource"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSource"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSource"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d21090d03b48b0377b1225b9c6153543ef86d110bb8c2adf8d63b92e2b8cc11d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSource",
    jsii_struct_bases=[],
    name_mapping={
        "s3_data_type": "s3DataType",
        "s3_uri": "s3Uri",
        "attribute_names": "attributeNames",
        "hub_access_config": "hubAccessConfig",
        "instance_group_names": "instanceGroupNames",
        "model_access_config": "modelAccessConfig",
        "s3_data_distribution_type": "s3DataDistributionType",
    },
)
class SagemakerTrainingJobInputDataConfigDataSourceS3DataSource:
    def __init__(
        self,
        *,
        s3_data_type: builtins.str,
        s3_uri: builtins.str,
        attribute_names: typing.Optional[typing.Sequence[builtins.str]] = None,
        hub_access_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        instance_group_names: typing.Optional[typing.Sequence[builtins.str]] = None,
        model_access_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        s3_data_distribution_type: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param s3_data_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_data_type SagemakerTrainingJob#s3_data_type}.
        :param s3_uri: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_uri SagemakerTrainingJob#s3_uri}.
        :param attribute_names: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#attribute_names SagemakerTrainingJob#attribute_names}.
        :param hub_access_config: hub_access_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hub_access_config SagemakerTrainingJob#hub_access_config}
        :param instance_group_names: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_group_names SagemakerTrainingJob#instance_group_names}.
        :param model_access_config: model_access_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#model_access_config SagemakerTrainingJob#model_access_config}
        :param s3_data_distribution_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_data_distribution_type SagemakerTrainingJob#s3_data_distribution_type}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ae7b2dad537e72bc49fe5016a4d54eb1058ecb5cb7c1e3c42cb055bcc3fc3c1e)
            check_type(argname="argument s3_data_type", value=s3_data_type, expected_type=type_hints["s3_data_type"])
            check_type(argname="argument s3_uri", value=s3_uri, expected_type=type_hints["s3_uri"])
            check_type(argname="argument attribute_names", value=attribute_names, expected_type=type_hints["attribute_names"])
            check_type(argname="argument hub_access_config", value=hub_access_config, expected_type=type_hints["hub_access_config"])
            check_type(argname="argument instance_group_names", value=instance_group_names, expected_type=type_hints["instance_group_names"])
            check_type(argname="argument model_access_config", value=model_access_config, expected_type=type_hints["model_access_config"])
            check_type(argname="argument s3_data_distribution_type", value=s3_data_distribution_type, expected_type=type_hints["s3_data_distribution_type"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "s3_data_type": s3_data_type,
            "s3_uri": s3_uri,
        }
        if attribute_names is not None:
            self._values["attribute_names"] = attribute_names
        if hub_access_config is not None:
            self._values["hub_access_config"] = hub_access_config
        if instance_group_names is not None:
            self._values["instance_group_names"] = instance_group_names
        if model_access_config is not None:
            self._values["model_access_config"] = model_access_config
        if s3_data_distribution_type is not None:
            self._values["s3_data_distribution_type"] = s3_data_distribution_type

    @builtins.property
    def s3_data_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_data_type SagemakerTrainingJob#s3_data_type}.'''
        result = self._values.get("s3_data_type")
        assert result is not None, "Required property 's3_data_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def s3_uri(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_uri SagemakerTrainingJob#s3_uri}.'''
        result = self._values.get("s3_uri")
        assert result is not None, "Required property 's3_uri' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def attribute_names(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#attribute_names SagemakerTrainingJob#attribute_names}.'''
        result = self._values.get("attribute_names")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def hub_access_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]]:
        '''hub_access_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hub_access_config SagemakerTrainingJob#hub_access_config}
        '''
        result = self._values.get("hub_access_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]], result)

    @builtins.property
    def instance_group_names(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_group_names SagemakerTrainingJob#instance_group_names}.'''
        result = self._values.get("instance_group_names")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    @builtins.property
    def model_access_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]]:
        '''model_access_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#model_access_config SagemakerTrainingJob#model_access_config}
        '''
        result = self._values.get("model_access_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]], result)

    @builtins.property
    def s3_data_distribution_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_data_distribution_type SagemakerTrainingJob#s3_data_distribution_type}.'''
        result = self._values.get("s3_data_distribution_type")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInputDataConfigDataSourceS3DataSource(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig",
    jsii_struct_bases=[],
    name_mapping={"hub_content_arn": "hubContentArn"},
)
class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig:
    def __init__(self, *, hub_content_arn: builtins.str) -> None:
        '''
        :param hub_content_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hub_content_arn SagemakerTrainingJob#hub_content_arn}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e643a229d028639da251fe9f30bde64b1737265dee83b1c46d9815a7a2544201)
            check_type(argname="argument hub_content_arn", value=hub_content_arn, expected_type=type_hints["hub_content_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "hub_content_arn": hub_content_arn,
        }

    @builtins.property
    def hub_content_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#hub_content_arn SagemakerTrainingJob#hub_content_arn}.'''
        result = self._values.get("hub_content_arn")
        assert result is not None, "Required property 'hub_content_arn' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__b134c2e57b23d60bf2f0c582fbe2b7b2adbaf71c285d26820cf7f8f26af46134)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6ed3c62c0c8f151cf0eacfdfd4a9b19c17fd1e99b35ab43b062a7b5276167cac)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2e04661b73645d403dda653a4808029334d651910272b9a4795fbc431dba96e0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f7e779a28fb54db7d8c302ac219c47e0fcc9126e98613dfd6e02621d4ecca3a4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="hubContentArnInput")
    def hub_content_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "hubContentArnInput"))

    @builtins.property
    @jsii.member(jsii_name="hubContentArn")
    def hub_content_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "hubContentArn"))

    @hub_content_arn.setter
    def hub_content_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c77d3ae7928cd54734574f4d6d176c81fc892715f4d76bd6c166c9311079291a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "hubContentArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc975c80fcfb8dfcf67a494e2111364181c3b8f1a23a93bb7a50aff9d8ac856a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceList",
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
            type_hints = cached_type_hints(_typecheckingstub__4a056f240eba51e7b568b5fe8224e4f1faabe1d850e2e98f0bfc78375e5bf4bd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dfa889f5f910a1f66ea8084c21305952c174fa3e12dad73299fdb5d805e494c0)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e63560e3791973ab0495e3e258910d738d97ae5fcd78fae378c15cf1d52ec94)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig",
    jsii_struct_bases=[],
    name_mapping={"accept_eula": "acceptEula"},
)
class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig:
    def __init__(
        self,
        *,
        accept_eula: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        '''
        :param accept_eula: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#accept_eula SagemakerTrainingJob#accept_eula}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2bf07c51dc8f3d496b82101e316e1a04a2b9901ad9ab51a5a0c021d93a9658d)
            check_type(argname="argument accept_eula", value=accept_eula, expected_type=type_hints["accept_eula"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "accept_eula": accept_eula,
        }

    @builtins.property
    def accept_eula(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#accept_eula SagemakerTrainingJob#accept_eula}.'''
        result = self._values.get("accept_eula")
        assert result is not None, "Required property 'accept_eula' is missing"
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__9ddd80c1fd12d229e6d8b4a74045aec28799f9119058bd3f36d429801511f11d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aae886ae3ade03fe057d67014489481b33f2bbcfbb2cce0a11fa8836901365db)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__74cf0ef6ba7a50c3291501ffe322d3c8037e6d26b15a9bd07450be6832324673)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__99b23da42908639b95a661c0a8d3ea77ecd6e80145fc9ebfa05d4e7d701a7700)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="acceptEulaInput")
    def accept_eula_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "acceptEulaInput"))

    @builtins.property
    @jsii.member(jsii_name="acceptEula")
    def accept_eula(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "acceptEula"))

    @accept_eula.setter
    def accept_eula(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__62763fc290fc9dbf73f084bd79ab076f4af2276d3f018d5c3dc81763f9eaa4f1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "acceptEula", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0e4bdbc40ea23213d679cd099299c4917f968a2ccf999a5ff0d5978196f964e1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f3ff70731fb516e8d2c255ac25b67e111c11c16e218ae15a8461250653a8bdfb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putHubAccessConfig")
    def put_hub_access_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dea772da94d76553c3fad9332770141bc93606693d06154c18fc3c02d35cba02)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putHubAccessConfig", [value]))

    @jsii.member(jsii_name="putModelAccessConfig")
    def put_model_access_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b1208e7e988e660ad09b53b7279f8b7f634059916850bf03be5489cfa58c6a33)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putModelAccessConfig", [value]))

    @jsii.member(jsii_name="resetAttributeNames")
    def reset_attribute_names(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAttributeNames", []))

    @jsii.member(jsii_name="resetHubAccessConfig")
    def reset_hub_access_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetHubAccessConfig", []))

    @jsii.member(jsii_name="resetInstanceGroupNames")
    def reset_instance_group_names(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceGroupNames", []))

    @jsii.member(jsii_name="resetModelAccessConfig")
    def reset_model_access_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetModelAccessConfig", []))

    @jsii.member(jsii_name="resetS3DataDistributionType")
    def reset_s3_data_distribution_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3DataDistributionType", []))

    @builtins.property
    @jsii.member(jsii_name="hubAccessConfig")
    def hub_access_config(
        self,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigList":
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigList", jsii.get(self, "hubAccessConfig"))

    @builtins.property
    @jsii.member(jsii_name="modelAccessConfig")
    def model_access_config(
        self,
    ) -> "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigList":
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigList", jsii.get(self, "modelAccessConfig"))

    @builtins.property
    @jsii.member(jsii_name="attributeNamesInput")
    def attribute_names_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "attributeNamesInput"))

    @builtins.property
    @jsii.member(jsii_name="hubAccessConfigInput")
    def hub_access_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig"]]], jsii.get(self, "hubAccessConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceGroupNamesInput")
    def instance_group_names_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "instanceGroupNamesInput"))

    @builtins.property
    @jsii.member(jsii_name="modelAccessConfigInput")
    def model_access_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig"]]], jsii.get(self, "modelAccessConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="s3DataDistributionTypeInput")
    def s3_data_distribution_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3DataDistributionTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="s3DataTypeInput")
    def s3_data_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3DataTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="s3UriInput")
    def s3_uri_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3UriInput"))

    @builtins.property
    @jsii.member(jsii_name="attributeNames")
    def attribute_names(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "attributeNames"))

    @attribute_names.setter
    def attribute_names(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__acf26431aceac49b76cd5a4f95c49e8a5863fa82f9f44ae480b809f2903bc668)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attributeNames", value)

    @builtins.property
    @jsii.member(jsii_name="instanceGroupNames")
    def instance_group_names(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "instanceGroupNames"))

    @instance_group_names.setter
    def instance_group_names(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f66e0f9f6afe5251dd183178392ac306313120d326e7f21d711513b47960950f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceGroupNames", value)

    @builtins.property
    @jsii.member(jsii_name="s3DataDistributionType")
    def s3_data_distribution_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3DataDistributionType"))

    @s3_data_distribution_type.setter
    def s3_data_distribution_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d5b5f1ed3af58cc0e119530b55dbf28df3bca44f1dea8fb1a44dd4f551ccb411)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3DataDistributionType", value)

    @builtins.property
    @jsii.member(jsii_name="s3DataType")
    def s3_data_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3DataType"))

    @s3_data_type.setter
    def s3_data_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__222d2268e3b8b57e39e5b4b6f39cefa2b0a54981d00a42a11d618651178f4817)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3DataType", value)

    @builtins.property
    @jsii.member(jsii_name="s3Uri")
    def s3_uri(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3Uri"))

    @s3_uri.setter
    def s3_uri(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8ebebb4cf8356a9f7601241ea4116a073502ba46426c6f6f9f330f70da389024)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3Uri", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigDataSourceS3DataSource"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0f026311d086490c44aeeba8b45be2edd181753c01523fcc6b86211ce9f1129d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__3fa80a0da71b9ff41c1f440a48aed3256d34669fd16e0110c03b2d3a23fd9b3a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInputDataConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__80c803fbd25b3af395336f780598d4d4cad4a49f56ed673038a53edc6d3ef790)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInputDataConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__48388612baee6edb2c0840087ba6a2a74a3cb1f91be791985899fb35d2aa2b44)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__89a7ebe9943d40b9cdecab8b07f3cc7154e1747eccf6e00d771dc218a5b79b1c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putDataSource")
    def put_data_source(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigDataSource", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2c7aebf5c797588556a76894fa998a34063967c7e6deb60df578cfb66d262281)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDataSource", [value]))

    @jsii.member(jsii_name="putShuffleConfig")
    def put_shuffle_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobInputDataConfigShuffleConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b6885efecd5c49d70bc82fb4519ae6ae6c037af2a625bd312740d44033378a4a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putShuffleConfig", [value]))

    @jsii.member(jsii_name="resetCompressionType")
    def reset_compression_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCompressionType", []))

    @jsii.member(jsii_name="resetContentType")
    def reset_content_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetContentType", []))

    @jsii.member(jsii_name="resetDataSource")
    def reset_data_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDataSource", []))

    @jsii.member(jsii_name="resetInputMode")
    def reset_input_mode(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInputMode", []))

    @jsii.member(jsii_name="resetRecordWrapperType")
    def reset_record_wrapper_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRecordWrapperType", []))

    @jsii.member(jsii_name="resetShuffleConfig")
    def reset_shuffle_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetShuffleConfig", []))

    @builtins.property
    @jsii.member(jsii_name="dataSource")
    def data_source(self) -> "SagemakerTrainingJobInputDataConfigDataSourceList":
        return typing.cast("SagemakerTrainingJobInputDataConfigDataSourceList", jsii.get(self, "dataSource"))

    @builtins.property
    @jsii.member(jsii_name="shuffleConfig")
    def shuffle_config(self) -> "SagemakerTrainingJobInputDataConfigShuffleConfigList":
        return typing.cast("SagemakerTrainingJobInputDataConfigShuffleConfigList", jsii.get(self, "shuffleConfig"))

    @builtins.property
    @jsii.member(jsii_name="channelNameInput")
    def channel_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "channelNameInput"))

    @builtins.property
    @jsii.member(jsii_name="compressionTypeInput")
    def compression_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "compressionTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="contentTypeInput")
    def content_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "contentTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="dataSourceInput")
    def data_source_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigDataSource"]]], jsii.get(self, "dataSourceInput"))

    @builtins.property
    @jsii.member(jsii_name="inputModeInput")
    def input_mode_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "inputModeInput"))

    @builtins.property
    @jsii.member(jsii_name="recordWrapperTypeInput")
    def record_wrapper_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "recordWrapperTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="shuffleConfigInput")
    def shuffle_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigShuffleConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigShuffleConfig"]]], jsii.get(self, "shuffleConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="channelName")
    def channel_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "channelName"))

    @channel_name.setter
    def channel_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6e78ae5421e7607e0da5a2f85d7e2f3d092737a16d6137ff63b7f90004f2c17e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "channelName", value)

    @builtins.property
    @jsii.member(jsii_name="compressionType")
    def compression_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "compressionType"))

    @compression_type.setter
    def compression_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30988b9094a14ebbe168b844d0e292e7b525ee56864c99d30e5fc632984bba9b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "compressionType", value)

    @builtins.property
    @jsii.member(jsii_name="contentType")
    def content_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "contentType"))

    @content_type.setter
    def content_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7229b9c86271f66cdc873c23a265439e8d7df7dceaa5f5b1ddd41af0f3134ba4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "contentType", value)

    @builtins.property
    @jsii.member(jsii_name="inputMode")
    def input_mode(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "inputMode"))

    @input_mode.setter
    def input_mode(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__27c62e0ad241324b00aae25f3fbc5de49622c6b178628b91cc9afea800d9c864)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "inputMode", value)

    @builtins.property
    @jsii.member(jsii_name="recordWrapperType")
    def record_wrapper_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "recordWrapperType"))

    @record_wrapper_type.setter
    def record_wrapper_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f51dfa6d941ade446ec55d813e755ff4520bbf34d6e89f2ac5c01f621884ca53)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "recordWrapperType", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d14e58a09e198fc16477dc9a4a069dc82af38ecae292b2b61e8e4d13b6377ac6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigShuffleConfig",
    jsii_struct_bases=[],
    name_mapping={"seed": "seed"},
)
class SagemakerTrainingJobInputDataConfigShuffleConfig:
    def __init__(self, *, seed: typing.Optional[jsii.Number] = None) -> None:
        '''
        :param seed: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#seed SagemakerTrainingJob#seed}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__297e18181c7f130ffaf4aed4108ef400d5ecdcedf857d04e34877a3bb38052bf)
            check_type(argname="argument seed", value=seed, expected_type=type_hints["seed"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if seed is not None:
            self._values["seed"] = seed

    @builtins.property
    def seed(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#seed SagemakerTrainingJob#seed}.'''
        result = self._values.get("seed")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobInputDataConfigShuffleConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobInputDataConfigShuffleConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigShuffleConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__1b49ac8c0ef5977989e46a1091bc7eba6418b5d6706eb4e3219bfeb0693d8dce)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobInputDataConfigShuffleConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__43fe15936f502a166374f7e6d05bbe1e4263790d211265b4759bca7a9420b286)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobInputDataConfigShuffleConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigShuffleConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigShuffleConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobInputDataConfigShuffleConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ca98a8638da1b0c0ba4fb5aaeb50ca5790868390499489d23ad11d60dd70f61)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobInputDataConfigShuffleConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobInputDataConfigShuffleConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5acd1aa4e6b7a4cbd37e93958966a279ea7036d33995a300f4eceed3e42cd74d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetSeed")
    def reset_seed(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSeed", []))

    @builtins.property
    @jsii.member(jsii_name="seedInput")
    def seed_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "seedInput"))

    @builtins.property
    @jsii.member(jsii_name="seed")
    def seed(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "seed"))

    @seed.setter
    def seed(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b2a8ae713a78409b76fa88117cdbdd623e1ccde7d8daad5c081ac79e070df8c9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "seed", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigShuffleConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigShuffleConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobInputDataConfigShuffleConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__59e778432e38cf577e1d40e0524f440db5ee33f576979cfa88a6e6cfee38f950)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobMlflowConfig",
    jsii_struct_bases=[],
    name_mapping={
        "mlflow_resource_arn": "mlflowResourceArn",
        "mlflow_experiment_name": "mlflowExperimentName",
        "mlflow_run_name": "mlflowRunName",
    },
)
class SagemakerTrainingJobMlflowConfig:
    def __init__(
        self,
        *,
        mlflow_resource_arn: builtins.str,
        mlflow_experiment_name: typing.Optional[builtins.str] = None,
        mlflow_run_name: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param mlflow_resource_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_resource_arn SagemakerTrainingJob#mlflow_resource_arn}.
        :param mlflow_experiment_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_experiment_name SagemakerTrainingJob#mlflow_experiment_name}.
        :param mlflow_run_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_run_name SagemakerTrainingJob#mlflow_run_name}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6f83afa5e6f4f3e2041fe496ee1b3ce5d03f07bfc4fce23f440a2852f1f50cbb)
            check_type(argname="argument mlflow_resource_arn", value=mlflow_resource_arn, expected_type=type_hints["mlflow_resource_arn"])
            check_type(argname="argument mlflow_experiment_name", value=mlflow_experiment_name, expected_type=type_hints["mlflow_experiment_name"])
            check_type(argname="argument mlflow_run_name", value=mlflow_run_name, expected_type=type_hints["mlflow_run_name"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "mlflow_resource_arn": mlflow_resource_arn,
        }
        if mlflow_experiment_name is not None:
            self._values["mlflow_experiment_name"] = mlflow_experiment_name
        if mlflow_run_name is not None:
            self._values["mlflow_run_name"] = mlflow_run_name

    @builtins.property
    def mlflow_resource_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_resource_arn SagemakerTrainingJob#mlflow_resource_arn}.'''
        result = self._values.get("mlflow_resource_arn")
        assert result is not None, "Required property 'mlflow_resource_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def mlflow_experiment_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_experiment_name SagemakerTrainingJob#mlflow_experiment_name}.'''
        result = self._values.get("mlflow_experiment_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def mlflow_run_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#mlflow_run_name SagemakerTrainingJob#mlflow_run_name}.'''
        result = self._values.get("mlflow_run_name")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobMlflowConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobMlflowConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobMlflowConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__7948c9a6ec59163688ecd5feb28fa7d4deb583545c3a70f6a60cc12a504501a8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobMlflowConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__396d55dcd557b3ea13c13267b7fb28dfd046c83b244363fcd77973df2296f603)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobMlflowConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobMlflowConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobMlflowConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobMlflowConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b77dccf23db2e6e20dedc39895f6daa09d872f9e43115a74553caca67e2f45ef)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobMlflowConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobMlflowConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__844d37c922fca6bc88496da1ef0ead8d0cbddfe50caf8c1aeda0faf412019ff6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMlflowExperimentName")
    def reset_mlflow_experiment_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMlflowExperimentName", []))

    @jsii.member(jsii_name="resetMlflowRunName")
    def reset_mlflow_run_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMlflowRunName", []))

    @builtins.property
    @jsii.member(jsii_name="mlflowExperimentNameInput")
    def mlflow_experiment_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mlflowExperimentNameInput"))

    @builtins.property
    @jsii.member(jsii_name="mlflowResourceArnInput")
    def mlflow_resource_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mlflowResourceArnInput"))

    @builtins.property
    @jsii.member(jsii_name="mlflowRunNameInput")
    def mlflow_run_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mlflowRunNameInput"))

    @builtins.property
    @jsii.member(jsii_name="mlflowExperimentName")
    def mlflow_experiment_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mlflowExperimentName"))

    @mlflow_experiment_name.setter
    def mlflow_experiment_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2f541c25ea3e5d6f3a9a5f730c9d203d50a1ad62bcb9a3e9c630f4d6bdcde1bd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mlflowExperimentName", value)

    @builtins.property
    @jsii.member(jsii_name="mlflowResourceArn")
    def mlflow_resource_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mlflowResourceArn"))

    @mlflow_resource_arn.setter
    def mlflow_resource_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0cdf129047283d994ea589f05fc882b8f3a6ecc9d48287a21c208f1228643fb5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mlflowResourceArn", value)

    @builtins.property
    @jsii.member(jsii_name="mlflowRunName")
    def mlflow_run_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mlflowRunName"))

    @mlflow_run_name.setter
    def mlflow_run_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cf185b7ef8a1f60badd34cbcb5eb6120a07c5d78902dbe6fcfce31d5a0022140)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mlflowRunName", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobMlflowConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobMlflowConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobMlflowConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eed540cce5ec15c803664df930f9fcb20f9d22ae0a43d28b5e0e54f3726da551)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobModelPackageConfig",
    jsii_struct_bases=[],
    name_mapping={
        "model_package_group_arn": "modelPackageGroupArn",
        "source_model_package_arn": "sourceModelPackageArn",
    },
)
class SagemakerTrainingJobModelPackageConfig:
    def __init__(
        self,
        *,
        model_package_group_arn: builtins.str,
        source_model_package_arn: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param model_package_group_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#model_package_group_arn SagemakerTrainingJob#model_package_group_arn}.
        :param source_model_package_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#source_model_package_arn SagemakerTrainingJob#source_model_package_arn}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__09f3b696db0baefd6440a6da3dbc36fb5cee3ee296b3b4630a58d348c1469ff7)
            check_type(argname="argument model_package_group_arn", value=model_package_group_arn, expected_type=type_hints["model_package_group_arn"])
            check_type(argname="argument source_model_package_arn", value=source_model_package_arn, expected_type=type_hints["source_model_package_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "model_package_group_arn": model_package_group_arn,
        }
        if source_model_package_arn is not None:
            self._values["source_model_package_arn"] = source_model_package_arn

    @builtins.property
    def model_package_group_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#model_package_group_arn SagemakerTrainingJob#model_package_group_arn}.'''
        result = self._values.get("model_package_group_arn")
        assert result is not None, "Required property 'model_package_group_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def source_model_package_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#source_model_package_arn SagemakerTrainingJob#source_model_package_arn}.'''
        result = self._values.get("source_model_package_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobModelPackageConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobModelPackageConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobModelPackageConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__72b86424a5da0c73ff0bd76016665c21a36008d566ade308e6f788d153d80bb3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobModelPackageConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__65762127ef83eb746068aaf337bddc03be9be5b70790d750bfb51b111931d827)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobModelPackageConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobModelPackageConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobModelPackageConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobModelPackageConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__74f13f822115164b1ea01eeb6343e72ffaa1b72f45104560e2d80d5c86dfdf40)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobModelPackageConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobModelPackageConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__56b0240b961b9ecdffc706244608f9fd6ac8735fd0ead0e5ba5eac9a15f4c936)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetSourceModelPackageArn")
    def reset_source_model_package_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSourceModelPackageArn", []))

    @builtins.property
    @jsii.member(jsii_name="modelPackageGroupArnInput")
    def model_package_group_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "modelPackageGroupArnInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceModelPackageArnInput")
    def source_model_package_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "sourceModelPackageArnInput"))

    @builtins.property
    @jsii.member(jsii_name="modelPackageGroupArn")
    def model_package_group_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "modelPackageGroupArn"))

    @model_package_group_arn.setter
    def model_package_group_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7d5f8c24af3d62e262c0cc12b2a562e2c25077b88aa497625bf2816300aa1fde)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "modelPackageGroupArn", value)

    @builtins.property
    @jsii.member(jsii_name="sourceModelPackageArn")
    def source_model_package_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sourceModelPackageArn"))

    @source_model_package_arn.setter
    def source_model_package_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4a0210b6383c4e5348f04fc176d00af93d776951cdcda0848f4d679689b3cb71)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sourceModelPackageArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobModelPackageConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobModelPackageConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobModelPackageConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__890aff8a247d7ca58472f3864ff2b3368e4640410970854ea35d389f92d3e386)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobOutputDataConfig",
    jsii_struct_bases=[],
    name_mapping={
        "s3_output_path": "s3OutputPath",
        "compression_type": "compressionType",
        "kms_key_id": "kmsKeyId",
    },
)
class SagemakerTrainingJobOutputDataConfig:
    def __init__(
        self,
        *,
        s3_output_path: builtins.str,
        compression_type: typing.Optional[builtins.str] = None,
        kms_key_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param s3_output_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.
        :param compression_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#compression_type SagemakerTrainingJob#compression_type}.
        :param kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#kms_key_id SagemakerTrainingJob#kms_key_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4c6764ef3889966001e3847f4f11f97291991dacde8b639af22ca750732b01c4)
            check_type(argname="argument s3_output_path", value=s3_output_path, expected_type=type_hints["s3_output_path"])
            check_type(argname="argument compression_type", value=compression_type, expected_type=type_hints["compression_type"])
            check_type(argname="argument kms_key_id", value=kms_key_id, expected_type=type_hints["kms_key_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "s3_output_path": s3_output_path,
        }
        if compression_type is not None:
            self._values["compression_type"] = compression_type
        if kms_key_id is not None:
            self._values["kms_key_id"] = kms_key_id

    @builtins.property
    def s3_output_path(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.'''
        result = self._values.get("s3_output_path")
        assert result is not None, "Required property 's3_output_path' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def compression_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#compression_type SagemakerTrainingJob#compression_type}.'''
        result = self._values.get("compression_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def kms_key_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#kms_key_id SagemakerTrainingJob#kms_key_id}.'''
        result = self._values.get("kms_key_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobOutputDataConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobOutputDataConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobOutputDataConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__91154802a09402fe9b2ba9733821a1a771bba74737c6df74a7cc4c676d5a732b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobOutputDataConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__59469af2e254d0da7257aabdf83a8e237b1efd65baf15142a210ed0f412ddbc3)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobOutputDataConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobOutputDataConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobOutputDataConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobOutputDataConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__04153f5b16b35a4b646b1e2975c1243e39c219bc33651cd0da0086b4a9791ea3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobOutputDataConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobOutputDataConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__853b7c032a594fdda3216e6933b85466ef56e08684f764a8467848d06e5331db)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetCompressionType")
    def reset_compression_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCompressionType", []))

    @jsii.member(jsii_name="resetKmsKeyId")
    def reset_kms_key_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKmsKeyId", []))

    @builtins.property
    @jsii.member(jsii_name="compressionTypeInput")
    def compression_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "compressionTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyIdInput")
    def kms_key_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="s3OutputPathInput")
    def s3_output_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3OutputPathInput"))

    @builtins.property
    @jsii.member(jsii_name="compressionType")
    def compression_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "compressionType"))

    @compression_type.setter
    def compression_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__979200c56fb03fd5823dc378bb2113c54e0a8d606b6120ca74103169268f9ca2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "compressionType", value)

    @builtins.property
    @jsii.member(jsii_name="kmsKeyId")
    def kms_key_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyId"))

    @kms_key_id.setter
    def kms_key_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__de2520a51e8542599ccc8c776d59f39f16de3687c9059cbdc980e62a69d73d1e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyId", value)

    @builtins.property
    @jsii.member(jsii_name="s3OutputPath")
    def s3_output_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3OutputPath"))

    @s3_output_path.setter
    def s3_output_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5cd1945f2e368867e4c5267b57c5532c28d8e5dbda50d189954a1440ef3d2433)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3OutputPath", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobOutputDataConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobOutputDataConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobOutputDataConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__954113b65cb79c50f03005778d7c5c18922860579ff566f9cd2e7c6dcef380dd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobProfilerConfig",
    jsii_struct_bases=[],
    name_mapping={
        "disable_profiler": "disableProfiler",
        "profiling_interval_in_milliseconds": "profilingIntervalInMilliseconds",
        "profiling_parameters": "profilingParameters",
        "s3_output_path": "s3OutputPath",
    },
)
class SagemakerTrainingJobProfilerConfig:
    def __init__(
        self,
        *,
        disable_profiler: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        profiling_interval_in_milliseconds: typing.Optional[jsii.Number] = None,
        profiling_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        s3_output_path: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param disable_profiler: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#disable_profiler SagemakerTrainingJob#disable_profiler}.
        :param profiling_interval_in_milliseconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiling_interval_in_milliseconds SagemakerTrainingJob#profiling_interval_in_milliseconds}.
        :param profiling_parameters: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiling_parameters SagemakerTrainingJob#profiling_parameters}.
        :param s3_output_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11938b36b9285ab56b5b2c9e7cad29310ac46d5ccaf5b8acde196353ea02691c)
            check_type(argname="argument disable_profiler", value=disable_profiler, expected_type=type_hints["disable_profiler"])
            check_type(argname="argument profiling_interval_in_milliseconds", value=profiling_interval_in_milliseconds, expected_type=type_hints["profiling_interval_in_milliseconds"])
            check_type(argname="argument profiling_parameters", value=profiling_parameters, expected_type=type_hints["profiling_parameters"])
            check_type(argname="argument s3_output_path", value=s3_output_path, expected_type=type_hints["s3_output_path"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if disable_profiler is not None:
            self._values["disable_profiler"] = disable_profiler
        if profiling_interval_in_milliseconds is not None:
            self._values["profiling_interval_in_milliseconds"] = profiling_interval_in_milliseconds
        if profiling_parameters is not None:
            self._values["profiling_parameters"] = profiling_parameters
        if s3_output_path is not None:
            self._values["s3_output_path"] = s3_output_path

    @builtins.property
    def disable_profiler(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#disable_profiler SagemakerTrainingJob#disable_profiler}.'''
        result = self._values.get("disable_profiler")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def profiling_interval_in_milliseconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiling_interval_in_milliseconds SagemakerTrainingJob#profiling_interval_in_milliseconds}.'''
        result = self._values.get("profiling_interval_in_milliseconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def profiling_parameters(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#profiling_parameters SagemakerTrainingJob#profiling_parameters}.'''
        result = self._values.get("profiling_parameters")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def s3_output_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.'''
        result = self._values.get("s3_output_path")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobProfilerConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobProfilerConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobProfilerConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__9b4dfa647fc07c0fee15351ea3f7616550918e98b75b82d2a43a759bbad72340)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobProfilerConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__abb27834a82a0fc5da483e6bd1d60bb65e7b7adfddbb3ccf84a018bc8665815a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobProfilerConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e908519400f6a6375a60614e27b3606fc58528c5ec949992b9ab421a42dd4956)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobProfilerConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobProfilerConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__241780cd455d57c4bdd0c0c7a68ac9dbd1d280eafbc07f656799e32504e7ee5f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetDisableProfiler")
    def reset_disable_profiler(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDisableProfiler", []))

    @jsii.member(jsii_name="resetProfilingIntervalInMilliseconds")
    def reset_profiling_interval_in_milliseconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetProfilingIntervalInMilliseconds", []))

    @jsii.member(jsii_name="resetProfilingParameters")
    def reset_profiling_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetProfilingParameters", []))

    @jsii.member(jsii_name="resetS3OutputPath")
    def reset_s3_output_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3OutputPath", []))

    @builtins.property
    @jsii.member(jsii_name="disableProfilerInput")
    def disable_profiler_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "disableProfilerInput"))

    @builtins.property
    @jsii.member(jsii_name="profilingIntervalInMillisecondsInput")
    def profiling_interval_in_milliseconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "profilingIntervalInMillisecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="profilingParametersInput")
    def profiling_parameters_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "profilingParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="s3OutputPathInput")
    def s3_output_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3OutputPathInput"))

    @builtins.property
    @jsii.member(jsii_name="disableProfiler")
    def disable_profiler(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "disableProfiler"))

    @disable_profiler.setter
    def disable_profiler(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bba746489e5446213e4428ad7a6d7bedb1b424d974cd85925c1e736d757a8f90)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "disableProfiler", value)

    @builtins.property
    @jsii.member(jsii_name="profilingIntervalInMilliseconds")
    def profiling_interval_in_milliseconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "profilingIntervalInMilliseconds"))

    @profiling_interval_in_milliseconds.setter
    def profiling_interval_in_milliseconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__addebac73f45762e6193717af0803a311ff3bc0dd1cc75aaa7bd64989a534a02)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "profilingIntervalInMilliseconds", value)

    @builtins.property
    @jsii.member(jsii_name="profilingParameters")
    def profiling_parameters(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "profilingParameters"))

    @profiling_parameters.setter
    def profiling_parameters(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__faa02abf20fc563bb99e5ed38ece4beb775d24b8b4d4b6b5e9e7f42d04cdce97)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "profilingParameters", value)

    @builtins.property
    @jsii.member(jsii_name="s3OutputPath")
    def s3_output_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3OutputPath"))

    @s3_output_path.setter
    def s3_output_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b34b71550e0cc2d636613904c543e4cd6df391375144405a559ec9dfa41d163b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3OutputPath", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobProfilerConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobProfilerConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobProfilerConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__264a3d48c1604a38297df6dff31afd95e723f253efc316ba53f2c4f907069846)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobProfilerRuleConfigurations",
    jsii_struct_bases=[],
    name_mapping={
        "rule_configuration_name": "ruleConfigurationName",
        "rule_evaluator_image": "ruleEvaluatorImage",
        "instance_type": "instanceType",
        "local_path": "localPath",
        "rule_parameters": "ruleParameters",
        "s3_output_path": "s3OutputPath",
        "volume_size_in_gb": "volumeSizeInGb",
    },
)
class SagemakerTrainingJobProfilerRuleConfigurations:
    def __init__(
        self,
        *,
        rule_configuration_name: builtins.str,
        rule_evaluator_image: builtins.str,
        instance_type: typing.Optional[builtins.str] = None,
        local_path: typing.Optional[builtins.str] = None,
        rule_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        s3_output_path: typing.Optional[builtins.str] = None,
        volume_size_in_gb: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param rule_configuration_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_configuration_name SagemakerTrainingJob#rule_configuration_name}.
        :param rule_evaluator_image: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_evaluator_image SagemakerTrainingJob#rule_evaluator_image}.
        :param instance_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.
        :param local_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.
        :param rule_parameters: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_parameters SagemakerTrainingJob#rule_parameters}.
        :param s3_output_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.
        :param volume_size_in_gb: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_size_in_gb SagemakerTrainingJob#volume_size_in_gb}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f637aac53ed3ef2e9a3a9ae47be15bd5856704ceeadb5abaf522515a6423b273)
            check_type(argname="argument rule_configuration_name", value=rule_configuration_name, expected_type=type_hints["rule_configuration_name"])
            check_type(argname="argument rule_evaluator_image", value=rule_evaluator_image, expected_type=type_hints["rule_evaluator_image"])
            check_type(argname="argument instance_type", value=instance_type, expected_type=type_hints["instance_type"])
            check_type(argname="argument local_path", value=local_path, expected_type=type_hints["local_path"])
            check_type(argname="argument rule_parameters", value=rule_parameters, expected_type=type_hints["rule_parameters"])
            check_type(argname="argument s3_output_path", value=s3_output_path, expected_type=type_hints["s3_output_path"])
            check_type(argname="argument volume_size_in_gb", value=volume_size_in_gb, expected_type=type_hints["volume_size_in_gb"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "rule_configuration_name": rule_configuration_name,
            "rule_evaluator_image": rule_evaluator_image,
        }
        if instance_type is not None:
            self._values["instance_type"] = instance_type
        if local_path is not None:
            self._values["local_path"] = local_path
        if rule_parameters is not None:
            self._values["rule_parameters"] = rule_parameters
        if s3_output_path is not None:
            self._values["s3_output_path"] = s3_output_path
        if volume_size_in_gb is not None:
            self._values["volume_size_in_gb"] = volume_size_in_gb

    @builtins.property
    def rule_configuration_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_configuration_name SagemakerTrainingJob#rule_configuration_name}.'''
        result = self._values.get("rule_configuration_name")
        assert result is not None, "Required property 'rule_configuration_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def rule_evaluator_image(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_evaluator_image SagemakerTrainingJob#rule_evaluator_image}.'''
        result = self._values.get("rule_evaluator_image")
        assert result is not None, "Required property 'rule_evaluator_image' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def instance_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.'''
        result = self._values.get("instance_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def local_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.'''
        result = self._values.get("local_path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def rule_parameters(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#rule_parameters SagemakerTrainingJob#rule_parameters}.'''
        result = self._values.get("rule_parameters")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def s3_output_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.'''
        result = self._values.get("s3_output_path")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def volume_size_in_gb(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_size_in_gb SagemakerTrainingJob#volume_size_in_gb}.'''
        result = self._values.get("volume_size_in_gb")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobProfilerRuleConfigurations(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobProfilerRuleConfigurationsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobProfilerRuleConfigurationsList",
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
            type_hints = cached_type_hints(_typecheckingstub__daecc4957449aab3b7615040461c5a298a4c1fac7901fb0cf7b00b6c2f649553)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobProfilerRuleConfigurationsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2d46efc25f60db2e00eab94ccdb8179df6eb7e56b8aeee220af31fe0f4657dc)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobProfilerRuleConfigurationsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerRuleConfigurations"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerRuleConfigurations"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobProfilerRuleConfigurations"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d96600e3b57783e7cc610cd5ec9d8a2aec319beaa1289da4c21a6aae9c11222)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobProfilerRuleConfigurationsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobProfilerRuleConfigurationsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__af798d105d1818306061d92611fe112c7819fa3d6479d793103d296f65b35961)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetInstanceType")
    def reset_instance_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceType", []))

    @jsii.member(jsii_name="resetLocalPath")
    def reset_local_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLocalPath", []))

    @jsii.member(jsii_name="resetRuleParameters")
    def reset_rule_parameters(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRuleParameters", []))

    @jsii.member(jsii_name="resetS3OutputPath")
    def reset_s3_output_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3OutputPath", []))

    @jsii.member(jsii_name="resetVolumeSizeInGb")
    def reset_volume_size_in_gb(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVolumeSizeInGb", []))

    @builtins.property
    @jsii.member(jsii_name="instanceTypeInput")
    def instance_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "instanceTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="localPathInput")
    def local_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "localPathInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleConfigurationNameInput")
    def rule_configuration_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ruleConfigurationNameInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleEvaluatorImageInput")
    def rule_evaluator_image_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ruleEvaluatorImageInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleParametersInput")
    def rule_parameters_input(
        self,
    ) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "ruleParametersInput"))

    @builtins.property
    @jsii.member(jsii_name="s3OutputPathInput")
    def s3_output_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3OutputPathInput"))

    @builtins.property
    @jsii.member(jsii_name="volumeSizeInGbInput")
    def volume_size_in_gb_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "volumeSizeInGbInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceType")
    def instance_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceType"))

    @instance_type.setter
    def instance_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c8bd0f1b3e2eaaee3858fe27ecbf3f09637699d80d579192d80de2f302158ba7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceType", value)

    @builtins.property
    @jsii.member(jsii_name="localPath")
    def local_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "localPath"))

    @local_path.setter
    def local_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1a5dc5ad0450d221721d1e5da554b5c62e71fc2eea7baef134459af192e2a9d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "localPath", value)

    @builtins.property
    @jsii.member(jsii_name="ruleConfigurationName")
    def rule_configuration_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ruleConfigurationName"))

    @rule_configuration_name.setter
    def rule_configuration_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6862ed6bc2d204623c97c8fce07873a1eb2579564b9cf7676ec16eeee6386471)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ruleConfigurationName", value)

    @builtins.property
    @jsii.member(jsii_name="ruleEvaluatorImage")
    def rule_evaluator_image(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ruleEvaluatorImage"))

    @rule_evaluator_image.setter
    def rule_evaluator_image(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2571f53d14eec6656df139c5a19be393050aa56c0aa3ea2e17c396cedeb8d224)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ruleEvaluatorImage", value)

    @builtins.property
    @jsii.member(jsii_name="ruleParameters")
    def rule_parameters(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "ruleParameters"))

    @rule_parameters.setter
    def rule_parameters(
        self,
        value: typing.Mapping[builtins.str, builtins.str],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8b034406caf4b3377785630a0525ed1683ace8d80e9b304c74c8b739ee87be43)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ruleParameters", value)

    @builtins.property
    @jsii.member(jsii_name="s3OutputPath")
    def s3_output_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3OutputPath"))

    @s3_output_path.setter
    def s3_output_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a70708d6ef7941e6fd6c197e187eeac07aa5815f1682c47dfa56dcb89f706967)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3OutputPath", value)

    @builtins.property
    @jsii.member(jsii_name="volumeSizeInGb")
    def volume_size_in_gb(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "volumeSizeInGb"))

    @volume_size_in_gb.setter
    def volume_size_in_gb(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__edb0511789ac4010c5be810c37708e79906d4cc2db8a8fae688489fe22a9363d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "volumeSizeInGb", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobProfilerRuleConfigurations"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobProfilerRuleConfigurations"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobProfilerRuleConfigurations"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93d248e042fb7d9317409ea705bc110c240be8006ff43e41639eb62b31755210)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobRemoteDebugConfig",
    jsii_struct_bases=[],
    name_mapping={"enable_remote_debug": "enableRemoteDebug"},
)
class SagemakerTrainingJobRemoteDebugConfig:
    def __init__(
        self,
        *,
        enable_remote_debug: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param enable_remote_debug: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_remote_debug SagemakerTrainingJob#enable_remote_debug}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1fdec2c1b3b90176258c6156d51e2cf8acdc8311dff1070f070e4e5c4ad35aba)
            check_type(argname="argument enable_remote_debug", value=enable_remote_debug, expected_type=type_hints["enable_remote_debug"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if enable_remote_debug is not None:
            self._values["enable_remote_debug"] = enable_remote_debug

    @builtins.property
    def enable_remote_debug(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_remote_debug SagemakerTrainingJob#enable_remote_debug}.'''
        result = self._values.get("enable_remote_debug")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobRemoteDebugConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobRemoteDebugConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobRemoteDebugConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__f954d8ef83004d3cca39eca2bb6d35f6c6a2061f756cbfb6f5c6c9eb4670eadb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobRemoteDebugConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83027e1abd3711f5cffceefcd74346d247087f4109d5566c7d1e3d80964c8089)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobRemoteDebugConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRemoteDebugConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRemoteDebugConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRemoteDebugConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__da643451f3f38d7111ee7d235f178886d759b497ca7e36abaf5da1a9e54be1c4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobRemoteDebugConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobRemoteDebugConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5487fd51d09a17aac48f565f2103546a31abc80f246e0ad4940f2926acc21c4f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetEnableRemoteDebug")
    def reset_enable_remote_debug(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableRemoteDebug", []))

    @builtins.property
    @jsii.member(jsii_name="enableRemoteDebugInput")
    def enable_remote_debug_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableRemoteDebugInput"))

    @builtins.property
    @jsii.member(jsii_name="enableRemoteDebug")
    def enable_remote_debug(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableRemoteDebug"))

    @enable_remote_debug.setter
    def enable_remote_debug(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__527d4a0ac306de84df3cd284714d27e62cec5a18e994c6e0835f190cb86249ed)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableRemoteDebug", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobRemoteDebugConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobRemoteDebugConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobRemoteDebugConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__64f51f1777eff79801860bddd7726420e72a8009453dbb6cd3bb858eb324f2a1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfig",
    jsii_struct_bases=[],
    name_mapping={
        "instance_count": "instanceCount",
        "instance_groups": "instanceGroups",
        "instance_placement_config": "instancePlacementConfig",
        "instance_type": "instanceType",
        "keep_alive_period_in_seconds": "keepAlivePeriodInSeconds",
        "training_plan_arn": "trainingPlanArn",
        "volume_kms_key_id": "volumeKmsKeyId",
        "volume_size_in_gb": "volumeSizeInGb",
    },
)
class SagemakerTrainingJobResourceConfig:
    def __init__(
        self,
        *,
        instance_count: typing.Optional[jsii.Number] = None,
        instance_groups: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfigInstanceGroups", typing.Dict[builtins.str, typing.Any]]]]] = None,
        instance_placement_config: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfigInstancePlacementConfig", typing.Dict[builtins.str, typing.Any]]]]] = None,
        instance_type: typing.Optional[builtins.str] = None,
        keep_alive_period_in_seconds: typing.Optional[jsii.Number] = None,
        training_plan_arn: typing.Optional[builtins.str] = None,
        volume_kms_key_id: typing.Optional[builtins.str] = None,
        volume_size_in_gb: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param instance_count: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_count SagemakerTrainingJob#instance_count}.
        :param instance_groups: instance_groups block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_groups SagemakerTrainingJob#instance_groups}
        :param instance_placement_config: instance_placement_config block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_placement_config SagemakerTrainingJob#instance_placement_config}
        :param instance_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.
        :param keep_alive_period_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#keep_alive_period_in_seconds SagemakerTrainingJob#keep_alive_period_in_seconds}.
        :param training_plan_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_plan_arn SagemakerTrainingJob#training_plan_arn}.
        :param volume_kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_kms_key_id SagemakerTrainingJob#volume_kms_key_id}.
        :param volume_size_in_gb: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_size_in_gb SagemakerTrainingJob#volume_size_in_gb}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__50afc255d7603d70b95b84dc92fb6267f95f2c27ed53f919ac64e88cad8d8c0a)
            check_type(argname="argument instance_count", value=instance_count, expected_type=type_hints["instance_count"])
            check_type(argname="argument instance_groups", value=instance_groups, expected_type=type_hints["instance_groups"])
            check_type(argname="argument instance_placement_config", value=instance_placement_config, expected_type=type_hints["instance_placement_config"])
            check_type(argname="argument instance_type", value=instance_type, expected_type=type_hints["instance_type"])
            check_type(argname="argument keep_alive_period_in_seconds", value=keep_alive_period_in_seconds, expected_type=type_hints["keep_alive_period_in_seconds"])
            check_type(argname="argument training_plan_arn", value=training_plan_arn, expected_type=type_hints["training_plan_arn"])
            check_type(argname="argument volume_kms_key_id", value=volume_kms_key_id, expected_type=type_hints["volume_kms_key_id"])
            check_type(argname="argument volume_size_in_gb", value=volume_size_in_gb, expected_type=type_hints["volume_size_in_gb"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if instance_count is not None:
            self._values["instance_count"] = instance_count
        if instance_groups is not None:
            self._values["instance_groups"] = instance_groups
        if instance_placement_config is not None:
            self._values["instance_placement_config"] = instance_placement_config
        if instance_type is not None:
            self._values["instance_type"] = instance_type
        if keep_alive_period_in_seconds is not None:
            self._values["keep_alive_period_in_seconds"] = keep_alive_period_in_seconds
        if training_plan_arn is not None:
            self._values["training_plan_arn"] = training_plan_arn
        if volume_kms_key_id is not None:
            self._values["volume_kms_key_id"] = volume_kms_key_id
        if volume_size_in_gb is not None:
            self._values["volume_size_in_gb"] = volume_size_in_gb

    @builtins.property
    def instance_count(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_count SagemakerTrainingJob#instance_count}.'''
        result = self._values.get("instance_count")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def instance_groups(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstanceGroups"]]]:
        '''instance_groups block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_groups SagemakerTrainingJob#instance_groups}
        '''
        result = self._values.get("instance_groups")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstanceGroups"]]], result)

    @builtins.property
    def instance_placement_config(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]]:
        '''instance_placement_config block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_placement_config SagemakerTrainingJob#instance_placement_config}
        '''
        result = self._values.get("instance_placement_config")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]], result)

    @builtins.property
    def instance_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.'''
        result = self._values.get("instance_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def keep_alive_period_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#keep_alive_period_in_seconds SagemakerTrainingJob#keep_alive_period_in_seconds}.'''
        result = self._values.get("keep_alive_period_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def training_plan_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#training_plan_arn SagemakerTrainingJob#training_plan_arn}.'''
        result = self._values.get("training_plan_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def volume_kms_key_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_kms_key_id SagemakerTrainingJob#volume_kms_key_id}.'''
        result = self._values.get("volume_kms_key_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def volume_size_in_gb(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#volume_size_in_gb SagemakerTrainingJob#volume_size_in_gb}.'''
        result = self._values.get("volume_size_in_gb")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobResourceConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstanceGroups",
    jsii_struct_bases=[],
    name_mapping={
        "instance_count": "instanceCount",
        "instance_group_name": "instanceGroupName",
        "instance_type": "instanceType",
    },
)
class SagemakerTrainingJobResourceConfigInstanceGroups:
    def __init__(
        self,
        *,
        instance_count: typing.Optional[jsii.Number] = None,
        instance_group_name: typing.Optional[builtins.str] = None,
        instance_type: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param instance_count: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_count SagemakerTrainingJob#instance_count}.
        :param instance_group_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_group_name SagemakerTrainingJob#instance_group_name}.
        :param instance_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f12aa4f58dbd845e20e6227c2d93c610f9c761ad802c86e0f7451c94fe1e844)
            check_type(argname="argument instance_count", value=instance_count, expected_type=type_hints["instance_count"])
            check_type(argname="argument instance_group_name", value=instance_group_name, expected_type=type_hints["instance_group_name"])
            check_type(argname="argument instance_type", value=instance_type, expected_type=type_hints["instance_type"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if instance_count is not None:
            self._values["instance_count"] = instance_count
        if instance_group_name is not None:
            self._values["instance_group_name"] = instance_group_name
        if instance_type is not None:
            self._values["instance_type"] = instance_type

    @builtins.property
    def instance_count(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_count SagemakerTrainingJob#instance_count}.'''
        result = self._values.get("instance_count")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def instance_group_name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_group_name SagemakerTrainingJob#instance_group_name}.'''
        result = self._values.get("instance_group_name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def instance_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_type SagemakerTrainingJob#instance_type}.'''
        result = self._values.get("instance_type")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobResourceConfigInstanceGroups(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobResourceConfigInstanceGroupsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstanceGroupsList",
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
            type_hints = cached_type_hints(_typecheckingstub__ee7563652c46881f8736ea58e2740dc9bf2038a2dbacc12bf0cfd3c83fb0c598)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobResourceConfigInstanceGroupsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8766f9a62828a879aa4ae9f5a23bd1f8338ecbb991861d3a1635a514b0942278)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobResourceConfigInstanceGroupsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstanceGroups"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstanceGroups"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstanceGroups"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00b1a693352692c83a45bbfa1c9df820b435bbf189b417c49f614444b816f733)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobResourceConfigInstanceGroupsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstanceGroupsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e88cb4a59c2d96711e120d79927ebb3e118e1d89348b9081890aa002d6dafd94)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetInstanceCount")
    def reset_instance_count(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceCount", []))

    @jsii.member(jsii_name="resetInstanceGroupName")
    def reset_instance_group_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceGroupName", []))

    @jsii.member(jsii_name="resetInstanceType")
    def reset_instance_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceType", []))

    @builtins.property
    @jsii.member(jsii_name="instanceCountInput")
    def instance_count_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "instanceCountInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceGroupNameInput")
    def instance_group_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "instanceGroupNameInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceTypeInput")
    def instance_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "instanceTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceCount")
    def instance_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "instanceCount"))

    @instance_count.setter
    def instance_count(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fb5e711f9d8ad244b05b608865934d4d645e845564ffbebb2317e03d619ab445)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceCount", value)

    @builtins.property
    @jsii.member(jsii_name="instanceGroupName")
    def instance_group_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceGroupName"))

    @instance_group_name.setter
    def instance_group_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7da196768e2834c13eca735c62313e1e3460d65971a4bc5fbb690772d3277c93)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceGroupName", value)

    @builtins.property
    @jsii.member(jsii_name="instanceType")
    def instance_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceType"))

    @instance_type.setter
    def instance_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__deb7de794f25c50afba55131a745466b3807e52ce3165dbd3798ccd5386d9178)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceType", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstanceGroups"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstanceGroups"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstanceGroups"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2a1efa03d90a8d243e8223414d226520f0af8429e91b09acd844bd91679cbb39)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstancePlacementConfig",
    jsii_struct_bases=[],
    name_mapping={
        "enable_multiple_jobs": "enableMultipleJobs",
        "placement_specifications": "placementSpecifications",
    },
)
class SagemakerTrainingJobResourceConfigInstancePlacementConfig:
    def __init__(
        self,
        *,
        enable_multiple_jobs: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        placement_specifications: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param enable_multiple_jobs: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_multiple_jobs SagemakerTrainingJob#enable_multiple_jobs}.
        :param placement_specifications: placement_specifications block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#placement_specifications SagemakerTrainingJob#placement_specifications}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__526059d872124a2a390ca8b3b6b10bd2c027465cef4b9bca963fb4d6309d7039)
            check_type(argname="argument enable_multiple_jobs", value=enable_multiple_jobs, expected_type=type_hints["enable_multiple_jobs"])
            check_type(argname="argument placement_specifications", value=placement_specifications, expected_type=type_hints["placement_specifications"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if enable_multiple_jobs is not None:
            self._values["enable_multiple_jobs"] = enable_multiple_jobs
        if placement_specifications is not None:
            self._values["placement_specifications"] = placement_specifications

    @builtins.property
    def enable_multiple_jobs(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_multiple_jobs SagemakerTrainingJob#enable_multiple_jobs}.'''
        result = self._values.get("enable_multiple_jobs")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def placement_specifications(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]]:
        '''placement_specifications block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#placement_specifications SagemakerTrainingJob#placement_specifications}
        '''
        result = self._values.get("placement_specifications")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobResourceConfigInstancePlacementConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobResourceConfigInstancePlacementConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstancePlacementConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__922bd1825f39ca5c3caeef2402d30faf0b6f92c17ccc50873763f246d962a559)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobResourceConfigInstancePlacementConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f60a7e90b608d996309d60849a0e57a3ffdc9d3237d38936a259a146e9cd66a5)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobResourceConfigInstancePlacementConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8bdef4fc6e181a64c0d5fc93f91310053d481bc4ab048968577f077f733ad9b5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobResourceConfigInstancePlacementConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstancePlacementConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__762753d9f5cac53f1e7978f6ae4159c417ccc69a6cc0c7cf56117e92ec0bfee4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putPlacementSpecifications")
    def put_placement_specifications(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d74596a1b04d1566a750880054f7991735ae2cac49de599e170a46b56d142ea4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPlacementSpecifications", [value]))

    @jsii.member(jsii_name="resetEnableMultipleJobs")
    def reset_enable_multiple_jobs(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableMultipleJobs", []))

    @jsii.member(jsii_name="resetPlacementSpecifications")
    def reset_placement_specifications(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPlacementSpecifications", []))

    @builtins.property
    @jsii.member(jsii_name="placementSpecifications")
    def placement_specifications(
        self,
    ) -> "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsList":
        return typing.cast("SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsList", jsii.get(self, "placementSpecifications"))

    @builtins.property
    @jsii.member(jsii_name="enableMultipleJobsInput")
    def enable_multiple_jobs_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableMultipleJobsInput"))

    @builtins.property
    @jsii.member(jsii_name="placementSpecificationsInput")
    def placement_specifications_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]], jsii.get(self, "placementSpecificationsInput"))

    @builtins.property
    @jsii.member(jsii_name="enableMultipleJobs")
    def enable_multiple_jobs(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableMultipleJobs"))

    @enable_multiple_jobs.setter
    def enable_multiple_jobs(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f0a8988b933d4b8344358970eed42302cfce1012555146f308d4aafc00949cf9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableMultipleJobs", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstancePlacementConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstancePlacementConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cc13b0e0f8a3af567facc886c0fa41cc43fbaee151eb4f93db74f3e5d0e59ed3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications",
    jsii_struct_bases=[],
    name_mapping={
        "instance_count": "instanceCount",
        "ultra_server_id": "ultraServerId",
    },
)
class SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications:
    def __init__(
        self,
        *,
        instance_count: typing.Optional[jsii.Number] = None,
        ultra_server_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param instance_count: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_count SagemakerTrainingJob#instance_count}.
        :param ultra_server_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#ultra_server_id SagemakerTrainingJob#ultra_server_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5ef3d7bb94868fa3728bd8b748bf0fe9d1dcb163ebc5a0a439ace98e698378b5)
            check_type(argname="argument instance_count", value=instance_count, expected_type=type_hints["instance_count"])
            check_type(argname="argument ultra_server_id", value=ultra_server_id, expected_type=type_hints["ultra_server_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if instance_count is not None:
            self._values["instance_count"] = instance_count
        if ultra_server_id is not None:
            self._values["ultra_server_id"] = ultra_server_id

    @builtins.property
    def instance_count(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#instance_count SagemakerTrainingJob#instance_count}.'''
        result = self._values.get("instance_count")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def ultra_server_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#ultra_server_id SagemakerTrainingJob#ultra_server_id}.'''
        result = self._values.get("ultra_server_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsList",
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
            type_hints = cached_type_hints(_typecheckingstub__ab59e76be30944705710d2b949ee56aab6c846ca4e296992f3e7f810c7eaff08)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__73929dfd48e7d17c1ee17e34b5309b67c2dc406828a2b40aaeabfce9c8047d0c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d3d04a5626e43e60881a68d742fd557a62d4680d4dc4e210b5e94610adae63eb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f82d0bd314961e5ba82f1d12bf3c9f9cf9303d978f32c49788abb5cca21a2db2)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetInstanceCount")
    def reset_instance_count(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceCount", []))

    @jsii.member(jsii_name="resetUltraServerId")
    def reset_ultra_server_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUltraServerId", []))

    @builtins.property
    @jsii.member(jsii_name="instanceCountInput")
    def instance_count_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "instanceCountInput"))

    @builtins.property
    @jsii.member(jsii_name="ultraServerIdInput")
    def ultra_server_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ultraServerIdInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceCount")
    def instance_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "instanceCount"))

    @instance_count.setter
    def instance_count(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bb144ea01f99e688fe1a26c7e45780f9c834bf3ad9bd5e941d87717cca9b6c09)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceCount", value)

    @builtins.property
    @jsii.member(jsii_name="ultraServerId")
    def ultra_server_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ultraServerId"))

    @ultra_server_id.setter
    def ultra_server_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6d7bf44a48d5b2cea10380d43570eec68a0214618786c819c05d75a1331d6faf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ultraServerId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cf052edfb162a1252ebd14bc8d5f59b2bff1f5132630bb3ce0f47f9d71b1e790)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobResourceConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__6f41536d9900f19837aec4f4fb9cfbbcecca15ec3c56a3d28c6cda5c496f11d3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobResourceConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d2c2bde499e2d06d0982c3aed028faae4b11ea95e880a599a8b643c7224af211)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobResourceConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__919053ec3147be85f9c41ce6975591c482ef8050957bdc8e0c053919bb86835f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobResourceConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobResourceConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4715cf174d7c5a0a1d68ce12268c1f53af3f8060d2398010dcb8d98a2cf689b5)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putInstanceGroups")
    def put_instance_groups(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfigInstanceGroups", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6d69ed93032a7d4b3ce2aee1433dfac22b662ab811ccbe3734639c8008ae4b6f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putInstanceGroups", [value]))

    @jsii.member(jsii_name="putInstancePlacementConfig")
    def put_instance_placement_config(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["SagemakerTrainingJobResourceConfigInstancePlacementConfig", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9cc1cd8e25ddafad6ac5347162b16e88c73962d258197be33c99391740bf6070)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putInstancePlacementConfig", [value]))

    @jsii.member(jsii_name="resetInstanceCount")
    def reset_instance_count(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceCount", []))

    @jsii.member(jsii_name="resetInstanceGroups")
    def reset_instance_groups(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceGroups", []))

    @jsii.member(jsii_name="resetInstancePlacementConfig")
    def reset_instance_placement_config(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstancePlacementConfig", []))

    @jsii.member(jsii_name="resetInstanceType")
    def reset_instance_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInstanceType", []))

    @jsii.member(jsii_name="resetKeepAlivePeriodInSeconds")
    def reset_keep_alive_period_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKeepAlivePeriodInSeconds", []))

    @jsii.member(jsii_name="resetTrainingPlanArn")
    def reset_training_plan_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrainingPlanArn", []))

    @jsii.member(jsii_name="resetVolumeKmsKeyId")
    def reset_volume_kms_key_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVolumeKmsKeyId", []))

    @jsii.member(jsii_name="resetVolumeSizeInGb")
    def reset_volume_size_in_gb(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVolumeSizeInGb", []))

    @builtins.property
    @jsii.member(jsii_name="instanceGroups")
    def instance_groups(self) -> "SagemakerTrainingJobResourceConfigInstanceGroupsList":
        return typing.cast("SagemakerTrainingJobResourceConfigInstanceGroupsList", jsii.get(self, "instanceGroups"))

    @builtins.property
    @jsii.member(jsii_name="instancePlacementConfig")
    def instance_placement_config(
        self,
    ) -> "SagemakerTrainingJobResourceConfigInstancePlacementConfigList":
        return typing.cast("SagemakerTrainingJobResourceConfigInstancePlacementConfigList", jsii.get(self, "instancePlacementConfig"))

    @builtins.property
    @jsii.member(jsii_name="instanceCountInput")
    def instance_count_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "instanceCountInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceGroupsInput")
    def instance_groups_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstanceGroups"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstanceGroups"]]], jsii.get(self, "instanceGroupsInput"))

    @builtins.property
    @jsii.member(jsii_name="instancePlacementConfigInput")
    def instance_placement_config_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobResourceConfigInstancePlacementConfig"]]], jsii.get(self, "instancePlacementConfigInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceTypeInput")
    def instance_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "instanceTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="keepAlivePeriodInSecondsInput")
    def keep_alive_period_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "keepAlivePeriodInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="trainingPlanArnInput")
    def training_plan_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trainingPlanArnInput"))

    @builtins.property
    @jsii.member(jsii_name="volumeKmsKeyIdInput")
    def volume_kms_key_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "volumeKmsKeyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="volumeSizeInGbInput")
    def volume_size_in_gb_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "volumeSizeInGbInput"))

    @builtins.property
    @jsii.member(jsii_name="instanceCount")
    def instance_count(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "instanceCount"))

    @instance_count.setter
    def instance_count(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b72a1107fdf04a6b3b7a9d0849e6a94dd539982ff6fcd19f1ce1de307a1cebf9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceCount", value)

    @builtins.property
    @jsii.member(jsii_name="instanceType")
    def instance_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "instanceType"))

    @instance_type.setter
    def instance_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__84446fd4ca64ef70711d55038c466e86225a0c71f07199592305a9a09dd06236)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "instanceType", value)

    @builtins.property
    @jsii.member(jsii_name="keepAlivePeriodInSeconds")
    def keep_alive_period_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "keepAlivePeriodInSeconds"))

    @keep_alive_period_in_seconds.setter
    def keep_alive_period_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1c49171d3e9b38135f907dc7d9546aa8bdddba68afa803cc3b17238ee78b8282)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "keepAlivePeriodInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="trainingPlanArn")
    def training_plan_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trainingPlanArn"))

    @training_plan_arn.setter
    def training_plan_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__eb03921cb99042b8bc1c5991095e3c48820388abd034d770d160b7c60fff0431)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trainingPlanArn", value)

    @builtins.property
    @jsii.member(jsii_name="volumeKmsKeyId")
    def volume_kms_key_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "volumeKmsKeyId"))

    @volume_kms_key_id.setter
    def volume_kms_key_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ca5293f5b72b9cdc28b5a04018874ec18c01c47934f23984b7258f2da3fe74a6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "volumeKmsKeyId", value)

    @builtins.property
    @jsii.member(jsii_name="volumeSizeInGb")
    def volume_size_in_gb(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "volumeSizeInGb"))

    @volume_size_in_gb.setter
    def volume_size_in_gb(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dbcb254eae4df8fc293f7806866c79152019c42a5ec623661c84a5de3915c9bf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "volumeSizeInGb", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobResourceConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__14f34697404047aa7a01647fca1da967894f0f0843baa4d294f503fd7236be95)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobRetryStrategy",
    jsii_struct_bases=[],
    name_mapping={"maximum_retry_attempts": "maximumRetryAttempts"},
)
class SagemakerTrainingJobRetryStrategy:
    def __init__(self, *, maximum_retry_attempts: jsii.Number) -> None:
        '''
        :param maximum_retry_attempts: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#maximum_retry_attempts SagemakerTrainingJob#maximum_retry_attempts}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f7791829756a2bfeaf3ba53dbc03f0384b53b26ec052ad06a2d35cf1c312cc76)
            check_type(argname="argument maximum_retry_attempts", value=maximum_retry_attempts, expected_type=type_hints["maximum_retry_attempts"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "maximum_retry_attempts": maximum_retry_attempts,
        }

    @builtins.property
    def maximum_retry_attempts(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#maximum_retry_attempts SagemakerTrainingJob#maximum_retry_attempts}.'''
        result = self._values.get("maximum_retry_attempts")
        assert result is not None, "Required property 'maximum_retry_attempts' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobRetryStrategy(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobRetryStrategyList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobRetryStrategyList",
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
            type_hints = cached_type_hints(_typecheckingstub__6f03feacb885e47d1c3034b99f8b78d1d55843e00adb358df0d2324016492216)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobRetryStrategyOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__031c1164af0836669c5989c4200744bd9f5c250a03df195a94eca17392563648)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobRetryStrategyOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRetryStrategy"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRetryStrategy"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobRetryStrategy"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9b9013bef60efe18a8982b7274bf8eceab28794d428aca25208d1f2f6d16efb1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobRetryStrategyOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobRetryStrategyOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4c9f0b0185b2d8163858e6722c18486b8f09eed532ba9c5ad503090030554434)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="maximumRetryAttemptsInput")
    def maximum_retry_attempts_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maximumRetryAttemptsInput"))

    @builtins.property
    @jsii.member(jsii_name="maximumRetryAttempts")
    def maximum_retry_attempts(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maximumRetryAttempts"))

    @maximum_retry_attempts.setter
    def maximum_retry_attempts(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd17c283bb5d6e6f2e98ab26a318449500b4c865740d6e8fe94dff784159514b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maximumRetryAttempts", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobRetryStrategy"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobRetryStrategy"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobRetryStrategy"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2bdaa5bddf7d8e27b651eb422982350eb7262c2b7e1bd853414facecb6dab2c9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobServerlessJobConfig",
    jsii_struct_bases=[],
    name_mapping={
        "base_model_arn": "baseModelArn",
        "job_type": "jobType",
        "accept_eula": "acceptEula",
        "customization_technique": "customizationTechnique",
        "evaluation_type": "evaluationType",
        "evaluator_arn": "evaluatorArn",
        "peft": "peft",
    },
)
class SagemakerTrainingJobServerlessJobConfig:
    def __init__(
        self,
        *,
        base_model_arn: builtins.str,
        job_type: builtins.str,
        accept_eula: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        customization_technique: typing.Optional[builtins.str] = None,
        evaluation_type: typing.Optional[builtins.str] = None,
        evaluator_arn: typing.Optional[builtins.str] = None,
        peft: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param base_model_arn: Base model ARN in SageMaker Public Hub. SageMaker always selects the latest version of the provided model. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#base_model_arn SagemakerTrainingJob#base_model_arn}
        :param job_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#job_type SagemakerTrainingJob#job_type}.
        :param accept_eula: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#accept_eula SagemakerTrainingJob#accept_eula}.
        :param customization_technique: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#customization_technique SagemakerTrainingJob#customization_technique}.
        :param evaluation_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#evaluation_type SagemakerTrainingJob#evaluation_type}.
        :param evaluator_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#evaluator_arn SagemakerTrainingJob#evaluator_arn}.
        :param peft: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#peft SagemakerTrainingJob#peft}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c22c6641d9c7c4df1c68c6beeb2e277d3e912aa983345c58707006342f8006d)
            check_type(argname="argument base_model_arn", value=base_model_arn, expected_type=type_hints["base_model_arn"])
            check_type(argname="argument job_type", value=job_type, expected_type=type_hints["job_type"])
            check_type(argname="argument accept_eula", value=accept_eula, expected_type=type_hints["accept_eula"])
            check_type(argname="argument customization_technique", value=customization_technique, expected_type=type_hints["customization_technique"])
            check_type(argname="argument evaluation_type", value=evaluation_type, expected_type=type_hints["evaluation_type"])
            check_type(argname="argument evaluator_arn", value=evaluator_arn, expected_type=type_hints["evaluator_arn"])
            check_type(argname="argument peft", value=peft, expected_type=type_hints["peft"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "base_model_arn": base_model_arn,
            "job_type": job_type,
        }
        if accept_eula is not None:
            self._values["accept_eula"] = accept_eula
        if customization_technique is not None:
            self._values["customization_technique"] = customization_technique
        if evaluation_type is not None:
            self._values["evaluation_type"] = evaluation_type
        if evaluator_arn is not None:
            self._values["evaluator_arn"] = evaluator_arn
        if peft is not None:
            self._values["peft"] = peft

    @builtins.property
    def base_model_arn(self) -> builtins.str:
        '''Base model ARN in SageMaker Public Hub. SageMaker always selects the latest version of the provided model.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#base_model_arn SagemakerTrainingJob#base_model_arn}
        '''
        result = self._values.get("base_model_arn")
        assert result is not None, "Required property 'base_model_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def job_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#job_type SagemakerTrainingJob#job_type}.'''
        result = self._values.get("job_type")
        assert result is not None, "Required property 'job_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def accept_eula(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#accept_eula SagemakerTrainingJob#accept_eula}.'''
        result = self._values.get("accept_eula")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def customization_technique(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#customization_technique SagemakerTrainingJob#customization_technique}.'''
        result = self._values.get("customization_technique")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def evaluation_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#evaluation_type SagemakerTrainingJob#evaluation_type}.'''
        result = self._values.get("evaluation_type")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def evaluator_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#evaluator_arn SagemakerTrainingJob#evaluator_arn}.'''
        result = self._values.get("evaluator_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def peft(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#peft SagemakerTrainingJob#peft}.'''
        result = self._values.get("peft")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobServerlessJobConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobServerlessJobConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobServerlessJobConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__53db9687faade265011a55238c1ce0143ba3416f9c2a294f13da1fec17d2f12d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobServerlessJobConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b1c273fb6984d01c2398be573298b568611372e404f455fde05e22336dae4d7b)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobServerlessJobConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobServerlessJobConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobServerlessJobConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobServerlessJobConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0821377d447505adae7d6251800e300a854509080c555ce3629a6830d3be9cf4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobServerlessJobConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobServerlessJobConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1377959c1952604cabfc7843c17ac5c399fb1798a7239737ee494b4c5c3d12ff)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetAcceptEula")
    def reset_accept_eula(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAcceptEula", []))

    @jsii.member(jsii_name="resetCustomizationTechnique")
    def reset_customization_technique(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCustomizationTechnique", []))

    @jsii.member(jsii_name="resetEvaluationType")
    def reset_evaluation_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluationType", []))

    @jsii.member(jsii_name="resetEvaluatorArn")
    def reset_evaluator_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluatorArn", []))

    @jsii.member(jsii_name="resetPeft")
    def reset_peft(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPeft", []))

    @builtins.property
    @jsii.member(jsii_name="acceptEulaInput")
    def accept_eula_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "acceptEulaInput"))

    @builtins.property
    @jsii.member(jsii_name="baseModelArnInput")
    def base_model_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "baseModelArnInput"))

    @builtins.property
    @jsii.member(jsii_name="customizationTechniqueInput")
    def customization_technique_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "customizationTechniqueInput"))

    @builtins.property
    @jsii.member(jsii_name="evaluationTypeInput")
    def evaluation_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "evaluationTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="evaluatorArnInput")
    def evaluator_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "evaluatorArnInput"))

    @builtins.property
    @jsii.member(jsii_name="jobTypeInput")
    def job_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "jobTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="peftInput")
    def peft_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "peftInput"))

    @builtins.property
    @jsii.member(jsii_name="acceptEula")
    def accept_eula(self) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "acceptEula"))

    @accept_eula.setter
    def accept_eula(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__19f4ace1acf52027922b0ee077d9fb69e8161888fc0831dd5ef87a2d6151f223)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "acceptEula", value)

    @builtins.property
    @jsii.member(jsii_name="baseModelArn")
    def base_model_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "baseModelArn"))

    @base_model_arn.setter
    def base_model_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__68aec8190b71ad13ff917465e30c2656e5bce6f88c227c2cc9fd41457b1f8593)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "baseModelArn", value)

    @builtins.property
    @jsii.member(jsii_name="customizationTechnique")
    def customization_technique(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "customizationTechnique"))

    @customization_technique.setter
    def customization_technique(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3a45e6e2c80b4f880fe99fd05464ce4a93865c38008f5d8728cb6ea6ab51c20c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "customizationTechnique", value)

    @builtins.property
    @jsii.member(jsii_name="evaluationType")
    def evaluation_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "evaluationType"))

    @evaluation_type.setter
    def evaluation_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d5cd39422e726ed666f04ac409afd3e2895f984bc68309dfab26cde714928a4a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "evaluationType", value)

    @builtins.property
    @jsii.member(jsii_name="evaluatorArn")
    def evaluator_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "evaluatorArn"))

    @evaluator_arn.setter
    def evaluator_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__87ef741adb5dd5d40436d6e9c77a68988be8ae290120ec639cc6b119b30b012b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "evaluatorArn", value)

    @builtins.property
    @jsii.member(jsii_name="jobType")
    def job_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "jobType"))

    @job_type.setter
    def job_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__346764f4cfa612c5622907c26baede1a4c4d652cdd4940bfeef7256c88c037c1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "jobType", value)

    @builtins.property
    @jsii.member(jsii_name="peft")
    def peft(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "peft"))

    @peft.setter
    def peft(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4ba044acf934f5eaa08e2195cab8cc20f32fe54b565b4a41a53a838dece91318)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "peft", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobServerlessJobConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobServerlessJobConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobServerlessJobConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0e9588d9ea36896c140d81da0066c1af1ec39bdaa90d57f9732de440275e1e5e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobSessionChainingConfig",
    jsii_struct_bases=[],
    name_mapping={"enable_session_tag_chaining": "enableSessionTagChaining"},
)
class SagemakerTrainingJobSessionChainingConfig:
    def __init__(
        self,
        *,
        enable_session_tag_chaining: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param enable_session_tag_chaining: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_session_tag_chaining SagemakerTrainingJob#enable_session_tag_chaining}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__db8ed5aa6f84645dff5cf8cce3588c123a5b2f344a8af8264076e6fa29fb8e8d)
            check_type(argname="argument enable_session_tag_chaining", value=enable_session_tag_chaining, expected_type=type_hints["enable_session_tag_chaining"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if enable_session_tag_chaining is not None:
            self._values["enable_session_tag_chaining"] = enable_session_tag_chaining

    @builtins.property
    def enable_session_tag_chaining(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#enable_session_tag_chaining SagemakerTrainingJob#enable_session_tag_chaining}.'''
        result = self._values.get("enable_session_tag_chaining")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobSessionChainingConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobSessionChainingConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobSessionChainingConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__f2e9d174318a84e1e99905137b685ab71f966b20417dc653f40499107d6fe229)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobSessionChainingConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__41223b1c0130cd86aed387a3adecdaa3746879efabec3988af94b2db08431c8e)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobSessionChainingConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobSessionChainingConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobSessionChainingConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobSessionChainingConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__baf3874b65a00a8efd734cced619a70a8a9c059ed07f8f7aebc94a84734c51bd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobSessionChainingConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobSessionChainingConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d65bdb076c418813a0c0480c7a3e51bd0b280188437f707e4237f3de6e0cd2aa)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetEnableSessionTagChaining")
    def reset_enable_session_tag_chaining(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEnableSessionTagChaining", []))

    @builtins.property
    @jsii.member(jsii_name="enableSessionTagChainingInput")
    def enable_session_tag_chaining_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "enableSessionTagChainingInput"))

    @builtins.property
    @jsii.member(jsii_name="enableSessionTagChaining")
    def enable_session_tag_chaining(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "enableSessionTagChaining"))

    @enable_session_tag_chaining.setter
    def enable_session_tag_chaining(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b7ddb832d6c0255b9937d0d2531d47f44128a7e6ee8ed801a1e5fd9bb0c4353)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "enableSessionTagChaining", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobSessionChainingConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobSessionChainingConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobSessionChainingConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c1c5d2b94c239934ae92b0da58f3270bd082b60fc228fc614fe103eced5a7e63)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobStoppingCondition",
    jsii_struct_bases=[],
    name_mapping={
        "max_pending_time_in_seconds": "maxPendingTimeInSeconds",
        "max_runtime_in_seconds": "maxRuntimeInSeconds",
        "max_wait_time_in_seconds": "maxWaitTimeInSeconds",
    },
)
class SagemakerTrainingJobStoppingCondition:
    def __init__(
        self,
        *,
        max_pending_time_in_seconds: typing.Optional[jsii.Number] = None,
        max_runtime_in_seconds: typing.Optional[jsii.Number] = None,
        max_wait_time_in_seconds: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param max_pending_time_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#max_pending_time_in_seconds SagemakerTrainingJob#max_pending_time_in_seconds}.
        :param max_runtime_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#max_runtime_in_seconds SagemakerTrainingJob#max_runtime_in_seconds}.
        :param max_wait_time_in_seconds: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#max_wait_time_in_seconds SagemakerTrainingJob#max_wait_time_in_seconds}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6a30f8908e1e5561a654ad1efa52f1fd142970b8e796b0094e78595702c5f457)
            check_type(argname="argument max_pending_time_in_seconds", value=max_pending_time_in_seconds, expected_type=type_hints["max_pending_time_in_seconds"])
            check_type(argname="argument max_runtime_in_seconds", value=max_runtime_in_seconds, expected_type=type_hints["max_runtime_in_seconds"])
            check_type(argname="argument max_wait_time_in_seconds", value=max_wait_time_in_seconds, expected_type=type_hints["max_wait_time_in_seconds"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if max_pending_time_in_seconds is not None:
            self._values["max_pending_time_in_seconds"] = max_pending_time_in_seconds
        if max_runtime_in_seconds is not None:
            self._values["max_runtime_in_seconds"] = max_runtime_in_seconds
        if max_wait_time_in_seconds is not None:
            self._values["max_wait_time_in_seconds"] = max_wait_time_in_seconds

    @builtins.property
    def max_pending_time_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#max_pending_time_in_seconds SagemakerTrainingJob#max_pending_time_in_seconds}.'''
        result = self._values.get("max_pending_time_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def max_runtime_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#max_runtime_in_seconds SagemakerTrainingJob#max_runtime_in_seconds}.'''
        result = self._values.get("max_runtime_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def max_wait_time_in_seconds(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#max_wait_time_in_seconds SagemakerTrainingJob#max_wait_time_in_seconds}.'''
        result = self._values.get("max_wait_time_in_seconds")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobStoppingCondition(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobStoppingConditionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobStoppingConditionList",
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
            type_hints = cached_type_hints(_typecheckingstub__59c8e824c955ea41cd912bd14f23a0f6af37ed205c46299387bc1620a45aeb21)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobStoppingConditionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6d9ef50eabdb1970b93a80593b686ba62cd58727c517fcf8b33b46af0c767740)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobStoppingConditionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobStoppingCondition"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobStoppingCondition"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobStoppingCondition"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__570778cab58a617ad3ac98da1d5df9c34f68424ff102a38d5d2eab3b376db42f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobStoppingConditionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobStoppingConditionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c434e3f99d8a6fa8237fcbbf2227c1785a2aa157584b5cb3428a07df4a20390b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetMaxPendingTimeInSeconds")
    def reset_max_pending_time_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxPendingTimeInSeconds", []))

    @jsii.member(jsii_name="resetMaxRuntimeInSeconds")
    def reset_max_runtime_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxRuntimeInSeconds", []))

    @jsii.member(jsii_name="resetMaxWaitTimeInSeconds")
    def reset_max_wait_time_in_seconds(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxWaitTimeInSeconds", []))

    @builtins.property
    @jsii.member(jsii_name="maxPendingTimeInSecondsInput")
    def max_pending_time_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxPendingTimeInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="maxRuntimeInSecondsInput")
    def max_runtime_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxRuntimeInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="maxWaitTimeInSecondsInput")
    def max_wait_time_in_seconds_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxWaitTimeInSecondsInput"))

    @builtins.property
    @jsii.member(jsii_name="maxPendingTimeInSeconds")
    def max_pending_time_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxPendingTimeInSeconds"))

    @max_pending_time_in_seconds.setter
    def max_pending_time_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f2e9b1561530ea2ec504483df31ea31e0bcce3ac286d1ce1e665a0c6ff3f94a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxPendingTimeInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="maxRuntimeInSeconds")
    def max_runtime_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxRuntimeInSeconds"))

    @max_runtime_in_seconds.setter
    def max_runtime_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__53d248e96c3648a3ea18fa300834dca3d29564a13113d8dc458498ec8b905cea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxRuntimeInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="maxWaitTimeInSeconds")
    def max_wait_time_in_seconds(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxWaitTimeInSeconds"))

    @max_wait_time_in_seconds.setter
    def max_wait_time_in_seconds(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__27c57e2428689138ebe4ab655faed1bede232e0be03b1a0bf81d464e28dcc174)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxWaitTimeInSeconds", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobStoppingCondition"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobStoppingCondition"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobStoppingCondition"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c1764cd7bc76d0ec3d317bcd5dad605902edb245fedd27952c145864c32c183d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobTensorBoardOutputConfig",
    jsii_struct_bases=[],
    name_mapping={"s3_output_path": "s3OutputPath", "local_path": "localPath"},
)
class SagemakerTrainingJobTensorBoardOutputConfig:
    def __init__(
        self,
        *,
        s3_output_path: builtins.str,
        local_path: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param s3_output_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.
        :param local_path: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__673d5511f22ade7dea5a86651dcf22cb8a0c86e6904bf89821e1599a5ad9ed24)
            check_type(argname="argument s3_output_path", value=s3_output_path, expected_type=type_hints["s3_output_path"])
            check_type(argname="argument local_path", value=local_path, expected_type=type_hints["local_path"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "s3_output_path": s3_output_path,
        }
        if local_path is not None:
            self._values["local_path"] = local_path

    @builtins.property
    def s3_output_path(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#s3_output_path SagemakerTrainingJob#s3_output_path}.'''
        result = self._values.get("s3_output_path")
        assert result is not None, "Required property 's3_output_path' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def local_path(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#local_path SagemakerTrainingJob#local_path}.'''
        result = self._values.get("local_path")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobTensorBoardOutputConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobTensorBoardOutputConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobTensorBoardOutputConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__b74fc3497c706f1ad20355d070881bb1a9fdb73085d57c29fd9386e40887501b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "SagemakerTrainingJobTensorBoardOutputConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83e8119f201473a580204af0dc66b17d2fe8847a0b738265b7f8f417c7519724)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobTensorBoardOutputConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobTensorBoardOutputConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobTensorBoardOutputConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobTensorBoardOutputConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c9e66cead57094b20bed5a224eddac1140d1c0d3fe28aa2c30e2ffe24c582915)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobTensorBoardOutputConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobTensorBoardOutputConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__29d55d0bdeaccc20edbabdc355f69523c37a1570bcfc809a48d24c5f58b9dec6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetLocalPath")
    def reset_local_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLocalPath", []))

    @builtins.property
    @jsii.member(jsii_name="localPathInput")
    def local_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "localPathInput"))

    @builtins.property
    @jsii.member(jsii_name="s3OutputPathInput")
    def s3_output_path_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3OutputPathInput"))

    @builtins.property
    @jsii.member(jsii_name="localPath")
    def local_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "localPath"))

    @local_path.setter
    def local_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__570a2c8593369943e67d85ffc4fb31fec2e5e2b6657beb4df811939dd854abd8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "localPath", value)

    @builtins.property
    @jsii.member(jsii_name="s3OutputPath")
    def s3_output_path(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3OutputPath"))

    @s3_output_path.setter
    def s3_output_path(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bebb010fd4bb8a34835e1c1287df55d86f092b1995c06110a92307813c0bbace)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3OutputPath", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTensorBoardOutputConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTensorBoardOutputConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTensorBoardOutputConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c0648041db82b595d8d01010a4f0d31ab9328ef51bb1b6611eb61a258ce4a49)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobTimeouts",
    jsii_struct_bases=[],
    name_mapping={"create": "create", "delete": "delete", "update": "update"},
)
class SagemakerTrainingJobTimeouts:
    def __init__(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#create SagemakerTrainingJob#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete SagemakerTrainingJob#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#update SagemakerTrainingJob#update}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__90b94a392295c0e2ff8ede8aabeb527943d6d87623efffea32d713c9364548ee)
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

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#create SagemakerTrainingJob#create}
        '''
        result = self._values.get("create")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def delete(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#delete SagemakerTrainingJob#delete}
        '''
        result = self._values.get("delete")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def update(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#update SagemakerTrainingJob#update}
        '''
        result = self._values.get("update")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobTimeouts(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobTimeoutsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobTimeoutsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__cf83255fbfd517e7699e31972941f52cda89eec615280e3a2f822e4b6dab47d9)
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
            type_hints = cached_type_hints(_typecheckingstub__6d4656a7b16d654be22e40846b7e7409d6d0b2ea5b41b58d8efebf01788eed4f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "create", value)

    @builtins.property
    @jsii.member(jsii_name="delete")
    def delete(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "delete"))

    @delete.setter
    def delete(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0d395b0c9af01dd3cfc1aed545c670cc0c22ac296f74cebe6772721f0dde31be)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "delete", value)

    @builtins.property
    @jsii.member(jsii_name="update")
    def update(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "update"))

    @update.setter
    def update(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02e845d00443a7a5c4840d17d9ae0657b79faef97184e51354f5b5cb8a77f5a2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "update", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTimeouts"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobTimeouts"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c7b6ba460a461c3269848238abd6a4e7f670f42b91580c7be389350c08de0e1b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobVpcConfig",
    jsii_struct_bases=[],
    name_mapping={"security_group_ids": "securityGroupIds", "subnets": "subnets"},
)
class SagemakerTrainingJobVpcConfig:
    def __init__(
        self,
        *,
        security_group_ids: typing.Sequence[builtins.str],
        subnets: typing.Sequence[builtins.str],
    ) -> None:
        '''
        :param security_group_ids: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#security_group_ids SagemakerTrainingJob#security_group_ids}.
        :param subnets: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#subnets SagemakerTrainingJob#subnets}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__202691cd1c56bcfa4762a1b9868c39dd6414adc55460b6bb15bf29ec48dc6f45)
            check_type(argname="argument security_group_ids", value=security_group_ids, expected_type=type_hints["security_group_ids"])
            check_type(argname="argument subnets", value=subnets, expected_type=type_hints["subnets"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "security_group_ids": security_group_ids,
            "subnets": subnets,
        }

    @builtins.property
    def security_group_ids(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#security_group_ids SagemakerTrainingJob#security_group_ids}.'''
        result = self._values.get("security_group_ids")
        assert result is not None, "Required property 'security_group_ids' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def subnets(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/sagemaker_training_job#subnets SagemakerTrainingJob#subnets}.'''
        result = self._values.get("subnets")
        assert result is not None, "Required property 'subnets' is missing"
        return typing.cast(typing.List[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "SagemakerTrainingJobVpcConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class SagemakerTrainingJobVpcConfigList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobVpcConfigList",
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
            type_hints = cached_type_hints(_typecheckingstub__d090fac7f41123dd8055b49e3c6c134ece8b76d1c83925cb191b893f8c240fee)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "SagemakerTrainingJobVpcConfigOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__63daa69d1edf5b1b0f1be9aaac463f88cd4128881fad08d695926cbbb94978e0)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("SagemakerTrainingJobVpcConfigOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobVpcConfig"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobVpcConfig"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["SagemakerTrainingJobVpcConfig"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f7e39848658f5dbbf67d5cc141e7d10e1094f8ffc6f1da0ebed9899c8b15098e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class SagemakerTrainingJobVpcConfigOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.sagemakerTrainingJob.SagemakerTrainingJobVpcConfigOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2b137c46cb46bcef303c8025412412d6007d063ea68daf2b05d523d7ed6e54ce)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="securityGroupIdsInput")
    def security_group_ids_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "securityGroupIdsInput"))

    @builtins.property
    @jsii.member(jsii_name="subnetsInput")
    def subnets_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "subnetsInput"))

    @builtins.property
    @jsii.member(jsii_name="securityGroupIds")
    def security_group_ids(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "securityGroupIds"))

    @security_group_ids.setter
    def security_group_ids(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7c61f06d6766e6204a0f00aa6ef9bcf892266794614fe87939ef870588fda886)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "securityGroupIds", value)

    @builtins.property
    @jsii.member(jsii_name="subnets")
    def subnets(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "subnets"))

    @subnets.setter
    def subnets(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b0a8642c919302ef4458866c60d36ef1deb68bb0690c25ef9e739bc0ed253228)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "subnets", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobVpcConfig"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobVpcConfig"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "SagemakerTrainingJobVpcConfig"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e0449e8fa6a5c3b7da7c37cb87332728c8478b46d52347425135f991a5a4cba2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "SagemakerTrainingJob",
    "SagemakerTrainingJobAlgorithmSpecification",
    "SagemakerTrainingJobAlgorithmSpecificationList",
    "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions",
    "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsList",
    "SagemakerTrainingJobAlgorithmSpecificationMetricDefinitionsOutputReference",
    "SagemakerTrainingJobAlgorithmSpecificationOutputReference",
    "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig",
    "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigList",
    "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigOutputReference",
    "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig",
    "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigList",
    "SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfigOutputReference",
    "SagemakerTrainingJobCheckpointConfig",
    "SagemakerTrainingJobCheckpointConfigList",
    "SagemakerTrainingJobCheckpointConfigOutputReference",
    "SagemakerTrainingJobConfig",
    "SagemakerTrainingJobDebugHookConfig",
    "SagemakerTrainingJobDebugHookConfigCollectionConfigurations",
    "SagemakerTrainingJobDebugHookConfigCollectionConfigurationsList",
    "SagemakerTrainingJobDebugHookConfigCollectionConfigurationsOutputReference",
    "SagemakerTrainingJobDebugHookConfigList",
    "SagemakerTrainingJobDebugHookConfigOutputReference",
    "SagemakerTrainingJobDebugRuleConfigurations",
    "SagemakerTrainingJobDebugRuleConfigurationsList",
    "SagemakerTrainingJobDebugRuleConfigurationsOutputReference",
    "SagemakerTrainingJobExperimentConfig",
    "SagemakerTrainingJobExperimentConfigList",
    "SagemakerTrainingJobExperimentConfigOutputReference",
    "SagemakerTrainingJobInfraCheckConfig",
    "SagemakerTrainingJobInfraCheckConfigList",
    "SagemakerTrainingJobInfraCheckConfigOutputReference",
    "SagemakerTrainingJobInputDataConfig",
    "SagemakerTrainingJobInputDataConfigDataSource",
    "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource",
    "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceList",
    "SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSourceOutputReference",
    "SagemakerTrainingJobInputDataConfigDataSourceList",
    "SagemakerTrainingJobInputDataConfigDataSourceOutputReference",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSource",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigList",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfigOutputReference",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceList",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigList",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfigOutputReference",
    "SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceOutputReference",
    "SagemakerTrainingJobInputDataConfigList",
    "SagemakerTrainingJobInputDataConfigOutputReference",
    "SagemakerTrainingJobInputDataConfigShuffleConfig",
    "SagemakerTrainingJobInputDataConfigShuffleConfigList",
    "SagemakerTrainingJobInputDataConfigShuffleConfigOutputReference",
    "SagemakerTrainingJobMlflowConfig",
    "SagemakerTrainingJobMlflowConfigList",
    "SagemakerTrainingJobMlflowConfigOutputReference",
    "SagemakerTrainingJobModelPackageConfig",
    "SagemakerTrainingJobModelPackageConfigList",
    "SagemakerTrainingJobModelPackageConfigOutputReference",
    "SagemakerTrainingJobOutputDataConfig",
    "SagemakerTrainingJobOutputDataConfigList",
    "SagemakerTrainingJobOutputDataConfigOutputReference",
    "SagemakerTrainingJobProfilerConfig",
    "SagemakerTrainingJobProfilerConfigList",
    "SagemakerTrainingJobProfilerConfigOutputReference",
    "SagemakerTrainingJobProfilerRuleConfigurations",
    "SagemakerTrainingJobProfilerRuleConfigurationsList",
    "SagemakerTrainingJobProfilerRuleConfigurationsOutputReference",
    "SagemakerTrainingJobRemoteDebugConfig",
    "SagemakerTrainingJobRemoteDebugConfigList",
    "SagemakerTrainingJobRemoteDebugConfigOutputReference",
    "SagemakerTrainingJobResourceConfig",
    "SagemakerTrainingJobResourceConfigInstanceGroups",
    "SagemakerTrainingJobResourceConfigInstanceGroupsList",
    "SagemakerTrainingJobResourceConfigInstanceGroupsOutputReference",
    "SagemakerTrainingJobResourceConfigInstancePlacementConfig",
    "SagemakerTrainingJobResourceConfigInstancePlacementConfigList",
    "SagemakerTrainingJobResourceConfigInstancePlacementConfigOutputReference",
    "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications",
    "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsList",
    "SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecificationsOutputReference",
    "SagemakerTrainingJobResourceConfigList",
    "SagemakerTrainingJobResourceConfigOutputReference",
    "SagemakerTrainingJobRetryStrategy",
    "SagemakerTrainingJobRetryStrategyList",
    "SagemakerTrainingJobRetryStrategyOutputReference",
    "SagemakerTrainingJobServerlessJobConfig",
    "SagemakerTrainingJobServerlessJobConfigList",
    "SagemakerTrainingJobServerlessJobConfigOutputReference",
    "SagemakerTrainingJobSessionChainingConfig",
    "SagemakerTrainingJobSessionChainingConfigList",
    "SagemakerTrainingJobSessionChainingConfigOutputReference",
    "SagemakerTrainingJobStoppingCondition",
    "SagemakerTrainingJobStoppingConditionList",
    "SagemakerTrainingJobStoppingConditionOutputReference",
    "SagemakerTrainingJobTensorBoardOutputConfig",
    "SagemakerTrainingJobTensorBoardOutputConfigList",
    "SagemakerTrainingJobTensorBoardOutputConfigOutputReference",
    "SagemakerTrainingJobTimeouts",
    "SagemakerTrainingJobTimeoutsOutputReference",
    "SagemakerTrainingJobVpcConfig",
    "SagemakerTrainingJobVpcConfigList",
    "SagemakerTrainingJobVpcConfigOutputReference",
]

publication.publish()

def _typecheckingstub__0324fdc3f185c3377d75e85f0e6cec6c6d3a9cbbb7afa7b656a6c0c5cd252286(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    role_arn: builtins.str,
    training_job_name: builtins.str,
    algorithm_specification: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecification, typing.Dict[builtins.str, typing.Any]]]]] = None,
    checkpoint_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobCheckpointConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    debug_hook_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugHookConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    debug_rule_configurations: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugRuleConfigurations, typing.Dict[builtins.str, typing.Any]]]]] = None,
    delete_model_packages_on_destroy: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    delete_vpc_enis_on_destroy: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    enable_inter_container_traffic_encryption: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    enable_managed_spot_training: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    enable_network_isolation: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    experiment_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobExperimentConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    hyper_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    infra_check_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInfraCheckConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    input_data_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    mlflow_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobMlflowConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    model_package_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobModelPackageConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    output_data_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobOutputDataConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    profiler_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobProfilerConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    profiler_rule_configurations: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobProfilerRuleConfigurations, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    remote_debug_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobRemoteDebugConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    resource_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    retry_strategy: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobRetryStrategy, typing.Dict[builtins.str, typing.Any]]]]] = None,
    serverless_job_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobServerlessJobConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    session_chaining_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobSessionChainingConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    stopping_condition: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobStoppingCondition, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    tensor_board_output_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobTensorBoardOutputConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    timeouts: typing.Optional[typing.Union[SagemakerTrainingJobTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    vpc_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobVpcConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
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

def _typecheckingstub__8452b705907eca0fdafb78423441cc0f79f379996630a2ba544759a7cad478ea(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2dc3f92c8ab25393d856edcec19fc68d8f4afca8b782825450bda84440421676(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecification, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__904b5cc6ba3acf065d535c1a54931130e6d88f06031de8259582f363c26aca91(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobCheckpointConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__97501af7db405b8d4d575617da15b0e32fc9e6db469a166034db740bb129d7f5(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugHookConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f22a73e4b009e98ee098fa5eaedb7c603321b4b7111955d1f09749443dafa9cf(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugRuleConfigurations, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c3c8b4ddc8be96431de37d11edb6390b5a3f8c916b3014bce84d623263f0ffb(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobExperimentConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa077d679bae2fbceb420346c753d5644ebf96854bd6850c99d43af1653da7e3(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInfraCheckConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__92deb6df7c0996f5c518b888a1b421250f6cb5c615f68d974ba1a8e64a031fc3(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b7e4be577b7c048dc8a0fd27115c20a9339ac82e22d2a044912176c05c2561c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobMlflowConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a7acda97d3c5354637fbfc0739dcb3859d2c6d413ece6a77bf4cc23d6d3e08a4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobModelPackageConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f9948718edfda23f90a9be1bada1b6b170711d0a87cde920e1bf55cac79e87c9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobOutputDataConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa2ae9388a14455ab25c4137c14c7dd5a8cfe2885071d1e3d5beb0ee521b9164(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobProfilerConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7622c205e0227d72b31137f1653c29531e95f61c030b1ee4c7f9fe88c9e2cc7f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobProfilerRuleConfigurations, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__95c4fe416cbd16060af0a42782cc7f05c7e56babc0e4ab7cf6616cb977948a95(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobRemoteDebugConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__acb4633caf87c2cd68319928dd1bce3d87939422b0d4f3ab6f7f35e9823a5bce(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79a0957f8fff13833e3c7b537c45a29cefa3b89b89461934759bbd326f8dfe10(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobRetryStrategy, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__234969f9fe404139ce6932aec632f9c67ba3577071a94a938a815dfcaad0e1f7(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobServerlessJobConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__293a61a0e383f31a7696a5caf8b561358abb6073132d3e7e778c46bf9b356d15(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobSessionChainingConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__15a88a2395a7c78bd83d5ab58767078e53e00f249fff492da98bfd9da6598e34(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobStoppingCondition, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b35a83de3c003abecc1dfe3522f7a2fbc043feb5abfc3cb5e2ca5c516d835593(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobTensorBoardOutputConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__219073d641f6ea04b9f7be8b3aec6a87c3b7fb81c58b38513294c1d6213d683b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobVpcConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c950f567c2c97d588106ea0fa2d58c5d29be3fde4fc4c3f2b53164d2bac7f934(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__946794352783c5ab004ec9eaa90445f37068c111788d1cb1a0a869fe1f6a3d04(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7389a4286c2d40fc88ce8238f8bb4860ade23a9b5f32ad0e4ce1e80412ba4b4c(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d36cfb93dfa2b09c802bfca2f3eae02b064a6046b2f2efa3c4820dfe85144219(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f86812ce95318e4e4ad69df444fca31c13b389eaf5c54aea58a71b26f7f26d53(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__109b08e8f77046ce1c3cbefee62122dcdbaf0a2d8772e9818e5f19c5c9d126bf(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__45843395fb2345de14d009013a356fc5c0500717ce56c6084d67fff3c40c999a(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ade9c3e3a75e48af0d25314e21573a9f6527a5ba4e9e0973bd7461f4505f05f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__84b064aeac420e9f13b614fb0627f1cbb22c7f4fff320fec7fe53fff3155cd17(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bad15b0a53bd855851888c10df9de7d911f7f4963e1c01c34c2ca1a4209faa67(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d5be906f541f1f281d4a02640f59c06df29ef5974affc129278f8ae51acfd73c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__004ad8abe4ef807821b23394664b15e5d073800ea1ef88dd0a41d477c2dd88b2(
    *,
    algorithm_name: typing.Optional[builtins.str] = None,
    container_arguments: typing.Optional[typing.Sequence[builtins.str]] = None,
    container_entrypoint: typing.Optional[typing.Sequence[builtins.str]] = None,
    enable_sagemaker_metrics_time_series: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    metric_definitions: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions, typing.Dict[builtins.str, typing.Any]]]]] = None,
    training_image: typing.Optional[builtins.str] = None,
    training_image_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    training_input_mode: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__650f90acfbbc12e87276210f34c3ee22536d5f020822333c5931e0d6953ce875(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__16bcc0c97d252ac1bb82c54f4485448cd94851c91ffc5f4d92b1cbb2443ce9ae(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3ebbbf7317e7dce8f1509bdd8305d9c8513637c213af0fe0404ff4c41b2743b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobAlgorithmSpecification]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9eb26ad5088f6acf8167dda7d8fe5322500424be764867d1d28fa3d81a4c5fe7(
    *,
    name: builtins.str,
    regex: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__432befdcb45f6e234c2c70ba9b76a05b3162817770f87f42dc8bfcd786d86632(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__411601aba70b9f3f47448c47c962bc20d46437cc13f872a21a6de4c6836512f3(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd14e86f6f46ba6ba726fb2f8cd970746b8f64da28f501c77c2d72e00a5087c4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6b53486de674cdb2a6093763be2ca36c84b037221c00dcaf29d3c7ee29a19be4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e043aea4ea58901904e723f73d44c5d88cb21585ad391020c891e194f0c10229(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bf8d405b527487fa88d71290610cc70011f0de9e2bcb3d1eceb8aea7efd975d0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e0b37220e96e1fb1597ce20fa6a0bdbaf02577e87905ef93e4f0879cd12145f3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__891ea3d8dfd770219a0e542c10130e8677a8748a19fb91078fdb5a9860689a98(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f4f8cb045f72cc937eb56cd0d6b32851a30edc339e4525bf58a5b0f071958c8(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecificationMetricDefinitions, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d5fb5d35020c6d5f494b214640189d2dcc90ed9aeb06c208c87e42002d3dac5c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4fcd7575b4366da461ca6e3dbe9fd043034ea6638080addd0484096b7bcefe0a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2198532643c99bdc2fd282611073cc2f2ad529ac8fc0247adcb4ed6a7d06f559(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3cc314d7b4ab24945e3270a30663f13160cc9d96c06b82426f08053915676ce9(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__afa5a881bc4ce7e6f823e64b26dbb96d8cdfcc787ad2bb9be73103a16c5a7bf9(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b992a56a11e71f38f4c133f4a743fea5e983fcb9d6c2eb4c83ecdb77aaf4e9b6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d813efeff26070db748997f049b2a58b8992630f0e5d686d9b55099e9d64761(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f6fd2e4ab960e3c07ce4933bd19a753e61b87dd459b5e9a60a5f08b7ed379dde(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobAlgorithmSpecification]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__27c0706b3ed2f64ddb60f603fc9978795bd48d653080a45f6adc9eea93eb1538(
    *,
    training_repository_access_mode: typing.Optional[builtins.str] = None,
    training_repository_auth_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__752ce32e99490031258c792cfe2bcd2c72decd47cae3b05d707ca607d78f2862(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0504a4f8fec01c8f99a63d7aa5d087bc808fc9d3d72c729da9f4433e025b8910(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26c8999ae90d5af64bc41311bc31d8064da6205cad12f7f239039e206c6a4ce3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b02d671a2cca1184cd71cabfd017e545083d6ccd553ec9366b154c402b2bbb3a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1473ae55f6b0f71983b05eabbe04660748cf3952ee7f178603507079cedea1ba(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eb4586cbd568e9bcc1f507cf446d5ce490c2526a0b03d055328ef1bee611628c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3fb24e64ca76ce91b14f30077f956f8223cd68e50d660d8c3bef5a0df07133c3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5fa5a08ef222dc75a4462a2d3e2bf375ec8b9e92be6f7e5c6b1c5c6ae07a64fd(
    *,
    training_repository_credentials_provider_arn: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e616e9101c3f02f38a3afe4f16252a23c8813b6c4f18173ea697a2890fc0157d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__42f2fda2a991539935b509e32932bc6ca394e395a08cdebc1adbec85da1f9c5a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d3b93de78c2f72189928eb6e32cfb2938f8845d792ec91ae95c6a712c5c01f86(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__203433fe48c7576fcb4ea7e22f196d176895755cd889cb250802ba3cc7664408(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cbd7cb7412891b06c4dd5061bff67b8f1296b8d81da1563cf9c66f535ff67ebe(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__16ada247f47388de9218ae7e55db3b23ea1ad7e192e8744260adb2651efd9713(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobAlgorithmSpecificationTrainingImageConfigTrainingRepositoryAuthConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f55215a499cb5a1c87f4d701dc028a81315c6126be579304af7adbff3854d304(
    *,
    s3_uri: builtins.str,
    local_path: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__031b6d43e8ba7f15df9397b76f606a6db41670d295954a088c55b8afd0885e77(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d47c4917225b511eeba0319078880163d07319fa751ae26479a7c764f42c5d65(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f2643de6810fe5810d05db53d77763d3c6b66f01ee21460679ccfaa88cd7144(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobCheckpointConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__77be7e1cd81ebaae74d7fe0d703c8fe698540999cd5274dc3c8fd0f5d9ca0148(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7f7318e9ed2ec682fd1b990223c9d8f1cd265713be3c1c4e9bd6d19ee85916b3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__39345195ccda35c24a7aead62a224681b03583fa7c9dc1145c4d7968bbca69a8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2f222aa3434953dc7c7c8b82ac883d0790377f777f5f4fc24ebd48ea3c32ca07(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobCheckpointConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__027fa85df7d1e6e484b5ecca6ae8a585269cf4fcbea46899f35f9c851899b04e(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    role_arn: builtins.str,
    training_job_name: builtins.str,
    algorithm_specification: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobAlgorithmSpecification, typing.Dict[builtins.str, typing.Any]]]]] = None,
    checkpoint_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobCheckpointConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    debug_hook_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugHookConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    debug_rule_configurations: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugRuleConfigurations, typing.Dict[builtins.str, typing.Any]]]]] = None,
    delete_model_packages_on_destroy: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    delete_vpc_enis_on_destroy: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    enable_inter_container_traffic_encryption: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    enable_managed_spot_training: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    enable_network_isolation: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    environment: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    experiment_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobExperimentConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    hyper_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    infra_check_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInfraCheckConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    input_data_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    mlflow_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobMlflowConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    model_package_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobModelPackageConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    output_data_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobOutputDataConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    profiler_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobProfilerConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    profiler_rule_configurations: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobProfilerRuleConfigurations, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    remote_debug_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobRemoteDebugConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    resource_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    retry_strategy: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobRetryStrategy, typing.Dict[builtins.str, typing.Any]]]]] = None,
    serverless_job_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobServerlessJobConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    session_chaining_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobSessionChainingConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    stopping_condition: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobStoppingCondition, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    tensor_board_output_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobTensorBoardOutputConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    timeouts: typing.Optional[typing.Union[SagemakerTrainingJobTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    vpc_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobVpcConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__01a686ad2b0e9a7c327feb7924c3a6a510f58b0b36c45ed05db509a9d84a4add(
    *,
    s3_output_path: builtins.str,
    collection_configurations: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugHookConfigCollectionConfigurations, typing.Dict[builtins.str, typing.Any]]]]] = None,
    hook_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    local_path: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e191b2a763629ec6eb96ac556d0a473e55bb2d47bc0a86dfcaf9c7c8f80b5aa1(
    *,
    collection_name: typing.Optional[builtins.str] = None,
    collection_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2927a41c752af224a76f9fa64db52d49238096c2b4b04a24b739f924cc90390e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__48484eb73fcda6c633163c8f1b77252fe3e8a29c6724aac8624b22bbba0fcf66(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__462891ab34118a0d27c023d8af7839b278b94d414dbdf85cd2a1c80347903aa8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobDebugHookConfigCollectionConfigurations]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0a83259b9877d0cc633f0a4f60fae3b9110d420d3df5071bf2a98ae44e9aa2f2(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a4902d3cffa18dd43f3b029a34e7596edb8b4f9f80506d39fe2100b0172c0a86(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__162770b239c5d6a6c4124d5cdd3208dbefc77e5f5eff8f2fe79ac6020e0e95b2(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__170f64f109d9ce5e607b05409ef5d4fd41428ca4b3205bdc8202fe4ef3974c6b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobDebugHookConfigCollectionConfigurations]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5cb028da9e80c2d9e042216a6dd54468309e6819cfab073db91a985f1a206db9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef01fbdefa2726418aaecd7af764fe45e7e376235938367b8e79b8fdf580ccaa(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5abeec59b1480b903b9cd8c7144197ebd9e3ce2354d7ab2a4f1306aa219bc524(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobDebugHookConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__42bc5efe72d298f0c6fa06e9890f439a34e6c413d342f36d71ca9b39fb0886a9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__509dfed8e9d10a61cd0a1340429e83bf8692083a13dc5bd7ee96dc89295dcbfd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobDebugHookConfigCollectionConfigurations, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d29c218bdb7160a5ed54049b11a19ef2bd5489cb1c859d518bc72b241204ca2(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3ea346f74277fc6492adf001496690fde15607a2438c20de4ff4acbf27d090f1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__177b97e7799f75ec3ce45d14c4017c5332b3d6a09ac85e6b229d451e398a6a5b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__57c35d4d682f0cb237bdf1f1eb9319fd68244cbb98b9d6ceead1b621049f5786(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobDebugHookConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__84c52e04b92bc853ea6e013bc6fadc7431f8135a26ed6836df642c1566a4422b(
    *,
    rule_configuration_name: builtins.str,
    rule_evaluator_image: builtins.str,
    instance_type: typing.Optional[builtins.str] = None,
    local_path: typing.Optional[builtins.str] = None,
    rule_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    s3_output_path: typing.Optional[builtins.str] = None,
    volume_size_in_gb: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25324591b6e267671e9237c7ce9906337a6df322d19112062233d5cd0a78a29a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__61c4c1e789147c123c9043626cd0343c0fb5b02f5be9e072c4cafb85ec939cc8(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__45a0196fd0f1e344ce2e96f11d9c33b0037f5a721d12497c6ec7de441efe6064(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobDebugRuleConfigurations]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__608b6eb56bca491663e649fad622551b14ad3e60b6947a3bcd3b0b375f55457a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b1158927cbbe72e40f06dcbaeef3b8a44de440a9dcc9022750a35216a49ba55(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0e4bd18919d0d1f5b449b3c0651c01eb9da1e53fd7c3528e023f72ccae51e2cc(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f65e20f0cee71d2e15b3929da89f95a6f9fc10b9449d09b732fc21d5cd205e78(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c823ef0042ad278d5f333ccb6b3a0b9ed9620529d2912897981d3f2d5625eb3d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7cff67a6aa66f84eded0e1923de07f2e20771580b5640ea32721470b604d40d0(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d2dca2e58718fa8de232b1a4fff42e0f099a045192463926a3a039a8442c6b37(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d983e040251d4ad2bd460aebeedf12eee5679f26a29f34f329d70f321d6214c2(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__50b92b066291671550b0f41b0e27bc3780e5d69f6de4f14ed5b5d16486e4d173(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobDebugRuleConfigurations]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2505ea17cade666152990f23dda798984159c28896922deff1cfbfbd0b30ec1c(
    *,
    experiment_name: typing.Optional[builtins.str] = None,
    run_name: typing.Optional[builtins.str] = None,
    trial_component_display_name: typing.Optional[builtins.str] = None,
    trial_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e896ac90d7525fb58bf2c654d56dbf7969c845f3e37e99d5921f981bc52bb612(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a5bc8a94186aa40ddeff73eef217837d6cb64cadb3a1d1f87b332328e5c3ab2(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5537101cddbf81acdf3bb5fc84f2198d15f737ce286a3aeade5d60e3ceddd4f8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobExperimentConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7278de389f7c3ffebd1422a704e2c8fd7d5d4e2a8180ad24b7ab8158d9414a74(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__29230e0764ba4db451d814f86f7e362bbb9b6f608edecab4fe78e1afd5f9ab48(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__91db53e840da8c986d7f2aaf6e211d96938f2785918d72878033ba4d2a87506a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e31f063407b0fbe592e7431c3914c2c0cfeb0d933d09c2f75a38acba5fdc36ea(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__01df34840d7e4d20a3ca3dc0be9ae88b73447d6e9c48929ac15c180b8ab54ff1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79d75f73f34a689d738000ba3d7af552fe660e67275be7568add77600abe13e0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobExperimentConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__13c5f4fd2bb71b5356c38ea229ad0794fc6723d376c6755e5aad35e5a5b9eaed(
    *,
    enable_infra_check: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6181f07c58b2e147fcde5072ffe76928d4097393c4d51bc0abde3cc04eca21a4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__64ebde8704926267b3823fc5ed9347e2710b9d113551af135fa4faf2ba2f7238(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e7c0f437cba7a43acc1b50497411f97b9c01006335c598a4b47b663d73b92684(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInfraCheckConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b46a5299deae98003e6cb8b4deb109449b0c5455c06652f8472f02ce20188e04(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c40fb0852b70e2eea7804132e2088f7db02769a839e3d16bc26fe57f95ff36e0(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5344f740f0a179dbed5856736fdcd690c20f4618b38617274c5e189039fae672(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInfraCheckConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9a43d878e9f27fdd3e29074dcf2f6bdbc9f77e931c8e644cbe59fb5943e011b0(
    *,
    channel_name: builtins.str,
    compression_type: typing.Optional[builtins.str] = None,
    content_type: typing.Optional[builtins.str] = None,
    data_source: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSource, typing.Dict[builtins.str, typing.Any]]]]] = None,
    input_mode: typing.Optional[builtins.str] = None,
    record_wrapper_type: typing.Optional[builtins.str] = None,
    shuffle_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigShuffleConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ea6200aef83de42d93cc62b6e25dacc751421154df70cf0057fc5c37da812ac(
    *,
    file_system_data_source: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource, typing.Dict[builtins.str, typing.Any]]]]] = None,
    s3_data_source: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceS3DataSource, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d0828ebb413c285f9ee2c0b636b37a4d3625fda056779f8b0dfe7ee84b0ec277(
    *,
    directory_path: builtins.str,
    file_system_access_mode: builtins.str,
    file_system_id: builtins.str,
    file_system_type: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c5e207ce24db785e687ba27d5771b25046aa66996a41a37f6d7958cdd4a4679(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__01940edd85af264cba914938bbf3ec6a5ad915c756dc2ed9b1a6947a692ba4f8(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02171c2fe1d53905e3af3277f74acd38f349578dd677fdedcaf76ec08ad7e475(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e77030922c693c260a44c754fe452f4ef0800c8f5197632297003079877ab1e1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__af9144ac0e966209a7acf2e8fae4e4be6fa177bca6b66bdfe291e13e0879c690(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2a2025e451765a80e20a85cbbcf75b4c646996088fd20d9722526f62f926631(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__af54ff789da40f5f857d848ab0f91d5fa257d8cbaccee985e400205f45799e9c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c7d2ae1b151f8cac3b7e27f28e6ce42a49e890746830bc51d1d3610f93d8cbf1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c4686996e618bf3b21724855e0bb143a28548dc69bb7c5ea9869329b5b29f9b8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4c5663defdb95f95d6a2d421c6b9eb803bf3dbf4caf92fab221b51ceabd3aed(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7856bb7b1e31835e482486bff898d98f0325f6dd5ca37825f8c05c3cd0a94615(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cee365ab668b4adaa4a5c8908b9d44ae469ff44f312e9aec9f25ac6403fb75ed(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInputDataConfigDataSource]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0fdbff49bfa438d93c4283f40a462713f136bac89a877ef78bc964ff6b2645c6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5ab9be9145426d0deed164a1e9452b7fad14b5fa96790f84b4d35681b5a02147(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceFileSystemDataSource, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b513309325020a46335000bf9e1efcc91709c3732c7fb0e11798100b8d95254(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceS3DataSource, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d21090d03b48b0377b1225b9c6153543ef86d110bb8c2adf8d63b92e2b8cc11d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInputDataConfigDataSource]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ae7b2dad537e72bc49fe5016a4d54eb1058ecb5cb7c1e3c42cb055bcc3fc3c1e(
    *,
    s3_data_type: builtins.str,
    s3_uri: builtins.str,
    attribute_names: typing.Optional[typing.Sequence[builtins.str]] = None,
    hub_access_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    instance_group_names: typing.Optional[typing.Sequence[builtins.str]] = None,
    model_access_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    s3_data_distribution_type: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e643a229d028639da251fe9f30bde64b1737265dee83b1c46d9815a7a2544201(
    *,
    hub_content_arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b134c2e57b23d60bf2f0c582fbe2b7b2adbaf71c285d26820cf7f8f26af46134(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ed3c62c0c8f151cf0eacfdfd4a9b19c17fd1e99b35ab43b062a7b5276167cac(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2e04661b73645d403dda653a4808029334d651910272b9a4795fbc431dba96e0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7e779a28fb54db7d8c302ac219c47e0fcc9126e98613dfd6e02621d4ecca3a4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c77d3ae7928cd54734574f4d6d176c81fc892715f4d76bd6c166c9311079291a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc975c80fcfb8dfcf67a494e2111364181c3b8f1a23a93bb7a50aff9d8ac856a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a056f240eba51e7b568b5fe8224e4f1faabe1d850e2e98f0bfc78375e5bf4bd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dfa889f5f910a1f66ea8084c21305952c174fa3e12dad73299fdb5d805e494c0(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e63560e3791973ab0495e3e258910d738d97ae5fcd78fae378c15cf1d52ec94(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInputDataConfigDataSourceS3DataSource]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2bf07c51dc8f3d496b82101e316e1a04a2b9901ad9ab51a5a0c021d93a9658d(
    *,
    accept_eula: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9ddd80c1fd12d229e6d8b4a74045aec28799f9119058bd3f36d429801511f11d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aae886ae3ade03fe057d67014489481b33f2bbcfbb2cce0a11fa8836901365db(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__74cf0ef6ba7a50c3291501ffe322d3c8037e6d26b15a9bd07450be6832324673(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__99b23da42908639b95a661c0a8d3ea77ecd6e80145fc9ebfa05d4e7d701a7700(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__62763fc290fc9dbf73f084bd79ab076f4af2276d3f018d5c3dc81763f9eaa4f1(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0e4bdbc40ea23213d679cd099299c4917f968a2ccf999a5ff0d5978196f964e1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3ff70731fb516e8d2c255ac25b67e111c11c16e218ae15a8461250653a8bdfb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dea772da94d76553c3fad9332770141bc93606693d06154c18fc3c02d35cba02(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceHubAccessConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b1208e7e988e660ad09b53b7279f8b7f634059916850bf03be5489cfa58c6a33(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSourceS3DataSourceModelAccessConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__acf26431aceac49b76cd5a4f95c49e8a5863fa82f9f44ae480b809f2903bc668(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f66e0f9f6afe5251dd183178392ac306313120d326e7f21d711513b47960950f(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d5b5f1ed3af58cc0e119530b55dbf28df3bca44f1dea8fb1a44dd4f551ccb411(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__222d2268e3b8b57e39e5b4b6f39cefa2b0a54981d00a42a11d618651178f4817(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ebebb4cf8356a9f7601241ea4116a073502ba46426c6f6f9f330f70da389024(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f026311d086490c44aeeba8b45be2edd181753c01523fcc6b86211ce9f1129d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInputDataConfigDataSourceS3DataSource]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3fa80a0da71b9ff41c1f440a48aed3256d34669fd16e0110c03b2d3a23fd9b3a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__80c803fbd25b3af395336f780598d4d4cad4a49f56ed673038a53edc6d3ef790(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__48388612baee6edb2c0840087ba6a2a74a3cb1f91be791985899fb35d2aa2b44(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInputDataConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__89a7ebe9943d40b9cdecab8b07f3cc7154e1747eccf6e00d771dc218a5b79b1c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c7aebf5c797588556a76894fa998a34063967c7e6deb60df578cfb66d262281(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigDataSource, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b6885efecd5c49d70bc82fb4519ae6ae6c037af2a625bd312740d44033378a4a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobInputDataConfigShuffleConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6e78ae5421e7607e0da5a2f85d7e2f3d092737a16d6137ff63b7f90004f2c17e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30988b9094a14ebbe168b844d0e292e7b525ee56864c99d30e5fc632984bba9b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7229b9c86271f66cdc873c23a265439e8d7df7dceaa5f5b1ddd41af0f3134ba4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__27c62e0ad241324b00aae25f3fbc5de49622c6b178628b91cc9afea800d9c864(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f51dfa6d941ade446ec55d813e755ff4520bbf34d6e89f2ac5c01f621884ca53(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d14e58a09e198fc16477dc9a4a069dc82af38ecae292b2b61e8e4d13b6377ac6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInputDataConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__297e18181c7f130ffaf4aed4108ef400d5ecdcedf857d04e34877a3bb38052bf(
    *,
    seed: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b49ac8c0ef5977989e46a1091bc7eba6418b5d6706eb4e3219bfeb0693d8dce(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__43fe15936f502a166374f7e6d05bbe1e4263790d211265b4759bca7a9420b286(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ca98a8638da1b0c0ba4fb5aaeb50ca5790868390499489d23ad11d60dd70f61(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobInputDataConfigShuffleConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5acd1aa4e6b7a4cbd37e93958966a279ea7036d33995a300f4eceed3e42cd74d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b2a8ae713a78409b76fa88117cdbdd623e1ccde7d8daad5c081ac79e070df8c9(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__59e778432e38cf577e1d40e0524f440db5ee33f576979cfa88a6e6cfee38f950(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobInputDataConfigShuffleConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f83afa5e6f4f3e2041fe496ee1b3ce5d03f07bfc4fce23f440a2852f1f50cbb(
    *,
    mlflow_resource_arn: builtins.str,
    mlflow_experiment_name: typing.Optional[builtins.str] = None,
    mlflow_run_name: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7948c9a6ec59163688ecd5feb28fa7d4deb583545c3a70f6a60cc12a504501a8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__396d55dcd557b3ea13c13267b7fb28dfd046c83b244363fcd77973df2296f603(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b77dccf23db2e6e20dedc39895f6daa09d872f9e43115a74553caca67e2f45ef(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobMlflowConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__844d37c922fca6bc88496da1ef0ead8d0cbddfe50caf8c1aeda0faf412019ff6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2f541c25ea3e5d6f3a9a5f730c9d203d50a1ad62bcb9a3e9c630f4d6bdcde1bd(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0cdf129047283d994ea589f05fc882b8f3a6ecc9d48287a21c208f1228643fb5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf185b7ef8a1f60badd34cbcb5eb6120a07c5d78902dbe6fcfce31d5a0022140(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eed540cce5ec15c803664df930f9fcb20f9d22ae0a43d28b5e0e54f3726da551(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobMlflowConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__09f3b696db0baefd6440a6da3dbc36fb5cee3ee296b3b4630a58d348c1469ff7(
    *,
    model_package_group_arn: builtins.str,
    source_model_package_arn: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__72b86424a5da0c73ff0bd76016665c21a36008d566ade308e6f788d153d80bb3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__65762127ef83eb746068aaf337bddc03be9be5b70790d750bfb51b111931d827(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__74f13f822115164b1ea01eeb6343e72ffaa1b72f45104560e2d80d5c86dfdf40(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobModelPackageConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56b0240b961b9ecdffc706244608f9fd6ac8735fd0ead0e5ba5eac9a15f4c936(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7d5f8c24af3d62e262c0cc12b2a562e2c25077b88aa497625bf2816300aa1fde(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a0210b6383c4e5348f04fc176d00af93d776951cdcda0848f4d679689b3cb71(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__890aff8a247d7ca58472f3864ff2b3368e4640410970854ea35d389f92d3e386(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobModelPackageConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4c6764ef3889966001e3847f4f11f97291991dacde8b639af22ca750732b01c4(
    *,
    s3_output_path: builtins.str,
    compression_type: typing.Optional[builtins.str] = None,
    kms_key_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__91154802a09402fe9b2ba9733821a1a771bba74737c6df74a7cc4c676d5a732b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__59469af2e254d0da7257aabdf83a8e237b1efd65baf15142a210ed0f412ddbc3(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__04153f5b16b35a4b646b1e2975c1243e39c219bc33651cd0da0086b4a9791ea3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobOutputDataConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__853b7c032a594fdda3216e6933b85466ef56e08684f764a8467848d06e5331db(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__979200c56fb03fd5823dc378bb2113c54e0a8d606b6120ca74103169268f9ca2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__de2520a51e8542599ccc8c776d59f39f16de3687c9059cbdc980e62a69d73d1e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5cd1945f2e368867e4c5267b57c5532c28d8e5dbda50d189954a1440ef3d2433(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__954113b65cb79c50f03005778d7c5c18922860579ff566f9cd2e7c6dcef380dd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobOutputDataConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11938b36b9285ab56b5b2c9e7cad29310ac46d5ccaf5b8acde196353ea02691c(
    *,
    disable_profiler: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    profiling_interval_in_milliseconds: typing.Optional[jsii.Number] = None,
    profiling_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    s3_output_path: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9b4dfa647fc07c0fee15351ea3f7616550918e98b75b82d2a43a759bbad72340(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__abb27834a82a0fc5da483e6bd1d60bb65e7b7adfddbb3ccf84a018bc8665815a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e908519400f6a6375a60614e27b3606fc58528c5ec949992b9ab421a42dd4956(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobProfilerConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__241780cd455d57c4bdd0c0c7a68ac9dbd1d280eafbc07f656799e32504e7ee5f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bba746489e5446213e4428ad7a6d7bedb1b424d974cd85925c1e736d757a8f90(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__addebac73f45762e6193717af0803a311ff3bc0dd1cc75aaa7bd64989a534a02(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__faa02abf20fc563bb99e5ed38ece4beb775d24b8b4d4b6b5e9e7f42d04cdce97(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b34b71550e0cc2d636613904c543e4cd6df391375144405a559ec9dfa41d163b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__264a3d48c1604a38297df6dff31afd95e723f253efc316ba53f2c4f907069846(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobProfilerConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f637aac53ed3ef2e9a3a9ae47be15bd5856704ceeadb5abaf522515a6423b273(
    *,
    rule_configuration_name: builtins.str,
    rule_evaluator_image: builtins.str,
    instance_type: typing.Optional[builtins.str] = None,
    local_path: typing.Optional[builtins.str] = None,
    rule_parameters: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    s3_output_path: typing.Optional[builtins.str] = None,
    volume_size_in_gb: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__daecc4957449aab3b7615040461c5a298a4c1fac7901fb0cf7b00b6c2f649553(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2d46efc25f60db2e00eab94ccdb8179df6eb7e56b8aeee220af31fe0f4657dc(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d96600e3b57783e7cc610cd5ec9d8a2aec319beaa1289da4c21a6aae9c11222(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobProfilerRuleConfigurations]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__af798d105d1818306061d92611fe112c7819fa3d6479d793103d296f65b35961(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c8bd0f1b3e2eaaee3858fe27ecbf3f09637699d80d579192d80de2f302158ba7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1a5dc5ad0450d221721d1e5da554b5c62e71fc2eea7baef134459af192e2a9d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6862ed6bc2d204623c97c8fce07873a1eb2579564b9cf7676ec16eeee6386471(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2571f53d14eec6656df139c5a19be393050aa56c0aa3ea2e17c396cedeb8d224(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8b034406caf4b3377785630a0525ed1683ace8d80e9b304c74c8b739ee87be43(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a70708d6ef7941e6fd6c197e187eeac07aa5815f1682c47dfa56dcb89f706967(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__edb0511789ac4010c5be810c37708e79906d4cc2db8a8fae688489fe22a9363d(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93d248e042fb7d9317409ea705bc110c240be8006ff43e41639eb62b31755210(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobProfilerRuleConfigurations]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1fdec2c1b3b90176258c6156d51e2cf8acdc8311dff1070f070e4e5c4ad35aba(
    *,
    enable_remote_debug: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f954d8ef83004d3cca39eca2bb6d35f6c6a2061f756cbfb6f5c6c9eb4670eadb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83027e1abd3711f5cffceefcd74346d247087f4109d5566c7d1e3d80964c8089(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__da643451f3f38d7111ee7d235f178886d759b497ca7e36abaf5da1a9e54be1c4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobRemoteDebugConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5487fd51d09a17aac48f565f2103546a31abc80f246e0ad4940f2926acc21c4f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__527d4a0ac306de84df3cd284714d27e62cec5a18e994c6e0835f190cb86249ed(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__64f51f1777eff79801860bddd7726420e72a8009453dbb6cd3bb858eb324f2a1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobRemoteDebugConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__50afc255d7603d70b95b84dc92fb6267f95f2c27ed53f919ac64e88cad8d8c0a(
    *,
    instance_count: typing.Optional[jsii.Number] = None,
    instance_groups: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfigInstanceGroups, typing.Dict[builtins.str, typing.Any]]]]] = None,
    instance_placement_config: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfigInstancePlacementConfig, typing.Dict[builtins.str, typing.Any]]]]] = None,
    instance_type: typing.Optional[builtins.str] = None,
    keep_alive_period_in_seconds: typing.Optional[jsii.Number] = None,
    training_plan_arn: typing.Optional[builtins.str] = None,
    volume_kms_key_id: typing.Optional[builtins.str] = None,
    volume_size_in_gb: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f12aa4f58dbd845e20e6227c2d93c610f9c761ad802c86e0f7451c94fe1e844(
    *,
    instance_count: typing.Optional[jsii.Number] = None,
    instance_group_name: typing.Optional[builtins.str] = None,
    instance_type: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee7563652c46881f8736ea58e2740dc9bf2038a2dbacc12bf0cfd3c83fb0c598(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8766f9a62828a879aa4ae9f5a23bd1f8338ecbb991861d3a1635a514b0942278(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00b1a693352692c83a45bbfa1c9df820b435bbf189b417c49f614444b816f733(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobResourceConfigInstanceGroups]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e88cb4a59c2d96711e120d79927ebb3e118e1d89348b9081890aa002d6dafd94(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb5e711f9d8ad244b05b608865934d4d645e845564ffbebb2317e03d619ab445(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7da196768e2834c13eca735c62313e1e3460d65971a4bc5fbb690772d3277c93(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__deb7de794f25c50afba55131a745466b3807e52ce3165dbd3798ccd5386d9178(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2a1efa03d90a8d243e8223414d226520f0af8429e91b09acd844bd91679cbb39(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobResourceConfigInstanceGroups]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__526059d872124a2a390ca8b3b6b10bd2c027465cef4b9bca963fb4d6309d7039(
    *,
    enable_multiple_jobs: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    placement_specifications: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__922bd1825f39ca5c3caeef2402d30faf0b6f92c17ccc50873763f246d962a559(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f60a7e90b608d996309d60849a0e57a3ffdc9d3237d38936a259a146e9cd66a5(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8bdef4fc6e181a64c0d5fc93f91310053d481bc4ab048968577f077f733ad9b5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobResourceConfigInstancePlacementConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__762753d9f5cac53f1e7978f6ae4159c417ccc69a6cc0c7cf56117e92ec0bfee4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d74596a1b04d1566a750880054f7991735ae2cac49de599e170a46b56d142ea4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f0a8988b933d4b8344358970eed42302cfce1012555146f308d4aafc00949cf9(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cc13b0e0f8a3af567facc886c0fa41cc43fbaee151eb4f93db74f3e5d0e59ed3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobResourceConfigInstancePlacementConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5ef3d7bb94868fa3728bd8b748bf0fe9d1dcb163ebc5a0a439ace98e698378b5(
    *,
    instance_count: typing.Optional[jsii.Number] = None,
    ultra_server_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab59e76be30944705710d2b949ee56aab6c846ca4e296992f3e7f810c7eaff08(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__73929dfd48e7d17c1ee17e34b5309b67c2dc406828a2b40aaeabfce9c8047d0c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d3d04a5626e43e60881a68d742fd557a62d4680d4dc4e210b5e94610adae63eb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f82d0bd314961e5ba82f1d12bf3c9f9cf9303d978f32c49788abb5cca21a2db2(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bb144ea01f99e688fe1a26c7e45780f9c834bf3ad9bd5e941d87717cca9b6c09(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d7bf44a48d5b2cea10380d43570eec68a0214618786c819c05d75a1331d6faf(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf052edfb162a1252ebd14bc8d5f59b2bff1f5132630bb3ce0f47f9d71b1e790(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobResourceConfigInstancePlacementConfigPlacementSpecifications]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f41536d9900f19837aec4f4fb9cfbbcecca15ec3c56a3d28c6cda5c496f11d3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d2c2bde499e2d06d0982c3aed028faae4b11ea95e880a599a8b643c7224af211(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__919053ec3147be85f9c41ce6975591c482ef8050957bdc8e0c053919bb86835f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobResourceConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4715cf174d7c5a0a1d68ce12268c1f53af3f8060d2398010dcb8d98a2cf689b5(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d69ed93032a7d4b3ce2aee1433dfac22b662ab811ccbe3734639c8008ae4b6f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfigInstanceGroups, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9cc1cd8e25ddafad6ac5347162b16e88c73962d258197be33c99391740bf6070(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[SagemakerTrainingJobResourceConfigInstancePlacementConfig, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b72a1107fdf04a6b3b7a9d0849e6a94dd539982ff6fcd19f1ce1de307a1cebf9(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__84446fd4ca64ef70711d55038c466e86225a0c71f07199592305a9a09dd06236(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c49171d3e9b38135f907dc7d9546aa8bdddba68afa803cc3b17238ee78b8282(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eb03921cb99042b8bc1c5991095e3c48820388abd034d770d160b7c60fff0431(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca5293f5b72b9cdc28b5a04018874ec18c01c47934f23984b7258f2da3fe74a6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dbcb254eae4df8fc293f7806866c79152019c42a5ec623661c84a5de3915c9bf(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14f34697404047aa7a01647fca1da967894f0f0843baa4d294f503fd7236be95(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobResourceConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7791829756a2bfeaf3ba53dbc03f0384b53b26ec052ad06a2d35cf1c312cc76(
    *,
    maximum_retry_attempts: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6f03feacb885e47d1c3034b99f8b78d1d55843e00adb358df0d2324016492216(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__031c1164af0836669c5989c4200744bd9f5c250a03df195a94eca17392563648(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9b9013bef60efe18a8982b7274bf8eceab28794d428aca25208d1f2f6d16efb1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobRetryStrategy]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4c9f0b0185b2d8163858e6722c18486b8f09eed532ba9c5ad503090030554434(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd17c283bb5d6e6f2e98ab26a318449500b4c865740d6e8fe94dff784159514b(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2bdaa5bddf7d8e27b651eb422982350eb7262c2b7e1bd853414facecb6dab2c9(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobRetryStrategy]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c22c6641d9c7c4df1c68c6beeb2e277d3e912aa983345c58707006342f8006d(
    *,
    base_model_arn: builtins.str,
    job_type: builtins.str,
    accept_eula: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    customization_technique: typing.Optional[builtins.str] = None,
    evaluation_type: typing.Optional[builtins.str] = None,
    evaluator_arn: typing.Optional[builtins.str] = None,
    peft: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__53db9687faade265011a55238c1ce0143ba3416f9c2a294f13da1fec17d2f12d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b1c273fb6984d01c2398be573298b568611372e404f455fde05e22336dae4d7b(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0821377d447505adae7d6251800e300a854509080c555ce3629a6830d3be9cf4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobServerlessJobConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1377959c1952604cabfc7843c17ac5c399fb1798a7239737ee494b4c5c3d12ff(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__19f4ace1acf52027922b0ee077d9fb69e8161888fc0831dd5ef87a2d6151f223(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__68aec8190b71ad13ff917465e30c2656e5bce6f88c227c2cc9fd41457b1f8593(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a45e6e2c80b4f880fe99fd05464ce4a93865c38008f5d8728cb6ea6ab51c20c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d5cd39422e726ed666f04ac409afd3e2895f984bc68309dfab26cde714928a4a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__87ef741adb5dd5d40436d6e9c77a68988be8ae290120ec639cc6b119b30b012b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__346764f4cfa612c5622907c26baede1a4c4d652cdd4940bfeef7256c88c037c1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4ba044acf934f5eaa08e2195cab8cc20f32fe54b565b4a41a53a838dece91318(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0e9588d9ea36896c140d81da0066c1af1ec39bdaa90d57f9732de440275e1e5e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobServerlessJobConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__db8ed5aa6f84645dff5cf8cce3588c123a5b2f344a8af8264076e6fa29fb8e8d(
    *,
    enable_session_tag_chaining: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2e9d174318a84e1e99905137b685ab71f966b20417dc653f40499107d6fe229(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__41223b1c0130cd86aed387a3adecdaa3746879efabec3988af94b2db08431c8e(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__baf3874b65a00a8efd734cced619a70a8a9c059ed07f8f7aebc94a84734c51bd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobSessionChainingConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d65bdb076c418813a0c0480c7a3e51bd0b280188437f707e4237f3de6e0cd2aa(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b7ddb832d6c0255b9937d0d2531d47f44128a7e6ee8ed801a1e5fd9bb0c4353(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c1c5d2b94c239934ae92b0da58f3270bd082b60fc228fc614fe103eced5a7e63(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobSessionChainingConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6a30f8908e1e5561a654ad1efa52f1fd142970b8e796b0094e78595702c5f457(
    *,
    max_pending_time_in_seconds: typing.Optional[jsii.Number] = None,
    max_runtime_in_seconds: typing.Optional[jsii.Number] = None,
    max_wait_time_in_seconds: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__59c8e824c955ea41cd912bd14f23a0f6af37ed205c46299387bc1620a45aeb21(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d9ef50eabdb1970b93a80593b686ba62cd58727c517fcf8b33b46af0c767740(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__570778cab58a617ad3ac98da1d5df9c34f68424ff102a38d5d2eab3b376db42f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobStoppingCondition]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c434e3f99d8a6fa8237fcbbf2227c1785a2aa157584b5cb3428a07df4a20390b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f2e9b1561530ea2ec504483df31ea31e0bcce3ac286d1ce1e665a0c6ff3f94a(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__53d248e96c3648a3ea18fa300834dca3d29564a13113d8dc458498ec8b905cea(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__27c57e2428689138ebe4ab655faed1bede232e0be03b1a0bf81d464e28dcc174(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c1764cd7bc76d0ec3d317bcd5dad605902edb245fedd27952c145864c32c183d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobStoppingCondition]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__673d5511f22ade7dea5a86651dcf22cb8a0c86e6904bf89821e1599a5ad9ed24(
    *,
    s3_output_path: builtins.str,
    local_path: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b74fc3497c706f1ad20355d070881bb1a9fdb73085d57c29fd9386e40887501b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83e8119f201473a580204af0dc66b17d2fe8847a0b738265b7f8f417c7519724(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c9e66cead57094b20bed5a224eddac1140d1c0d3fe28aa2c30e2ffe24c582915(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobTensorBoardOutputConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__29d55d0bdeaccc20edbabdc355f69523c37a1570bcfc809a48d24c5f58b9dec6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__570a2c8593369943e67d85ffc4fb31fec2e5e2b6657beb4df811939dd854abd8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bebb010fd4bb8a34835e1c1287df55d86f092b1995c06110a92307813c0bbace(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c0648041db82b595d8d01010a4f0d31ab9328ef51bb1b6611eb61a258ce4a49(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobTensorBoardOutputConfig]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__90b94a392295c0e2ff8ede8aabeb527943d6d87623efffea32d713c9364548ee(
    *,
    create: typing.Optional[builtins.str] = None,
    delete: typing.Optional[builtins.str] = None,
    update: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf83255fbfd517e7699e31972941f52cda89eec615280e3a2f822e4b6dab47d9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d4656a7b16d654be22e40846b7e7409d6d0b2ea5b41b58d8efebf01788eed4f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0d395b0c9af01dd3cfc1aed545c670cc0c22ac296f74cebe6772721f0dde31be(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02e845d00443a7a5c4840d17d9ae0657b79faef97184e51354f5b5cb8a77f5a2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c7b6ba460a461c3269848238abd6a4e7f670f42b91580c7be389350c08de0e1b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobTimeouts]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__202691cd1c56bcfa4762a1b9868c39dd6414adc55460b6bb15bf29ec48dc6f45(
    *,
    security_group_ids: typing.Sequence[builtins.str],
    subnets: typing.Sequence[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d090fac7f41123dd8055b49e3c6c134ece8b76d1c83925cb191b893f8c240fee(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63daa69d1edf5b1b0f1be9aaac463f88cd4128881fad08d695926cbbb94978e0(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7e39848658f5dbbf67d5cc141e7d10e1094f8ffc6f1da0ebed9899c8b15098e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[SagemakerTrainingJobVpcConfig]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b137c46cb46bcef303c8025412412d6007d063ea68daf2b05d523d7ed6e54ce(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7c61f06d6766e6204a0f00aa6ef9bcf892266794614fe87939ef870588fda886(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b0a8642c919302ef4458866c60d36ef1deb68bb0690c25ef9e739bc0ed253228(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e0449e8fa6a5c3b7da7c37cb87332728c8478b46d52347425135f991a5a4cba2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, SagemakerTrainingJobVpcConfig]],
) -> None:
    """Type checking stubs"""
    pass
