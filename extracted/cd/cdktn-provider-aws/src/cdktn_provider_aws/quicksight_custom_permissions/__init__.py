r'''
# `aws_quicksight_custom_permissions`

Refer to the Terraform Registry for docs: [`aws_quicksight_custom_permissions`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions).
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


class QuicksightCustomPermissions(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.quicksightCustomPermissions.QuicksightCustomPermissions",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions aws_quicksight_custom_permissions}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        custom_permissions_name: builtins.str,
        aws_account_id: typing.Optional[builtins.str] = None,
        capabilities: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["QuicksightCustomPermissionsCapabilities", typing.Dict[builtins.str, typing.Any]]]]] = None,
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
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions aws_quicksight_custom_permissions} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param custom_permissions_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#custom_permissions_name QuicksightCustomPermissions#custom_permissions_name}.
        :param aws_account_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#aws_account_id QuicksightCustomPermissions#aws_account_id}.
        :param capabilities: capabilities block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#capabilities QuicksightCustomPermissions#capabilities}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#region QuicksightCustomPermissions#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#tags QuicksightCustomPermissions#tags}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fe9e5ebcd48263d2726be7eab91b442a6c1ce8a3464307a7c0614df145bb2cb3)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = QuicksightCustomPermissionsConfig(
            custom_permissions_name=custom_permissions_name,
            aws_account_id=aws_account_id,
            capabilities=capabilities,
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
        '''Generates CDKTN code for importing a QuicksightCustomPermissions resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the QuicksightCustomPermissions to import.
        :param import_from_id: The id of the existing QuicksightCustomPermissions that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the QuicksightCustomPermissions to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f12646da2a382648bbd1fa1401a92b8d884f13dcee21735930dbc18a47b47ca)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putCapabilities")
    def put_capabilities(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["QuicksightCustomPermissionsCapabilities", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__129d6f10dd453256ae26e85a78c41d78718f28cab721ed04dc5c94bf2cc42adf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCapabilities", [value]))

    @jsii.member(jsii_name="resetAwsAccountId")
    def reset_aws_account_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAwsAccountId", []))

    @jsii.member(jsii_name="resetCapabilities")
    def reset_capabilities(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCapabilities", []))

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
    @jsii.member(jsii_name="capabilities")
    def capabilities(self) -> "QuicksightCustomPermissionsCapabilitiesList":
        return typing.cast("QuicksightCustomPermissionsCapabilitiesList", jsii.get(self, "capabilities"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="awsAccountIdInput")
    def aws_account_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "awsAccountIdInput"))

    @builtins.property
    @jsii.member(jsii_name="capabilitiesInput")
    def capabilities_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["QuicksightCustomPermissionsCapabilities"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["QuicksightCustomPermissionsCapabilities"]]], jsii.get(self, "capabilitiesInput"))

    @builtins.property
    @jsii.member(jsii_name="customPermissionsNameInput")
    def custom_permissions_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "customPermissionsNameInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="awsAccountId")
    def aws_account_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "awsAccountId"))

    @aws_account_id.setter
    def aws_account_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__96dc1cd1383927910fbbc866b8c82983b35bdd5be381c8f5cad240bae2061332)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "awsAccountId", value)

    @builtins.property
    @jsii.member(jsii_name="customPermissionsName")
    def custom_permissions_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "customPermissionsName"))

    @custom_permissions_name.setter
    def custom_permissions_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7320adfee75d25a1e5def67d07408e55a45bb23e61e99b2dbe7c6eced3766565)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "customPermissionsName", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__369165995b13078d4ae36aac3c6f832896e88b1b46069ed5f817d208e73f731e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ef84a20fa9048084a24f04da7725cb065fc1e185276eb815973bc5428fd55be0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.quicksightCustomPermissions.QuicksightCustomPermissionsCapabilities",
    jsii_struct_bases=[],
    name_mapping={
        "action": "action",
        "add_or_run_anomaly_detection_for_analyses": "addOrRunAnomalyDetectionForAnalyses",
        "analysis": "analysis",
        "automate": "automate",
        "chat_agent": "chatAgent",
        "create_and_update_dashboard_email_reports": "createAndUpdateDashboardEmailReports",
        "create_and_update_datasets": "createAndUpdateDatasets",
        "create_and_update_data_sources": "createAndUpdateDataSources",
        "create_and_update_themes": "createAndUpdateThemes",
        "create_and_update_threshold_alerts": "createAndUpdateThresholdAlerts",
        "create_chat_agents": "createChatAgents",
        "create_shared_folders": "createSharedFolders",
        "create_spice_dataset": "createSpiceDataset",
        "dashboard": "dashboard",
        "export_to_csv": "exportToCsv",
        "export_to_csv_in_scheduled_reports": "exportToCsvInScheduledReports",
        "export_to_excel": "exportToExcel",
        "export_to_excel_in_scheduled_reports": "exportToExcelInScheduledReports",
        "export_to_pdf": "exportToPdf",
        "export_to_pdf_in_scheduled_reports": "exportToPdfInScheduledReports",
        "flow": "flow",
        "include_content_in_scheduled_reports_email": "includeContentInScheduledReportsEmail",
        "knowledge_base": "knowledgeBase",
        "perform_flow_ui_task": "performFlowUiTask",
        "print_reports": "printReports",
        "publish_without_approval": "publishWithoutApproval",
        "rename_shared_folders": "renameSharedFolders",
        "research": "research",
        "share_analyses": "shareAnalyses",
        "share_dashboards": "shareDashboards",
        "share_datasets": "shareDatasets",
        "share_data_sources": "shareDataSources",
        "space": "space",
        "subscribe_dashboard_email_reports": "subscribeDashboardEmailReports",
        "use_agent_web_search": "useAgentWebSearch",
        "use_bedrock_models": "useBedrockModels",
        "view_account_spice_capacity": "viewAccountSpiceCapacity",
    },
)
class QuicksightCustomPermissionsCapabilities:
    def __init__(
        self,
        *,
        action: typing.Optional[builtins.str] = None,
        add_or_run_anomaly_detection_for_analyses: typing.Optional[builtins.str] = None,
        analysis: typing.Optional[builtins.str] = None,
        automate: typing.Optional[builtins.str] = None,
        chat_agent: typing.Optional[builtins.str] = None,
        create_and_update_dashboard_email_reports: typing.Optional[builtins.str] = None,
        create_and_update_datasets: typing.Optional[builtins.str] = None,
        create_and_update_data_sources: typing.Optional[builtins.str] = None,
        create_and_update_themes: typing.Optional[builtins.str] = None,
        create_and_update_threshold_alerts: typing.Optional[builtins.str] = None,
        create_chat_agents: typing.Optional[builtins.str] = None,
        create_shared_folders: typing.Optional[builtins.str] = None,
        create_spice_dataset: typing.Optional[builtins.str] = None,
        dashboard: typing.Optional[builtins.str] = None,
        export_to_csv: typing.Optional[builtins.str] = None,
        export_to_csv_in_scheduled_reports: typing.Optional[builtins.str] = None,
        export_to_excel: typing.Optional[builtins.str] = None,
        export_to_excel_in_scheduled_reports: typing.Optional[builtins.str] = None,
        export_to_pdf: typing.Optional[builtins.str] = None,
        export_to_pdf_in_scheduled_reports: typing.Optional[builtins.str] = None,
        flow: typing.Optional[builtins.str] = None,
        include_content_in_scheduled_reports_email: typing.Optional[builtins.str] = None,
        knowledge_base: typing.Optional[builtins.str] = None,
        perform_flow_ui_task: typing.Optional[builtins.str] = None,
        print_reports: typing.Optional[builtins.str] = None,
        publish_without_approval: typing.Optional[builtins.str] = None,
        rename_shared_folders: typing.Optional[builtins.str] = None,
        research: typing.Optional[builtins.str] = None,
        share_analyses: typing.Optional[builtins.str] = None,
        share_dashboards: typing.Optional[builtins.str] = None,
        share_datasets: typing.Optional[builtins.str] = None,
        share_data_sources: typing.Optional[builtins.str] = None,
        space: typing.Optional[builtins.str] = None,
        subscribe_dashboard_email_reports: typing.Optional[builtins.str] = None,
        use_agent_web_search: typing.Optional[builtins.str] = None,
        use_bedrock_models: typing.Optional[builtins.str] = None,
        view_account_spice_capacity: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param action: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#action QuicksightCustomPermissions#action}.
        :param add_or_run_anomaly_detection_for_analyses: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#add_or_run_anomaly_detection_for_analyses QuicksightCustomPermissions#add_or_run_anomaly_detection_for_analyses}.
        :param analysis: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#analysis QuicksightCustomPermissions#analysis}.
        :param automate: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#automate QuicksightCustomPermissions#automate}.
        :param chat_agent: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#chat_agent QuicksightCustomPermissions#chat_agent}.
        :param create_and_update_dashboard_email_reports: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_dashboard_email_reports QuicksightCustomPermissions#create_and_update_dashboard_email_reports}.
        :param create_and_update_datasets: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_datasets QuicksightCustomPermissions#create_and_update_datasets}.
        :param create_and_update_data_sources: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_data_sources QuicksightCustomPermissions#create_and_update_data_sources}.
        :param create_and_update_themes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_themes QuicksightCustomPermissions#create_and_update_themes}.
        :param create_and_update_threshold_alerts: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_threshold_alerts QuicksightCustomPermissions#create_and_update_threshold_alerts}.
        :param create_chat_agents: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_chat_agents QuicksightCustomPermissions#create_chat_agents}.
        :param create_shared_folders: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_shared_folders QuicksightCustomPermissions#create_shared_folders}.
        :param create_spice_dataset: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_spice_dataset QuicksightCustomPermissions#create_spice_dataset}.
        :param dashboard: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#dashboard QuicksightCustomPermissions#dashboard}.
        :param export_to_csv: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_csv QuicksightCustomPermissions#export_to_csv}.
        :param export_to_csv_in_scheduled_reports: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_csv_in_scheduled_reports QuicksightCustomPermissions#export_to_csv_in_scheduled_reports}.
        :param export_to_excel: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_excel QuicksightCustomPermissions#export_to_excel}.
        :param export_to_excel_in_scheduled_reports: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_excel_in_scheduled_reports QuicksightCustomPermissions#export_to_excel_in_scheduled_reports}.
        :param export_to_pdf: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_pdf QuicksightCustomPermissions#export_to_pdf}.
        :param export_to_pdf_in_scheduled_reports: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_pdf_in_scheduled_reports QuicksightCustomPermissions#export_to_pdf_in_scheduled_reports}.
        :param flow: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#flow QuicksightCustomPermissions#flow}.
        :param include_content_in_scheduled_reports_email: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#include_content_in_scheduled_reports_email QuicksightCustomPermissions#include_content_in_scheduled_reports_email}.
        :param knowledge_base: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#knowledge_base QuicksightCustomPermissions#knowledge_base}.
        :param perform_flow_ui_task: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#perform_flow_ui_task QuicksightCustomPermissions#perform_flow_ui_task}.
        :param print_reports: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#print_reports QuicksightCustomPermissions#print_reports}.
        :param publish_without_approval: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#publish_without_approval QuicksightCustomPermissions#publish_without_approval}.
        :param rename_shared_folders: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#rename_shared_folders QuicksightCustomPermissions#rename_shared_folders}.
        :param research: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#research QuicksightCustomPermissions#research}.
        :param share_analyses: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_analyses QuicksightCustomPermissions#share_analyses}.
        :param share_dashboards: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_dashboards QuicksightCustomPermissions#share_dashboards}.
        :param share_datasets: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_datasets QuicksightCustomPermissions#share_datasets}.
        :param share_data_sources: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_data_sources QuicksightCustomPermissions#share_data_sources}.
        :param space: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#space QuicksightCustomPermissions#space}.
        :param subscribe_dashboard_email_reports: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#subscribe_dashboard_email_reports QuicksightCustomPermissions#subscribe_dashboard_email_reports}.
        :param use_agent_web_search: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#use_agent_web_search QuicksightCustomPermissions#use_agent_web_search}.
        :param use_bedrock_models: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#use_bedrock_models QuicksightCustomPermissions#use_bedrock_models}.
        :param view_account_spice_capacity: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#view_account_spice_capacity QuicksightCustomPermissions#view_account_spice_capacity}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9435ff4755d944b839a31a5a5f4cf35cf2c7c866877048fd09e607c6d8063c49)
            check_type(argname="argument action", value=action, expected_type=type_hints["action"])
            check_type(argname="argument add_or_run_anomaly_detection_for_analyses", value=add_or_run_anomaly_detection_for_analyses, expected_type=type_hints["add_or_run_anomaly_detection_for_analyses"])
            check_type(argname="argument analysis", value=analysis, expected_type=type_hints["analysis"])
            check_type(argname="argument automate", value=automate, expected_type=type_hints["automate"])
            check_type(argname="argument chat_agent", value=chat_agent, expected_type=type_hints["chat_agent"])
            check_type(argname="argument create_and_update_dashboard_email_reports", value=create_and_update_dashboard_email_reports, expected_type=type_hints["create_and_update_dashboard_email_reports"])
            check_type(argname="argument create_and_update_datasets", value=create_and_update_datasets, expected_type=type_hints["create_and_update_datasets"])
            check_type(argname="argument create_and_update_data_sources", value=create_and_update_data_sources, expected_type=type_hints["create_and_update_data_sources"])
            check_type(argname="argument create_and_update_themes", value=create_and_update_themes, expected_type=type_hints["create_and_update_themes"])
            check_type(argname="argument create_and_update_threshold_alerts", value=create_and_update_threshold_alerts, expected_type=type_hints["create_and_update_threshold_alerts"])
            check_type(argname="argument create_chat_agents", value=create_chat_agents, expected_type=type_hints["create_chat_agents"])
            check_type(argname="argument create_shared_folders", value=create_shared_folders, expected_type=type_hints["create_shared_folders"])
            check_type(argname="argument create_spice_dataset", value=create_spice_dataset, expected_type=type_hints["create_spice_dataset"])
            check_type(argname="argument dashboard", value=dashboard, expected_type=type_hints["dashboard"])
            check_type(argname="argument export_to_csv", value=export_to_csv, expected_type=type_hints["export_to_csv"])
            check_type(argname="argument export_to_csv_in_scheduled_reports", value=export_to_csv_in_scheduled_reports, expected_type=type_hints["export_to_csv_in_scheduled_reports"])
            check_type(argname="argument export_to_excel", value=export_to_excel, expected_type=type_hints["export_to_excel"])
            check_type(argname="argument export_to_excel_in_scheduled_reports", value=export_to_excel_in_scheduled_reports, expected_type=type_hints["export_to_excel_in_scheduled_reports"])
            check_type(argname="argument export_to_pdf", value=export_to_pdf, expected_type=type_hints["export_to_pdf"])
            check_type(argname="argument export_to_pdf_in_scheduled_reports", value=export_to_pdf_in_scheduled_reports, expected_type=type_hints["export_to_pdf_in_scheduled_reports"])
            check_type(argname="argument flow", value=flow, expected_type=type_hints["flow"])
            check_type(argname="argument include_content_in_scheduled_reports_email", value=include_content_in_scheduled_reports_email, expected_type=type_hints["include_content_in_scheduled_reports_email"])
            check_type(argname="argument knowledge_base", value=knowledge_base, expected_type=type_hints["knowledge_base"])
            check_type(argname="argument perform_flow_ui_task", value=perform_flow_ui_task, expected_type=type_hints["perform_flow_ui_task"])
            check_type(argname="argument print_reports", value=print_reports, expected_type=type_hints["print_reports"])
            check_type(argname="argument publish_without_approval", value=publish_without_approval, expected_type=type_hints["publish_without_approval"])
            check_type(argname="argument rename_shared_folders", value=rename_shared_folders, expected_type=type_hints["rename_shared_folders"])
            check_type(argname="argument research", value=research, expected_type=type_hints["research"])
            check_type(argname="argument share_analyses", value=share_analyses, expected_type=type_hints["share_analyses"])
            check_type(argname="argument share_dashboards", value=share_dashboards, expected_type=type_hints["share_dashboards"])
            check_type(argname="argument share_datasets", value=share_datasets, expected_type=type_hints["share_datasets"])
            check_type(argname="argument share_data_sources", value=share_data_sources, expected_type=type_hints["share_data_sources"])
            check_type(argname="argument space", value=space, expected_type=type_hints["space"])
            check_type(argname="argument subscribe_dashboard_email_reports", value=subscribe_dashboard_email_reports, expected_type=type_hints["subscribe_dashboard_email_reports"])
            check_type(argname="argument use_agent_web_search", value=use_agent_web_search, expected_type=type_hints["use_agent_web_search"])
            check_type(argname="argument use_bedrock_models", value=use_bedrock_models, expected_type=type_hints["use_bedrock_models"])
            check_type(argname="argument view_account_spice_capacity", value=view_account_spice_capacity, expected_type=type_hints["view_account_spice_capacity"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if action is not None:
            self._values["action"] = action
        if add_or_run_anomaly_detection_for_analyses is not None:
            self._values["add_or_run_anomaly_detection_for_analyses"] = add_or_run_anomaly_detection_for_analyses
        if analysis is not None:
            self._values["analysis"] = analysis
        if automate is not None:
            self._values["automate"] = automate
        if chat_agent is not None:
            self._values["chat_agent"] = chat_agent
        if create_and_update_dashboard_email_reports is not None:
            self._values["create_and_update_dashboard_email_reports"] = create_and_update_dashboard_email_reports
        if create_and_update_datasets is not None:
            self._values["create_and_update_datasets"] = create_and_update_datasets
        if create_and_update_data_sources is not None:
            self._values["create_and_update_data_sources"] = create_and_update_data_sources
        if create_and_update_themes is not None:
            self._values["create_and_update_themes"] = create_and_update_themes
        if create_and_update_threshold_alerts is not None:
            self._values["create_and_update_threshold_alerts"] = create_and_update_threshold_alerts
        if create_chat_agents is not None:
            self._values["create_chat_agents"] = create_chat_agents
        if create_shared_folders is not None:
            self._values["create_shared_folders"] = create_shared_folders
        if create_spice_dataset is not None:
            self._values["create_spice_dataset"] = create_spice_dataset
        if dashboard is not None:
            self._values["dashboard"] = dashboard
        if export_to_csv is not None:
            self._values["export_to_csv"] = export_to_csv
        if export_to_csv_in_scheduled_reports is not None:
            self._values["export_to_csv_in_scheduled_reports"] = export_to_csv_in_scheduled_reports
        if export_to_excel is not None:
            self._values["export_to_excel"] = export_to_excel
        if export_to_excel_in_scheduled_reports is not None:
            self._values["export_to_excel_in_scheduled_reports"] = export_to_excel_in_scheduled_reports
        if export_to_pdf is not None:
            self._values["export_to_pdf"] = export_to_pdf
        if export_to_pdf_in_scheduled_reports is not None:
            self._values["export_to_pdf_in_scheduled_reports"] = export_to_pdf_in_scheduled_reports
        if flow is not None:
            self._values["flow"] = flow
        if include_content_in_scheduled_reports_email is not None:
            self._values["include_content_in_scheduled_reports_email"] = include_content_in_scheduled_reports_email
        if knowledge_base is not None:
            self._values["knowledge_base"] = knowledge_base
        if perform_flow_ui_task is not None:
            self._values["perform_flow_ui_task"] = perform_flow_ui_task
        if print_reports is not None:
            self._values["print_reports"] = print_reports
        if publish_without_approval is not None:
            self._values["publish_without_approval"] = publish_without_approval
        if rename_shared_folders is not None:
            self._values["rename_shared_folders"] = rename_shared_folders
        if research is not None:
            self._values["research"] = research
        if share_analyses is not None:
            self._values["share_analyses"] = share_analyses
        if share_dashboards is not None:
            self._values["share_dashboards"] = share_dashboards
        if share_datasets is not None:
            self._values["share_datasets"] = share_datasets
        if share_data_sources is not None:
            self._values["share_data_sources"] = share_data_sources
        if space is not None:
            self._values["space"] = space
        if subscribe_dashboard_email_reports is not None:
            self._values["subscribe_dashboard_email_reports"] = subscribe_dashboard_email_reports
        if use_agent_web_search is not None:
            self._values["use_agent_web_search"] = use_agent_web_search
        if use_bedrock_models is not None:
            self._values["use_bedrock_models"] = use_bedrock_models
        if view_account_spice_capacity is not None:
            self._values["view_account_spice_capacity"] = view_account_spice_capacity

    @builtins.property
    def action(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#action QuicksightCustomPermissions#action}.'''
        result = self._values.get("action")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def add_or_run_anomaly_detection_for_analyses(
        self,
    ) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#add_or_run_anomaly_detection_for_analyses QuicksightCustomPermissions#add_or_run_anomaly_detection_for_analyses}.'''
        result = self._values.get("add_or_run_anomaly_detection_for_analyses")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def analysis(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#analysis QuicksightCustomPermissions#analysis}.'''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def automate(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#automate QuicksightCustomPermissions#automate}.'''
        result = self._values.get("automate")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def chat_agent(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#chat_agent QuicksightCustomPermissions#chat_agent}.'''
        result = self._values.get("chat_agent")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_and_update_dashboard_email_reports(
        self,
    ) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_dashboard_email_reports QuicksightCustomPermissions#create_and_update_dashboard_email_reports}.'''
        result = self._values.get("create_and_update_dashboard_email_reports")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_and_update_datasets(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_datasets QuicksightCustomPermissions#create_and_update_datasets}.'''
        result = self._values.get("create_and_update_datasets")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_and_update_data_sources(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_data_sources QuicksightCustomPermissions#create_and_update_data_sources}.'''
        result = self._values.get("create_and_update_data_sources")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_and_update_themes(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_themes QuicksightCustomPermissions#create_and_update_themes}.'''
        result = self._values.get("create_and_update_themes")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_and_update_threshold_alerts(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_and_update_threshold_alerts QuicksightCustomPermissions#create_and_update_threshold_alerts}.'''
        result = self._values.get("create_and_update_threshold_alerts")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_chat_agents(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_chat_agents QuicksightCustomPermissions#create_chat_agents}.'''
        result = self._values.get("create_chat_agents")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_shared_folders(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_shared_folders QuicksightCustomPermissions#create_shared_folders}.'''
        result = self._values.get("create_shared_folders")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def create_spice_dataset(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#create_spice_dataset QuicksightCustomPermissions#create_spice_dataset}.'''
        result = self._values.get("create_spice_dataset")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def dashboard(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#dashboard QuicksightCustomPermissions#dashboard}.'''
        result = self._values.get("dashboard")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def export_to_csv(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_csv QuicksightCustomPermissions#export_to_csv}.'''
        result = self._values.get("export_to_csv")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def export_to_csv_in_scheduled_reports(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_csv_in_scheduled_reports QuicksightCustomPermissions#export_to_csv_in_scheduled_reports}.'''
        result = self._values.get("export_to_csv_in_scheduled_reports")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def export_to_excel(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_excel QuicksightCustomPermissions#export_to_excel}.'''
        result = self._values.get("export_to_excel")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def export_to_excel_in_scheduled_reports(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_excel_in_scheduled_reports QuicksightCustomPermissions#export_to_excel_in_scheduled_reports}.'''
        result = self._values.get("export_to_excel_in_scheduled_reports")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def export_to_pdf(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_pdf QuicksightCustomPermissions#export_to_pdf}.'''
        result = self._values.get("export_to_pdf")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def export_to_pdf_in_scheduled_reports(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#export_to_pdf_in_scheduled_reports QuicksightCustomPermissions#export_to_pdf_in_scheduled_reports}.'''
        result = self._values.get("export_to_pdf_in_scheduled_reports")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def flow(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#flow QuicksightCustomPermissions#flow}.'''
        result = self._values.get("flow")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def include_content_in_scheduled_reports_email(
        self,
    ) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#include_content_in_scheduled_reports_email QuicksightCustomPermissions#include_content_in_scheduled_reports_email}.'''
        result = self._values.get("include_content_in_scheduled_reports_email")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def knowledge_base(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#knowledge_base QuicksightCustomPermissions#knowledge_base}.'''
        result = self._values.get("knowledge_base")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def perform_flow_ui_task(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#perform_flow_ui_task QuicksightCustomPermissions#perform_flow_ui_task}.'''
        result = self._values.get("perform_flow_ui_task")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def print_reports(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#print_reports QuicksightCustomPermissions#print_reports}.'''
        result = self._values.get("print_reports")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def publish_without_approval(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#publish_without_approval QuicksightCustomPermissions#publish_without_approval}.'''
        result = self._values.get("publish_without_approval")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def rename_shared_folders(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#rename_shared_folders QuicksightCustomPermissions#rename_shared_folders}.'''
        result = self._values.get("rename_shared_folders")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def research(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#research QuicksightCustomPermissions#research}.'''
        result = self._values.get("research")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def share_analyses(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_analyses QuicksightCustomPermissions#share_analyses}.'''
        result = self._values.get("share_analyses")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def share_dashboards(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_dashboards QuicksightCustomPermissions#share_dashboards}.'''
        result = self._values.get("share_dashboards")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def share_datasets(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_datasets QuicksightCustomPermissions#share_datasets}.'''
        result = self._values.get("share_datasets")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def share_data_sources(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#share_data_sources QuicksightCustomPermissions#share_data_sources}.'''
        result = self._values.get("share_data_sources")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def space(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#space QuicksightCustomPermissions#space}.'''
        result = self._values.get("space")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def subscribe_dashboard_email_reports(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#subscribe_dashboard_email_reports QuicksightCustomPermissions#subscribe_dashboard_email_reports}.'''
        result = self._values.get("subscribe_dashboard_email_reports")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def use_agent_web_search(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#use_agent_web_search QuicksightCustomPermissions#use_agent_web_search}.'''
        result = self._values.get("use_agent_web_search")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def use_bedrock_models(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#use_bedrock_models QuicksightCustomPermissions#use_bedrock_models}.'''
        result = self._values.get("use_bedrock_models")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def view_account_spice_capacity(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#view_account_spice_capacity QuicksightCustomPermissions#view_account_spice_capacity}.'''
        result = self._values.get("view_account_spice_capacity")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "QuicksightCustomPermissionsCapabilities(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class QuicksightCustomPermissionsCapabilitiesList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.quicksightCustomPermissions.QuicksightCustomPermissionsCapabilitiesList",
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
            type_hints = cached_type_hints(_typecheckingstub__13a5495de346a5028bcd1c8ae8300b4abc0bd702ddbfce72cd4b537e8d49e4e4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "QuicksightCustomPermissionsCapabilitiesOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0698f1057a99f1db4f2eea6b6b0bb9251cce19c4f97314f00f2005292c7e3d36)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("QuicksightCustomPermissionsCapabilitiesOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["QuicksightCustomPermissionsCapabilities"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["QuicksightCustomPermissionsCapabilities"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["QuicksightCustomPermissionsCapabilities"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c9e661651eecda5f7d5db493aa6b394a80a5372575bd6b18f00f828efd5bce8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class QuicksightCustomPermissionsCapabilitiesOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.quicksightCustomPermissions.QuicksightCustomPermissionsCapabilitiesOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__3ecefb1c01efc48b3b9978abd4c13a2b51b648357866d0a7b92867d1ee0e9b8e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetAction")
    def reset_action(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAction", []))

    @jsii.member(jsii_name="resetAddOrRunAnomalyDetectionForAnalyses")
    def reset_add_or_run_anomaly_detection_for_analyses(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAddOrRunAnomalyDetectionForAnalyses", []))

    @jsii.member(jsii_name="resetAnalysis")
    def reset_analysis(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAnalysis", []))

    @jsii.member(jsii_name="resetAutomate")
    def reset_automate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAutomate", []))

    @jsii.member(jsii_name="resetChatAgent")
    def reset_chat_agent(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetChatAgent", []))

    @jsii.member(jsii_name="resetCreateAndUpdateDashboardEmailReports")
    def reset_create_and_update_dashboard_email_reports(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateAndUpdateDashboardEmailReports", []))

    @jsii.member(jsii_name="resetCreateAndUpdateDatasets")
    def reset_create_and_update_datasets(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateAndUpdateDatasets", []))

    @jsii.member(jsii_name="resetCreateAndUpdateDataSources")
    def reset_create_and_update_data_sources(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateAndUpdateDataSources", []))

    @jsii.member(jsii_name="resetCreateAndUpdateThemes")
    def reset_create_and_update_themes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateAndUpdateThemes", []))

    @jsii.member(jsii_name="resetCreateAndUpdateThresholdAlerts")
    def reset_create_and_update_threshold_alerts(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateAndUpdateThresholdAlerts", []))

    @jsii.member(jsii_name="resetCreateChatAgents")
    def reset_create_chat_agents(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateChatAgents", []))

    @jsii.member(jsii_name="resetCreateSharedFolders")
    def reset_create_shared_folders(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateSharedFolders", []))

    @jsii.member(jsii_name="resetCreateSpiceDataset")
    def reset_create_spice_dataset(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateSpiceDataset", []))

    @jsii.member(jsii_name="resetDashboard")
    def reset_dashboard(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDashboard", []))

    @jsii.member(jsii_name="resetExportToCsv")
    def reset_export_to_csv(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExportToCsv", []))

    @jsii.member(jsii_name="resetExportToCsvInScheduledReports")
    def reset_export_to_csv_in_scheduled_reports(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExportToCsvInScheduledReports", []))

    @jsii.member(jsii_name="resetExportToExcel")
    def reset_export_to_excel(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExportToExcel", []))

    @jsii.member(jsii_name="resetExportToExcelInScheduledReports")
    def reset_export_to_excel_in_scheduled_reports(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExportToExcelInScheduledReports", []))

    @jsii.member(jsii_name="resetExportToPdf")
    def reset_export_to_pdf(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExportToPdf", []))

    @jsii.member(jsii_name="resetExportToPdfInScheduledReports")
    def reset_export_to_pdf_in_scheduled_reports(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExportToPdfInScheduledReports", []))

    @jsii.member(jsii_name="resetFlow")
    def reset_flow(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFlow", []))

    @jsii.member(jsii_name="resetIncludeContentInScheduledReportsEmail")
    def reset_include_content_in_scheduled_reports_email(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeContentInScheduledReportsEmail", []))

    @jsii.member(jsii_name="resetKnowledgeBase")
    def reset_knowledge_base(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKnowledgeBase", []))

    @jsii.member(jsii_name="resetPerformFlowUiTask")
    def reset_perform_flow_ui_task(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPerformFlowUiTask", []))

    @jsii.member(jsii_name="resetPrintReports")
    def reset_print_reports(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPrintReports", []))

    @jsii.member(jsii_name="resetPublishWithoutApproval")
    def reset_publish_without_approval(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPublishWithoutApproval", []))

    @jsii.member(jsii_name="resetRenameSharedFolders")
    def reset_rename_shared_folders(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRenameSharedFolders", []))

    @jsii.member(jsii_name="resetResearch")
    def reset_research(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetResearch", []))

    @jsii.member(jsii_name="resetShareAnalyses")
    def reset_share_analyses(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetShareAnalyses", []))

    @jsii.member(jsii_name="resetShareDashboards")
    def reset_share_dashboards(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetShareDashboards", []))

    @jsii.member(jsii_name="resetShareDatasets")
    def reset_share_datasets(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetShareDatasets", []))

    @jsii.member(jsii_name="resetShareDataSources")
    def reset_share_data_sources(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetShareDataSources", []))

    @jsii.member(jsii_name="resetSpace")
    def reset_space(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSpace", []))

    @jsii.member(jsii_name="resetSubscribeDashboardEmailReports")
    def reset_subscribe_dashboard_email_reports(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSubscribeDashboardEmailReports", []))

    @jsii.member(jsii_name="resetUseAgentWebSearch")
    def reset_use_agent_web_search(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUseAgentWebSearch", []))

    @jsii.member(jsii_name="resetUseBedrockModels")
    def reset_use_bedrock_models(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUseBedrockModels", []))

    @jsii.member(jsii_name="resetViewAccountSpiceCapacity")
    def reset_view_account_spice_capacity(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetViewAccountSpiceCapacity", []))

    @builtins.property
    @jsii.member(jsii_name="actionInput")
    def action_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionInput"))

    @builtins.property
    @jsii.member(jsii_name="addOrRunAnomalyDetectionForAnalysesInput")
    def add_or_run_anomaly_detection_for_analyses_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "addOrRunAnomalyDetectionForAnalysesInput"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "analysisInput"))

    @builtins.property
    @jsii.member(jsii_name="automateInput")
    def automate_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "automateInput"))

    @builtins.property
    @jsii.member(jsii_name="chatAgentInput")
    def chat_agent_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "chatAgentInput"))

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateDashboardEmailReportsInput")
    def create_and_update_dashboard_email_reports_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createAndUpdateDashboardEmailReportsInput"))

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateDatasetsInput")
    def create_and_update_datasets_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createAndUpdateDatasetsInput"))

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateDataSourcesInput")
    def create_and_update_data_sources_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createAndUpdateDataSourcesInput"))

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateThemesInput")
    def create_and_update_themes_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createAndUpdateThemesInput"))

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateThresholdAlertsInput")
    def create_and_update_threshold_alerts_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createAndUpdateThresholdAlertsInput"))

    @builtins.property
    @jsii.member(jsii_name="createChatAgentsInput")
    def create_chat_agents_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createChatAgentsInput"))

    @builtins.property
    @jsii.member(jsii_name="createSharedFoldersInput")
    def create_shared_folders_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createSharedFoldersInput"))

    @builtins.property
    @jsii.member(jsii_name="createSpiceDatasetInput")
    def create_spice_dataset_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "createSpiceDatasetInput"))

    @builtins.property
    @jsii.member(jsii_name="dashboardInput")
    def dashboard_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "dashboardInput"))

    @builtins.property
    @jsii.member(jsii_name="exportToCsvInput")
    def export_to_csv_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "exportToCsvInput"))

    @builtins.property
    @jsii.member(jsii_name="exportToCsvInScheduledReportsInput")
    def export_to_csv_in_scheduled_reports_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "exportToCsvInScheduledReportsInput"))

    @builtins.property
    @jsii.member(jsii_name="exportToExcelInput")
    def export_to_excel_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "exportToExcelInput"))

    @builtins.property
    @jsii.member(jsii_name="exportToExcelInScheduledReportsInput")
    def export_to_excel_in_scheduled_reports_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "exportToExcelInScheduledReportsInput"))

    @builtins.property
    @jsii.member(jsii_name="exportToPdfInput")
    def export_to_pdf_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "exportToPdfInput"))

    @builtins.property
    @jsii.member(jsii_name="exportToPdfInScheduledReportsInput")
    def export_to_pdf_in_scheduled_reports_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "exportToPdfInScheduledReportsInput"))

    @builtins.property
    @jsii.member(jsii_name="flowInput")
    def flow_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "flowInput"))

    @builtins.property
    @jsii.member(jsii_name="includeContentInScheduledReportsEmailInput")
    def include_content_in_scheduled_reports_email_input(
        self,
    ) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "includeContentInScheduledReportsEmailInput"))

    @builtins.property
    @jsii.member(jsii_name="knowledgeBaseInput")
    def knowledge_base_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "knowledgeBaseInput"))

    @builtins.property
    @jsii.member(jsii_name="performFlowUiTaskInput")
    def perform_flow_ui_task_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "performFlowUiTaskInput"))

    @builtins.property
    @jsii.member(jsii_name="printReportsInput")
    def print_reports_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "printReportsInput"))

    @builtins.property
    @jsii.member(jsii_name="publishWithoutApprovalInput")
    def publish_without_approval_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "publishWithoutApprovalInput"))

    @builtins.property
    @jsii.member(jsii_name="renameSharedFoldersInput")
    def rename_shared_folders_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "renameSharedFoldersInput"))

    @builtins.property
    @jsii.member(jsii_name="researchInput")
    def research_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "researchInput"))

    @builtins.property
    @jsii.member(jsii_name="shareAnalysesInput")
    def share_analyses_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "shareAnalysesInput"))

    @builtins.property
    @jsii.member(jsii_name="shareDashboardsInput")
    def share_dashboards_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "shareDashboardsInput"))

    @builtins.property
    @jsii.member(jsii_name="shareDatasetsInput")
    def share_datasets_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "shareDatasetsInput"))

    @builtins.property
    @jsii.member(jsii_name="shareDataSourcesInput")
    def share_data_sources_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "shareDataSourcesInput"))

    @builtins.property
    @jsii.member(jsii_name="spaceInput")
    def space_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "spaceInput"))

    @builtins.property
    @jsii.member(jsii_name="subscribeDashboardEmailReportsInput")
    def subscribe_dashboard_email_reports_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "subscribeDashboardEmailReportsInput"))

    @builtins.property
    @jsii.member(jsii_name="useAgentWebSearchInput")
    def use_agent_web_search_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "useAgentWebSearchInput"))

    @builtins.property
    @jsii.member(jsii_name="useBedrockModelsInput")
    def use_bedrock_models_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "useBedrockModelsInput"))

    @builtins.property
    @jsii.member(jsii_name="viewAccountSpiceCapacityInput")
    def view_account_spice_capacity_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "viewAccountSpiceCapacityInput"))

    @builtins.property
    @jsii.member(jsii_name="action")
    def action(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "action"))

    @action.setter
    def action(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f21c02ad8f38d4d6362db5d40f1ea7ee3c8ff155e3b8ea662cb47df3f79b71b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "action", value)

    @builtins.property
    @jsii.member(jsii_name="addOrRunAnomalyDetectionForAnalyses")
    def add_or_run_anomaly_detection_for_analyses(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "addOrRunAnomalyDetectionForAnalyses"))

    @add_or_run_anomaly_detection_for_analyses.setter
    def add_or_run_anomaly_detection_for_analyses(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__472d080cadf485d5e24f0c1c13df7ef7b7ac76e06eef251fc3b5a7b322bb8bbe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "addOrRunAnomalyDetectionForAnalyses", value)

    @builtins.property
    @jsii.member(jsii_name="analysis")
    def analysis(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "analysis"))

    @analysis.setter
    def analysis(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3521da54e802e778c58b7015c77fe9580017f39e6c96fb21b135ca9829b3250b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analysis", value)

    @builtins.property
    @jsii.member(jsii_name="automate")
    def automate(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "automate"))

    @automate.setter
    def automate(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__35dc3cc434bd646000b8dad8faf115b8f57aa0966794226a93d879fb6542777e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "automate", value)

    @builtins.property
    @jsii.member(jsii_name="chatAgent")
    def chat_agent(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "chatAgent"))

    @chat_agent.setter
    def chat_agent(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c4dc680cb6491fb9f432624851de533e82d7589b95d73c0a5ba30a57c818be57)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "chatAgent", value)

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateDashboardEmailReports")
    def create_and_update_dashboard_email_reports(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createAndUpdateDashboardEmailReports"))

    @create_and_update_dashboard_email_reports.setter
    def create_and_update_dashboard_email_reports(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3660688b672d32a9d8daecd354ece4c6e6433f5fd92a3e2e0bbd7ebe9114b37)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createAndUpdateDashboardEmailReports", value)

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateDatasets")
    def create_and_update_datasets(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createAndUpdateDatasets"))

    @create_and_update_datasets.setter
    def create_and_update_datasets(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0b871acefd7b52e901cdc81ca5e3664a524016e33cd3ff23a5f93072548b52e6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createAndUpdateDatasets", value)

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateDataSources")
    def create_and_update_data_sources(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createAndUpdateDataSources"))

    @create_and_update_data_sources.setter
    def create_and_update_data_sources(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__124a204f8b9cf54a1956ca4b71893ec27d1e79854a8f4e8af7d8956d6bb0ba3b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createAndUpdateDataSources", value)

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateThemes")
    def create_and_update_themes(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createAndUpdateThemes"))

    @create_and_update_themes.setter
    def create_and_update_themes(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__45c7e0312bc957713a8421884dedb21289e853f8401905894c2c6545b3351d84)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createAndUpdateThemes", value)

    @builtins.property
    @jsii.member(jsii_name="createAndUpdateThresholdAlerts")
    def create_and_update_threshold_alerts(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createAndUpdateThresholdAlerts"))

    @create_and_update_threshold_alerts.setter
    def create_and_update_threshold_alerts(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9ab765e4e15d1dbd7d153ac7831c1ae377195280d7e2b2ffeaa024b4e879e090)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createAndUpdateThresholdAlerts", value)

    @builtins.property
    @jsii.member(jsii_name="createChatAgents")
    def create_chat_agents(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createChatAgents"))

    @create_chat_agents.setter
    def create_chat_agents(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cbcb32ccaa601de729e1dc3fe5b1c21caced3f67d93280c6fe7093ef7cee227c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createChatAgents", value)

    @builtins.property
    @jsii.member(jsii_name="createSharedFolders")
    def create_shared_folders(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createSharedFolders"))

    @create_shared_folders.setter
    def create_shared_folders(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__528d7ab68a0531cce4730c60e29f43911c29334a92c31e37248c9971ce5587d4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createSharedFolders", value)

    @builtins.property
    @jsii.member(jsii_name="createSpiceDataset")
    def create_spice_dataset(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createSpiceDataset"))

    @create_spice_dataset.setter
    def create_spice_dataset(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3fa555dc946911016488a652a834b53af2bf61071de084d86145bc6dc55f3650)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "createSpiceDataset", value)

    @builtins.property
    @jsii.member(jsii_name="dashboard")
    def dashboard(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "dashboard"))

    @dashboard.setter
    def dashboard(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__db0e6b7fd78a7bd4855bdff305150688ecbd2a289d5caa51dab7915e040d192b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "dashboard", value)

    @builtins.property
    @jsii.member(jsii_name="exportToCsv")
    def export_to_csv(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "exportToCsv"))

    @export_to_csv.setter
    def export_to_csv(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__45d848d914ba195e9b635c2449adb19114be46c52bdf95b29cac50acabc6dae7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "exportToCsv", value)

    @builtins.property
    @jsii.member(jsii_name="exportToCsvInScheduledReports")
    def export_to_csv_in_scheduled_reports(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "exportToCsvInScheduledReports"))

    @export_to_csv_in_scheduled_reports.setter
    def export_to_csv_in_scheduled_reports(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__037bd52873b35424cf390ece644a326cc4685f163e377d808af500eb39d78f80)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "exportToCsvInScheduledReports", value)

    @builtins.property
    @jsii.member(jsii_name="exportToExcel")
    def export_to_excel(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "exportToExcel"))

    @export_to_excel.setter
    def export_to_excel(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26182bd6bf2898584359aa0e01fe39726b2921e0093ff1c3148b9f674e98b2e8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "exportToExcel", value)

    @builtins.property
    @jsii.member(jsii_name="exportToExcelInScheduledReports")
    def export_to_excel_in_scheduled_reports(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "exportToExcelInScheduledReports"))

    @export_to_excel_in_scheduled_reports.setter
    def export_to_excel_in_scheduled_reports(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6259115b1aa646aa08b250167c756720c5fcb0d709ce6e65eccff60ef9ee778d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "exportToExcelInScheduledReports", value)

    @builtins.property
    @jsii.member(jsii_name="exportToPdf")
    def export_to_pdf(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "exportToPdf"))

    @export_to_pdf.setter
    def export_to_pdf(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11611720cf16133f0970381fb52a127172da9d1b937333b0edc9290ac2dc817d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "exportToPdf", value)

    @builtins.property
    @jsii.member(jsii_name="exportToPdfInScheduledReports")
    def export_to_pdf_in_scheduled_reports(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "exportToPdfInScheduledReports"))

    @export_to_pdf_in_scheduled_reports.setter
    def export_to_pdf_in_scheduled_reports(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5dde9a83d2c272cfc5938da985ab8b8524e81fc28e759e24c016539a51323f06)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "exportToPdfInScheduledReports", value)

    @builtins.property
    @jsii.member(jsii_name="flow")
    def flow(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "flow"))

    @flow.setter
    def flow(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3c1f12fed979485912919eff6ad921b671abd12d1f340100c77f452750607910)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "flow", value)

    @builtins.property
    @jsii.member(jsii_name="includeContentInScheduledReportsEmail")
    def include_content_in_scheduled_reports_email(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "includeContentInScheduledReportsEmail"))

    @include_content_in_scheduled_reports_email.setter
    def include_content_in_scheduled_reports_email(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1ffbb2d85ba9bd459b586ad22e895962af667a9b880ec29186bcfd547d8066b6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeContentInScheduledReportsEmail", value)

    @builtins.property
    @jsii.member(jsii_name="knowledgeBase")
    def knowledge_base(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "knowledgeBase"))

    @knowledge_base.setter
    def knowledge_base(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__34600464d19885ab5f75c4977b8a022f7214df4505af83976ffa0da8f4554a23)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "knowledgeBase", value)

    @builtins.property
    @jsii.member(jsii_name="performFlowUiTask")
    def perform_flow_ui_task(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "performFlowUiTask"))

    @perform_flow_ui_task.setter
    def perform_flow_ui_task(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3e61db65f1ee6ca13fbeacb724b5154fcc862bfce34a810d516370d2c76b128)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "performFlowUiTask", value)

    @builtins.property
    @jsii.member(jsii_name="printReports")
    def print_reports(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "printReports"))

    @print_reports.setter
    def print_reports(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__53104c1099595480509dcbc3353e3120d08215160c2e590ac59d66d049ca3951)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "printReports", value)

    @builtins.property
    @jsii.member(jsii_name="publishWithoutApproval")
    def publish_without_approval(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "publishWithoutApproval"))

    @publish_without_approval.setter
    def publish_without_approval(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2449726f2c017db0ef2c2bfebab5a4d47678ab64eb83083e2b4d5ef7a678f7d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "publishWithoutApproval", value)

    @builtins.property
    @jsii.member(jsii_name="renameSharedFolders")
    def rename_shared_folders(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "renameSharedFolders"))

    @rename_shared_folders.setter
    def rename_shared_folders(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c22ce9fb931ee04598a8dc143e14585d7ebd39d268bf89dc2a757646cab74861)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "renameSharedFolders", value)

    @builtins.property
    @jsii.member(jsii_name="research")
    def research(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "research"))

    @research.setter
    def research(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a5b3e86e82388b9fbd6a5f115f764246a0a4986f58087efa35712a5548c29b6d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "research", value)

    @builtins.property
    @jsii.member(jsii_name="shareAnalyses")
    def share_analyses(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "shareAnalyses"))

    @share_analyses.setter
    def share_analyses(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b7bb4524a763744df0393f9e4e832b0077dc5a78a93d9836e42cb5592a49179)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "shareAnalyses", value)

    @builtins.property
    @jsii.member(jsii_name="shareDashboards")
    def share_dashboards(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "shareDashboards"))

    @share_dashboards.setter
    def share_dashboards(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa6816e73ebf216f6673b9b35d390f45f971e9f0710090ea7e24fcca8fe862ab)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "shareDashboards", value)

    @builtins.property
    @jsii.member(jsii_name="shareDatasets")
    def share_datasets(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "shareDatasets"))

    @share_datasets.setter
    def share_datasets(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__132686a1be4fe7dea156acd214e79ebdc483f1a42654c9279d690da50179d101)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "shareDatasets", value)

    @builtins.property
    @jsii.member(jsii_name="shareDataSources")
    def share_data_sources(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "shareDataSources"))

    @share_data_sources.setter
    def share_data_sources(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a4cbbaaaad00bdca2f948bac1268a4ceb9375e86df817ad62972b20b7c70ccdd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "shareDataSources", value)

    @builtins.property
    @jsii.member(jsii_name="space")
    def space(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "space"))

    @space.setter
    def space(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7995c21f514985b4d39bfb76a72361c69e3f0aab0984127e635ff9d2d2ddb727)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "space", value)

    @builtins.property
    @jsii.member(jsii_name="subscribeDashboardEmailReports")
    def subscribe_dashboard_email_reports(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "subscribeDashboardEmailReports"))

    @subscribe_dashboard_email_reports.setter
    def subscribe_dashboard_email_reports(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__20ffb55bd1cb7257f268b35c1697560eba4fbe9e5970f31e214375378354c0f6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "subscribeDashboardEmailReports", value)

    @builtins.property
    @jsii.member(jsii_name="useAgentWebSearch")
    def use_agent_web_search(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "useAgentWebSearch"))

    @use_agent_web_search.setter
    def use_agent_web_search(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9e78ea5493a6f870d7f519128dcee34c0e0d2dbd2c3a1f1f3d63b106e325fa9a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "useAgentWebSearch", value)

    @builtins.property
    @jsii.member(jsii_name="useBedrockModels")
    def use_bedrock_models(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "useBedrockModels"))

    @use_bedrock_models.setter
    def use_bedrock_models(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c75930e565fadf8092806e7aac5b484109135fc6d89a04c53a81f28378372eff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "useBedrockModels", value)

    @builtins.property
    @jsii.member(jsii_name="viewAccountSpiceCapacity")
    def view_account_spice_capacity(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "viewAccountSpiceCapacity"))

    @view_account_spice_capacity.setter
    def view_account_spice_capacity(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9f0326d9f5dc95e67b73767fcf7e973dc1cafa721e2c619e670a57a41f159453)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "viewAccountSpiceCapacity", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "QuicksightCustomPermissionsCapabilities"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "QuicksightCustomPermissionsCapabilities"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "QuicksightCustomPermissionsCapabilities"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a3a163f5441b7597dfaa1e9f7e439a9c1c312aaeb929bc7b8f08f3c28ef0e4d5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.quicksightCustomPermissions.QuicksightCustomPermissionsConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "custom_permissions_name": "customPermissionsName",
        "aws_account_id": "awsAccountId",
        "capabilities": "capabilities",
        "region": "region",
        "tags": "tags",
    },
)
class QuicksightCustomPermissionsConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        custom_permissions_name: builtins.str,
        aws_account_id: typing.Optional[builtins.str] = None,
        capabilities: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["QuicksightCustomPermissionsCapabilities", typing.Dict[builtins.str, typing.Any]]]]] = None,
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
        :param custom_permissions_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#custom_permissions_name QuicksightCustomPermissions#custom_permissions_name}.
        :param aws_account_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#aws_account_id QuicksightCustomPermissions#aws_account_id}.
        :param capabilities: capabilities block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#capabilities QuicksightCustomPermissions#capabilities}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#region QuicksightCustomPermissions#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#tags QuicksightCustomPermissions#tags}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2f05a754a088d192b84fec07548b797fd4dbd98a2ba5c0e168b58dbd66e0094e)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument custom_permissions_name", value=custom_permissions_name, expected_type=type_hints["custom_permissions_name"])
            check_type(argname="argument aws_account_id", value=aws_account_id, expected_type=type_hints["aws_account_id"])
            check_type(argname="argument capabilities", value=capabilities, expected_type=type_hints["capabilities"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "custom_permissions_name": custom_permissions_name,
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
        if aws_account_id is not None:
            self._values["aws_account_id"] = aws_account_id
        if capabilities is not None:
            self._values["capabilities"] = capabilities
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
    def custom_permissions_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#custom_permissions_name QuicksightCustomPermissions#custom_permissions_name}.'''
        result = self._values.get("custom_permissions_name")
        assert result is not None, "Required property 'custom_permissions_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def aws_account_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#aws_account_id QuicksightCustomPermissions#aws_account_id}.'''
        result = self._values.get("aws_account_id")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def capabilities(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["QuicksightCustomPermissionsCapabilities"]]]:
        '''capabilities block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#capabilities QuicksightCustomPermissions#capabilities}
        '''
        result = self._values.get("capabilities")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["QuicksightCustomPermissionsCapabilities"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#region QuicksightCustomPermissions#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/quicksight_custom_permissions#tags QuicksightCustomPermissions#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "QuicksightCustomPermissionsConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


__all__ = [
    "QuicksightCustomPermissions",
    "QuicksightCustomPermissionsCapabilities",
    "QuicksightCustomPermissionsCapabilitiesList",
    "QuicksightCustomPermissionsCapabilitiesOutputReference",
    "QuicksightCustomPermissionsConfig",
]

publication.publish()

def _typecheckingstub__fe9e5ebcd48263d2726be7eab91b442a6c1ce8a3464307a7c0614df145bb2cb3(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    custom_permissions_name: builtins.str,
    aws_account_id: typing.Optional[builtins.str] = None,
    capabilities: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[QuicksightCustomPermissionsCapabilities, typing.Dict[builtins.str, typing.Any]]]]] = None,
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

def _typecheckingstub__1f12646da2a382648bbd1fa1401a92b8d884f13dcee21735930dbc18a47b47ca(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__129d6f10dd453256ae26e85a78c41d78718f28cab721ed04dc5c94bf2cc42adf(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[QuicksightCustomPermissionsCapabilities, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__96dc1cd1383927910fbbc866b8c82983b35bdd5be381c8f5cad240bae2061332(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7320adfee75d25a1e5def67d07408e55a45bb23e61e99b2dbe7c6eced3766565(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__369165995b13078d4ae36aac3c6f832896e88b1b46069ed5f817d208e73f731e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef84a20fa9048084a24f04da7725cb065fc1e185276eb815973bc5428fd55be0(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9435ff4755d944b839a31a5a5f4cf35cf2c7c866877048fd09e607c6d8063c49(
    *,
    action: typing.Optional[builtins.str] = None,
    add_or_run_anomaly_detection_for_analyses: typing.Optional[builtins.str] = None,
    analysis: typing.Optional[builtins.str] = None,
    automate: typing.Optional[builtins.str] = None,
    chat_agent: typing.Optional[builtins.str] = None,
    create_and_update_dashboard_email_reports: typing.Optional[builtins.str] = None,
    create_and_update_datasets: typing.Optional[builtins.str] = None,
    create_and_update_data_sources: typing.Optional[builtins.str] = None,
    create_and_update_themes: typing.Optional[builtins.str] = None,
    create_and_update_threshold_alerts: typing.Optional[builtins.str] = None,
    create_chat_agents: typing.Optional[builtins.str] = None,
    create_shared_folders: typing.Optional[builtins.str] = None,
    create_spice_dataset: typing.Optional[builtins.str] = None,
    dashboard: typing.Optional[builtins.str] = None,
    export_to_csv: typing.Optional[builtins.str] = None,
    export_to_csv_in_scheduled_reports: typing.Optional[builtins.str] = None,
    export_to_excel: typing.Optional[builtins.str] = None,
    export_to_excel_in_scheduled_reports: typing.Optional[builtins.str] = None,
    export_to_pdf: typing.Optional[builtins.str] = None,
    export_to_pdf_in_scheduled_reports: typing.Optional[builtins.str] = None,
    flow: typing.Optional[builtins.str] = None,
    include_content_in_scheduled_reports_email: typing.Optional[builtins.str] = None,
    knowledge_base: typing.Optional[builtins.str] = None,
    perform_flow_ui_task: typing.Optional[builtins.str] = None,
    print_reports: typing.Optional[builtins.str] = None,
    publish_without_approval: typing.Optional[builtins.str] = None,
    rename_shared_folders: typing.Optional[builtins.str] = None,
    research: typing.Optional[builtins.str] = None,
    share_analyses: typing.Optional[builtins.str] = None,
    share_dashboards: typing.Optional[builtins.str] = None,
    share_datasets: typing.Optional[builtins.str] = None,
    share_data_sources: typing.Optional[builtins.str] = None,
    space: typing.Optional[builtins.str] = None,
    subscribe_dashboard_email_reports: typing.Optional[builtins.str] = None,
    use_agent_web_search: typing.Optional[builtins.str] = None,
    use_bedrock_models: typing.Optional[builtins.str] = None,
    view_account_spice_capacity: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__13a5495de346a5028bcd1c8ae8300b4abc0bd702ddbfce72cd4b537e8d49e4e4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0698f1057a99f1db4f2eea6b6b0bb9251cce19c4f97314f00f2005292c7e3d36(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c9e661651eecda5f7d5db493aa6b394a80a5372575bd6b18f00f828efd5bce8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[QuicksightCustomPermissionsCapabilities]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3ecefb1c01efc48b3b9978abd4c13a2b51b648357866d0a7b92867d1ee0e9b8e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f21c02ad8f38d4d6362db5d40f1ea7ee3c8ff155e3b8ea662cb47df3f79b71b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__472d080cadf485d5e24f0c1c13df7ef7b7ac76e06eef251fc3b5a7b322bb8bbe(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3521da54e802e778c58b7015c77fe9580017f39e6c96fb21b135ca9829b3250b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__35dc3cc434bd646000b8dad8faf115b8f57aa0966794226a93d879fb6542777e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c4dc680cb6491fb9f432624851de533e82d7589b95d73c0a5ba30a57c818be57(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3660688b672d32a9d8daecd354ece4c6e6433f5fd92a3e2e0bbd7ebe9114b37(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0b871acefd7b52e901cdc81ca5e3664a524016e33cd3ff23a5f93072548b52e6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__124a204f8b9cf54a1956ca4b71893ec27d1e79854a8f4e8af7d8956d6bb0ba3b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__45c7e0312bc957713a8421884dedb21289e853f8401905894c2c6545b3351d84(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9ab765e4e15d1dbd7d153ac7831c1ae377195280d7e2b2ffeaa024b4e879e090(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cbcb32ccaa601de729e1dc3fe5b1c21caced3f67d93280c6fe7093ef7cee227c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__528d7ab68a0531cce4730c60e29f43911c29334a92c31e37248c9971ce5587d4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3fa555dc946911016488a652a834b53af2bf61071de084d86145bc6dc55f3650(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__db0e6b7fd78a7bd4855bdff305150688ecbd2a289d5caa51dab7915e040d192b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__45d848d914ba195e9b635c2449adb19114be46c52bdf95b29cac50acabc6dae7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__037bd52873b35424cf390ece644a326cc4685f163e377d808af500eb39d78f80(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26182bd6bf2898584359aa0e01fe39726b2921e0093ff1c3148b9f674e98b2e8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6259115b1aa646aa08b250167c756720c5fcb0d709ce6e65eccff60ef9ee778d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11611720cf16133f0970381fb52a127172da9d1b937333b0edc9290ac2dc817d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5dde9a83d2c272cfc5938da985ab8b8524e81fc28e759e24c016539a51323f06(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3c1f12fed979485912919eff6ad921b671abd12d1f340100c77f452750607910(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ffbb2d85ba9bd459b586ad22e895962af667a9b880ec29186bcfd547d8066b6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__34600464d19885ab5f75c4977b8a022f7214df4505af83976ffa0da8f4554a23(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3e61db65f1ee6ca13fbeacb724b5154fcc862bfce34a810d516370d2c76b128(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__53104c1099595480509dcbc3353e3120d08215160c2e590ac59d66d049ca3951(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2449726f2c017db0ef2c2bfebab5a4d47678ab64eb83083e2b4d5ef7a678f7d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c22ce9fb931ee04598a8dc143e14585d7ebd39d268bf89dc2a757646cab74861(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a5b3e86e82388b9fbd6a5f115f764246a0a4986f58087efa35712a5548c29b6d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b7bb4524a763744df0393f9e4e832b0077dc5a78a93d9836e42cb5592a49179(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa6816e73ebf216f6673b9b35d390f45f971e9f0710090ea7e24fcca8fe862ab(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__132686a1be4fe7dea156acd214e79ebdc483f1a42654c9279d690da50179d101(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a4cbbaaaad00bdca2f948bac1268a4ceb9375e86df817ad62972b20b7c70ccdd(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7995c21f514985b4d39bfb76a72361c69e3f0aab0984127e635ff9d2d2ddb727(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__20ffb55bd1cb7257f268b35c1697560eba4fbe9e5970f31e214375378354c0f6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9e78ea5493a6f870d7f519128dcee34c0e0d2dbd2c3a1f1f3d63b106e325fa9a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c75930e565fadf8092806e7aac5b484109135fc6d89a04c53a81f28378372eff(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f0326d9f5dc95e67b73767fcf7e973dc1cafa721e2c619e670a57a41f159453(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3a163f5441b7597dfaa1e9f7e439a9c1c312aaeb929bc7b8f08f3c28ef0e4d5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, QuicksightCustomPermissionsCapabilities]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2f05a754a088d192b84fec07548b797fd4dbd98a2ba5c0e168b58dbd66e0094e(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    custom_permissions_name: builtins.str,
    aws_account_id: typing.Optional[builtins.str] = None,
    capabilities: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[QuicksightCustomPermissionsCapabilities, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass
