r'''
# `aws_mailmanager_traffic_policy`

Refer to the Terraform Registry for docs: [`aws_mailmanager_traffic_policy`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy).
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


class MailmanagerTrafficPolicy(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicy",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy aws_mailmanager_traffic_policy}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        default_action: builtins.str,
        name: builtins.str,
        max_message_size_bytes: typing.Optional[jsii.Number] = None,
        policy_statement: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatement", typing.Dict[builtins.str, typing.Any]]]]] = None,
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
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy aws_mailmanager_traffic_policy} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param default_action: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#default_action MailmanagerTrafficPolicy#default_action}.
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#name MailmanagerTrafficPolicy#name}.
        :param max_message_size_bytes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#max_message_size_bytes MailmanagerTrafficPolicy#max_message_size_bytes}.
        :param policy_statement: policy_statement block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#policy_statement MailmanagerTrafficPolicy#policy_statement}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#region MailmanagerTrafficPolicy#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#tags MailmanagerTrafficPolicy#tags}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__66e2025b56be7255bdccb1f694d1ad8fe4f09c463eb57f49bd4f6cb24acae277)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = MailmanagerTrafficPolicyConfig(
            default_action=default_action,
            name=name,
            max_message_size_bytes=max_message_size_bytes,
            policy_statement=policy_statement,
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
        '''Generates CDKTN code for importing a MailmanagerTrafficPolicy resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the MailmanagerTrafficPolicy to import.
        :param import_from_id: The id of the existing MailmanagerTrafficPolicy that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the MailmanagerTrafficPolicy to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2dcd89c8680c2c3cf2db6fe6efd4c4d338fbf6d1c15863f8f0bed1940e6de65f)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putPolicyStatement")
    def put_policy_statement(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatement", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c829410a2104135148b5cb047fc83f4e163b2fff89c4539ff5e678f63bc7e61)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPolicyStatement", [value]))

    @jsii.member(jsii_name="resetMaxMessageSizeBytes")
    def reset_max_message_size_bytes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMaxMessageSizeBytes", []))

    @jsii.member(jsii_name="resetPolicyStatement")
    def reset_policy_statement(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPolicyStatement", []))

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
    @jsii.member(jsii_name="createdTimestamp")
    def created_timestamp(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createdTimestamp"))

    @builtins.property
    @jsii.member(jsii_name="id")
    def id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "id"))

    @builtins.property
    @jsii.member(jsii_name="lastUpdatedTimestamp")
    def last_updated_timestamp(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "lastUpdatedTimestamp"))

    @builtins.property
    @jsii.member(jsii_name="policyStatement")
    def policy_statement(self) -> "MailmanagerTrafficPolicyPolicyStatementList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementList", jsii.get(self, "policyStatement"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="defaultActionInput")
    def default_action_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "defaultActionInput"))

    @builtins.property
    @jsii.member(jsii_name="maxMessageSizeBytesInput")
    def max_message_size_bytes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "maxMessageSizeBytesInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="policyStatementInput")
    def policy_statement_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatement"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatement"]]], jsii.get(self, "policyStatementInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="defaultAction")
    def default_action(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "defaultAction"))

    @default_action.setter
    def default_action(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__45deec0cb9dc9cf32e3431929e81eea0527e97f7ba55b32a3b40d2c6c64d3157)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "defaultAction", value)

    @builtins.property
    @jsii.member(jsii_name="maxMessageSizeBytes")
    def max_message_size_bytes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "maxMessageSizeBytes"))

    @max_message_size_bytes.setter
    def max_message_size_bytes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d3fe967cf03bc9407194b88cabf86ca586cc3a97ef16c4ed44d31c24c5125745)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "maxMessageSizeBytes", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9dc42c366dd07d52de673cbad9302d56c30ce6dc4f4c3f2d0491902f91a63f61)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa881cfc6497b409a2fb74308a0d616053c941b98372128004abce3c34580afb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__56477d15a6a1dffef03eaf0dd982dcbed672acc5988a37a1d725bebc416c918e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "default_action": "defaultAction",
        "name": "name",
        "max_message_size_bytes": "maxMessageSizeBytes",
        "policy_statement": "policyStatement",
        "region": "region",
        "tags": "tags",
    },
)
class MailmanagerTrafficPolicyConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        default_action: builtins.str,
        name: builtins.str,
        max_message_size_bytes: typing.Optional[jsii.Number] = None,
        policy_statement: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatement", typing.Dict[builtins.str, typing.Any]]]]] = None,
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
        :param default_action: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#default_action MailmanagerTrafficPolicy#default_action}.
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#name MailmanagerTrafficPolicy#name}.
        :param max_message_size_bytes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#max_message_size_bytes MailmanagerTrafficPolicy#max_message_size_bytes}.
        :param policy_statement: policy_statement block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#policy_statement MailmanagerTrafficPolicy#policy_statement}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#region MailmanagerTrafficPolicy#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#tags MailmanagerTrafficPolicy#tags}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bbf1478355da2aa974c3438df5d1f431c722a83d10b7f023a2051da501f122c6)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument default_action", value=default_action, expected_type=type_hints["default_action"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument max_message_size_bytes", value=max_message_size_bytes, expected_type=type_hints["max_message_size_bytes"])
            check_type(argname="argument policy_statement", value=policy_statement, expected_type=type_hints["policy_statement"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "default_action": default_action,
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
        if max_message_size_bytes is not None:
            self._values["max_message_size_bytes"] = max_message_size_bytes
        if policy_statement is not None:
            self._values["policy_statement"] = policy_statement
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
    def default_action(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#default_action MailmanagerTrafficPolicy#default_action}.'''
        result = self._values.get("default_action")
        assert result is not None, "Required property 'default_action' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#name MailmanagerTrafficPolicy#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def max_message_size_bytes(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#max_message_size_bytes MailmanagerTrafficPolicy#max_message_size_bytes}.'''
        result = self._values.get("max_message_size_bytes")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def policy_statement(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatement"]]]:
        '''policy_statement block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#policy_statement MailmanagerTrafficPolicy#policy_statement}
        '''
        result = self._values.get("policy_statement")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatement"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#region MailmanagerTrafficPolicy#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#tags MailmanagerTrafficPolicy#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatement",
    jsii_struct_bases=[],
    name_mapping={"action": "action", "condition": "condition"},
)
class MailmanagerTrafficPolicyPolicyStatement:
    def __init__(
        self,
        *,
        action: builtins.str,
        condition: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementCondition", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param action: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#action MailmanagerTrafficPolicy#action}.
        :param condition: condition block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#condition MailmanagerTrafficPolicy#condition}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f20af98fe7aafd341fd03b1112429fc195683043f02649e3541a7cbd041bbef7)
            check_type(argname="argument action", value=action, expected_type=type_hints["action"])
            check_type(argname="argument condition", value=condition, expected_type=type_hints["condition"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "action": action,
        }
        if condition is not None:
            self._values["condition"] = condition

    @builtins.property
    def action(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#action MailmanagerTrafficPolicy#action}.'''
        result = self._values.get("action")
        assert result is not None, "Required property 'action' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def condition(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementCondition"]]]:
        '''condition block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#condition MailmanagerTrafficPolicy#condition}
        '''
        result = self._values.get("condition")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementCondition"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatement(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementCondition",
    jsii_struct_bases=[],
    name_mapping={
        "boolean_expression": "booleanExpression",
        "ip_expression": "ipExpression",
        "ipv6_expression": "ipv6Expression",
        "string_expression": "stringExpression",
        "tls_expression": "tlsExpression",
    },
)
class MailmanagerTrafficPolicyPolicyStatementCondition:
    def __init__(
        self,
        *,
        boolean_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ip_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ipv6_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        string_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tls_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param boolean_expression: boolean_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#boolean_expression MailmanagerTrafficPolicy#boolean_expression}
        :param ip_expression: ip_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#ip_expression MailmanagerTrafficPolicy#ip_expression}
        :param ipv6_expression: ipv6_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#ipv6_expression MailmanagerTrafficPolicy#ipv6_expression}
        :param string_expression: string_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#string_expression MailmanagerTrafficPolicy#string_expression}
        :param tls_expression: tls_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#tls_expression MailmanagerTrafficPolicy#tls_expression}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1c3afd6bea6b9c43fd5f6739776e76277cb20827c46e672b75b2e6ed26dc6a58)
            check_type(argname="argument boolean_expression", value=boolean_expression, expected_type=type_hints["boolean_expression"])
            check_type(argname="argument ip_expression", value=ip_expression, expected_type=type_hints["ip_expression"])
            check_type(argname="argument ipv6_expression", value=ipv6_expression, expected_type=type_hints["ipv6_expression"])
            check_type(argname="argument string_expression", value=string_expression, expected_type=type_hints["string_expression"])
            check_type(argname="argument tls_expression", value=tls_expression, expected_type=type_hints["tls_expression"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if boolean_expression is not None:
            self._values["boolean_expression"] = boolean_expression
        if ip_expression is not None:
            self._values["ip_expression"] = ip_expression
        if ipv6_expression is not None:
            self._values["ipv6_expression"] = ipv6_expression
        if string_expression is not None:
            self._values["string_expression"] = string_expression
        if tls_expression is not None:
            self._values["tls_expression"] = tls_expression

    @builtins.property
    def boolean_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]]:
        '''boolean_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#boolean_expression MailmanagerTrafficPolicy#boolean_expression}
        '''
        result = self._values.get("boolean_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]], result)

    @builtins.property
    def ip_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]]:
        '''ip_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#ip_expression MailmanagerTrafficPolicy#ip_expression}
        '''
        result = self._values.get("ip_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]], result)

    @builtins.property
    def ipv6_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]]:
        '''ipv6_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#ipv6_expression MailmanagerTrafficPolicy#ipv6_expression}
        '''
        result = self._values.get("ipv6_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]], result)

    @builtins.property
    def string_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]]:
        '''string_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#string_expression MailmanagerTrafficPolicy#string_expression}
        '''
        result = self._values.get("string_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]], result)

    @builtins.property
    def tls_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]]:
        '''tls_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#tls_expression MailmanagerTrafficPolicy#tls_expression}
        '''
        result = self._values.get("tls_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementCondition(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "evaluate": "evaluate"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__135af0513de04ee44900660ccc0d0b082292b738748e72f98ac50cbba49d4f24)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument evaluate", value=evaluate, expected_type=type_hints["evaluate"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
        }
        if evaluate is not None:
            self._values["evaluate"] = evaluate

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"analysis": "analysis", "is_in_address_list": "isInAddressList"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        is_in_address_list: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analysis MailmanagerTrafficPolicy#analysis}
        :param is_in_address_list: is_in_address_list block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#is_in_address_list MailmanagerTrafficPolicy#is_in_address_list}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__797b5a9b44ae755cb9196f95f692b0f3301725fa69e28dddeb6d2def7080d5b9)
            check_type(argname="argument analysis", value=analysis, expected_type=type_hints["analysis"])
            check_type(argname="argument is_in_address_list", value=is_in_address_list, expected_type=type_hints["is_in_address_list"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if analysis is not None:
            self._values["analysis"] = analysis
        if is_in_address_list is not None:
            self._values["is_in_address_list"] = is_in_address_list

    @builtins.property
    def analysis(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analysis MailmanagerTrafficPolicy#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def is_in_address_list(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        '''is_in_address_list block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#is_in_address_list MailmanagerTrafficPolicy#is_in_address_list}
        '''
        result = self._values.get("is_in_address_list")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analyzer MailmanagerTrafficPolicy#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#result_field MailmanagerTrafficPolicy#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d527464ae01c1b9f3e078b8b4c6d02269fc3df7a7f5865f2f05089d52a4a7a01)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analyzer MailmanagerTrafficPolicy#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#result_field MailmanagerTrafficPolicy#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__2727f535fabcf4e8c4d9db1ab7f3f9738028ee731edb175304b62497aea324aa)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9dd2ee8fd35c6d34ec56c172da7d30422877734cb086effcc818e78e4be89c50)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__378c98f9ea67871e30c8f951c6078771d4a9bc117ba5737d401dcd6c773a558c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c77b91317e355d5b70357b71a8fa4e49a39e0dc1ea207c9c8960c2c16aa85dad)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="analyzerInput")
    def analyzer_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "analyzerInput"))

    @builtins.property
    @jsii.member(jsii_name="resultFieldInput")
    def result_field_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "resultFieldInput"))

    @builtins.property
    @jsii.member(jsii_name="analyzer")
    def analyzer(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "analyzer"))

    @analyzer.setter
    def analyzer(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__59f2d1a400d607d9fe6cfc7c4500c98d498e9faf0eb4deb5aef626fd8f02fb27)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__29d776aa5ef9a3c506404f3351b62dbeb0163c541ddab0f1aa78993a99f5cc5a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8592d52dee5f10541c37483574223fb8bebc80dedb73f321549bdc6fd7e8d955)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct",
    jsii_struct_bases=[],
    name_mapping={"address_lists": "addressLists", "attribute": "attribute"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct:
    def __init__(
        self,
        *,
        address_lists: typing.Sequence[builtins.str],
        attribute: builtins.str,
    ) -> None:
        '''
        :param address_lists: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#address_lists MailmanagerTrafficPolicy#address_lists}.
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0b089af748afd136f6b8231611a03eb4ac4abe964936473854bed32dd73f390b)
            check_type(argname="argument address_lists", value=address_lists, expected_type=type_hints["address_lists"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "address_lists": address_lists,
            "attribute": attribute,
        }

    @builtins.property
    def address_lists(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#address_lists MailmanagerTrafficPolicy#address_lists}.'''
        result = self._values.get("address_lists")
        assert result is not None, "Required property 'address_lists' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructList",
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
            type_hints = cached_type_hints(_typecheckingstub__55e7908e8688f4ca8e606b1d22c86680c1c77522b42c9b98c04241f53b93d948)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e818c4f749a3a46d7433eeaa1db6197c798336f7e694f85f1fdda07ffdaeb0bf)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__504dfa5c69b214c286f78282561ccec2e6b74009588ed7d67253a7bbe5ae56e0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__3d4aec17fe213db739f8d653fae22ce99ebcdbb5c04a8f6c2eefc5de8ad2f6eb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="addressListsInput")
    def address_lists_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "addressListsInput"))

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="addressLists")
    def address_lists(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "addressLists"))

    @address_lists.setter
    def address_lists(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__988520799ad368d57be31c0e13ef641080ab295ef4ba46d8b54832415cd5fa2d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "addressLists", value)

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b5a68cf384e9681e3c03923b71eacbada0d40a8ccd29744e10c3d3d5aeb4d09)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__116de2a3168bbda0789772ff396fd14a488462cd5029892b30ea5244303d0814)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__d22aed91f3688a3a37f3723de7d156e2d52c9459ad06374924b274252401bffb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83016994d889674498b09a49bbb606a09fdcac1db9ee070b17e482b377895656)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__46104c8ec3ba541972e1aaaacda0bd8af7389a2e6eeac4c95bc20c45317d9f46)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d00df58466e1b9148618127ca62f4f25854b2664b230f2b9624b78869aae3808)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ee5c7636243ce75efe48109880eafc04bf93a4ad47ae84cf0788d572ee68e9c1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAnalysis", [value]))

    @jsii.member(jsii_name="putIsInAddressList")
    def put_is_in_address_list(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f5e503e5971fc51bfbbc26182c83a1e023d5f04eb9a43336e6382291ff2ef8f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIsInAddressList", [value]))

    @jsii.member(jsii_name="resetAnalysis")
    def reset_analysis(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAnalysis", []))

    @jsii.member(jsii_name="resetIsInAddressList")
    def reset_is_in_address_list(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsInAddressList", []))

    @builtins.property
    @jsii.member(jsii_name="analysis")
    def analysis(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="isInAddressList")
    def is_in_address_list(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructList", jsii.get(self, "isInAddressList"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

    @builtins.property
    @jsii.member(jsii_name="isInAddressListInput")
    def is_in_address_list_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct"]]], jsii.get(self, "isInAddressListInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4841529fbe8d0f50d277863c919df5fa59b7ae4dfc673a0001f036c72e16f5a1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__3a7d76bfc8f684cce8f0fda0c79faaed9087281cba5075d98971492422d89c82)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a67b3a3970b3b2862a5743f546dbafcb9c41e4fa3d2297ef51b5c88e751ae4ff)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__751e849817238252f0e6575d468f1ccfefe29122aa76d461f60dba06cbe54d97)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__85bc87b7df62798201fb0209d98d5e3349267d1259e59610027e9487d5defc40)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__236d8f7f6160b37c97a202f937def1d68c9ed3695478b2019488728f206d3883)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

    @builtins.property
    @jsii.member(jsii_name="operatorInput")
    def operator_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "operatorInput"))

    @builtins.property
    @jsii.member(jsii_name="operator")
    def operator(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "operator"))

    @operator.setter
    def operator(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f907cbfbede1c6ad2ca147e64df487d9092ec78ae8449acbb1b875f5554b737)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f7d28a692bcfe0c94bb0635bbd2e5c6be0b84ac8df250aa3997a96d0e88fea5b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionIpExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#values MailmanagerTrafficPolicy#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e071fc475fc920d5528581110890ce8329a227068e07f98168a32f94e6620b5c)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument values", value=values, expected_type=type_hints["values"])
            check_type(argname="argument evaluate", value=evaluate, expected_type=type_hints["evaluate"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
            "values": values,
        }
        if evaluate is not None:
            self._values["evaluate"] = evaluate

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#values MailmanagerTrafficPolicy#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionIpExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"attribute": "attribute"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate:
    def __init__(self, *, attribute: builtins.str) -> None:
        '''
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f18e656dbd16df62b34f7fa6669d135efa8ce6a5924b8be66d3165379dd711b)
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "attribute": attribute,
        }

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__669c236979a83da5aa2c34024e60ca9979a178d08159eb66f6a50995362581fd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ef1218b20d247975054306182639c4bbdbdae832ac1bd36984b3609c6593e6cb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c8f6f24b48e16dee7534aaac0e854ba8c4f193140172c462928ca7f36f0772b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__911824b1b6f92b48e9ddf7327a342d6c52339f78f7b94717ca8c90b81e7cc429)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c479d29fd6036d3dcde7dba0d74ccea8224d4389cf2dd980def0453e541f904a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a4aef56a00c9e6832340df08abb132462474bc410603c08a9111368602af4ec7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__77dff1fa8a46697868853b7d965dfb4534a6430cd6069b20c89c2b6b10a95ae7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__96893cb9af9c2dfc4e5d6994372544143defc6fd9495ad01915b9797d04e8ae4)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__32c929dad04cffb3d3b9628c561fe0ab8c144952035f4cc9380347c3a602bac7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1c56ca7db678ae74eaecdfeca4d5a1cf9e3de15b7d2c72d63272656f3682cf9a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8de422a7796f72ab217d41769e1c8d93e41559edac8fd3a141b0ab2453a8a5db)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

    @builtins.property
    @jsii.member(jsii_name="operatorInput")
    def operator_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "operatorInput"))

    @builtins.property
    @jsii.member(jsii_name="valuesInput")
    def values_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "valuesInput"))

    @builtins.property
    @jsii.member(jsii_name="operator")
    def operator(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "operator"))

    @operator.setter
    def operator(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__72096d0d5bf85167c0de328212dd1f706948bd6535ee80c88103126bc745d605)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__47318fa83ae3ebd8387e7d7446c27ded33192e238395737f76b20241b026ee3e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b704a887c2e5ab9b1e43ab1d7c13e165dfc6d7165585fb31591ec01c0283c939)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#values MailmanagerTrafficPolicy#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3183bd632710b213db025e0dbdc74376a80aadabbef4fab7054c848cb1c0246c)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument values", value=values, expected_type=type_hints["values"])
            check_type(argname="argument evaluate", value=evaluate, expected_type=type_hints["evaluate"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
            "values": values,
        }
        if evaluate is not None:
            self._values["evaluate"] = evaluate

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#values MailmanagerTrafficPolicy#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"attribute": "attribute"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate:
    def __init__(self, *, attribute: builtins.str) -> None:
        '''
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f20cf16656ed88c98c61ef790bba2b82bcca288ff317049dee04bdc8c0a40781)
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "attribute": attribute,
        }

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__e7e0429d08d528563f11e2ed14a28ab2a577d9a16485fbd4112ace65769602b7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9dafa585ec347a97387b46da80a64db16f413ff9a82c1713e90dd3e405bdbb26)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d8a8bbd7b9aa78dcaab0df2a2e22cf7ce1df7148f7d2fa55badaac796c7308ea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__bd56ff815cf12a182cefc7ffc685909046d7be927367fd427da976e41381e010)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__85796697fb971558582e4992090e5a1e5a1e7c43bb093dc7c2c8c12b2371ce9b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1adda2561bfca2876dbe2e43ca410d4d7b7b87e99a11f4e617941c2a41cf6805)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__bf4b505cc5879882e6684e3ac5cea4f06a7793f848aadf9aa6b7eff8ca4735ca)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ee758c699ccabf73bb66e66e3032990a2303976105a090282febe5b2ab5039eb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0cf9ba209e9286e4408639ba8b848e2ca28676c461545ef7280e97546b5ba123)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5b857c441c120392ee86675630c362ae4924106294d42963d0ec8de7fbe6270f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30b9c51f23459d9c1ae028b2bec75ea8f36e13a37176e3fc1a59f66450a25da9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

    @builtins.property
    @jsii.member(jsii_name="operatorInput")
    def operator_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "operatorInput"))

    @builtins.property
    @jsii.member(jsii_name="valuesInput")
    def values_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "valuesInput"))

    @builtins.property
    @jsii.member(jsii_name="operator")
    def operator(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "operator"))

    @operator.setter
    def operator(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fd57223628e4826e1f4838f6e9f0f9514ec93c9802b83a6e2fbdfae224adf5d0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5828800fd91606113bd83e71a57f1260f6ccc75172b85df5296011ca122f0434)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93adfe926f0591b9656e8cb9b17e93f07187a19013a11912cbc8fcd09d579783)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionList",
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
            type_hints = cached_type_hints(_typecheckingstub__00a53c0dc12c0a08aaa65634feae740899c2bfa01e6f98c529479c2767154beb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__15a4a4041b0f8799bb7a3b55a911b665e7544aaa4fe2cfc776833057da6bb1a7)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementCondition"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementCondition"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementCondition"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a573ea1ad1b501ab17bba87cdedac4a05247ef2122d5014fa562d8e6742c3025)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b656ef4fa83c5704480ff2b66a806564050bc87d9095dc44afd58b927fce2aed)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putBooleanExpression")
    def put_boolean_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__84d440e3e026ef06066656b27e7f6c893ad2f55a0e44489187d67f7b9493d412)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBooleanExpression", [value]))

    @jsii.member(jsii_name="putIpExpression")
    def put_ip_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__14a6f7496fce23816a5d8baaa61fb15faac6da5dcfa3761a6f437b0e39275837)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIpExpression", [value]))

    @jsii.member(jsii_name="putIpv6Expression")
    def put_ipv6_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b71fc450dc4eff620816cc23c9aff9e1c59aa5bb862f098eda831b606854c93)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIpv6Expression", [value]))

    @jsii.member(jsii_name="putStringExpression")
    def put_string_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30d6e55da2a63f866f9611486aced7c76e80b480087d4583bf88a9bc798edd23)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStringExpression", [value]))

    @jsii.member(jsii_name="putTlsExpression")
    def put_tls_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ddafb57db7fd7afaebfb5f1990d7a89d80d9ee95fd89082b1277a828db661d9b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTlsExpression", [value]))

    @jsii.member(jsii_name="resetBooleanExpression")
    def reset_boolean_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBooleanExpression", []))

    @jsii.member(jsii_name="resetIpExpression")
    def reset_ip_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIpExpression", []))

    @jsii.member(jsii_name="resetIpv6Expression")
    def reset_ipv6_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIpv6Expression", []))

    @jsii.member(jsii_name="resetStringExpression")
    def reset_string_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStringExpression", []))

    @jsii.member(jsii_name="resetTlsExpression")
    def reset_tls_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTlsExpression", []))

    @builtins.property
    @jsii.member(jsii_name="booleanExpression")
    def boolean_expression(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionList", jsii.get(self, "booleanExpression"))

    @builtins.property
    @jsii.member(jsii_name="ipExpression")
    def ip_expression(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionList", jsii.get(self, "ipExpression"))

    @builtins.property
    @jsii.member(jsii_name="ipv6Expression")
    def ipv6_expression(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionList", jsii.get(self, "ipv6Expression"))

    @builtins.property
    @jsii.member(jsii_name="stringExpression")
    def string_expression(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionList", jsii.get(self, "stringExpression"))

    @builtins.property
    @jsii.member(jsii_name="tlsExpression")
    def tls_expression(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionList", jsii.get(self, "tlsExpression"))

    @builtins.property
    @jsii.member(jsii_name="booleanExpressionInput")
    def boolean_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression"]]], jsii.get(self, "booleanExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="ipExpressionInput")
    def ip_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpExpression"]]], jsii.get(self, "ipExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="ipv6ExpressionInput")
    def ipv6_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression"]]], jsii.get(self, "ipv6ExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="stringExpressionInput")
    def string_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]], jsii.get(self, "stringExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="tlsExpressionInput")
    def tls_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]], jsii.get(self, "tlsExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementCondition"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementCondition"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementCondition"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e3849c0e7588f77d36590f7cc9d2dee83b9731fb0c005d1aba46889b9e0d646e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionStringExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#values MailmanagerTrafficPolicy#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d349bac9e265886431ba915a3a9c71e392ef77c97bf46aba64a071a210239e92)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument values", value=values, expected_type=type_hints["values"])
            check_type(argname="argument evaluate", value=evaluate, expected_type=type_hints["evaluate"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
            "values": values,
        }
        if evaluate is not None:
            self._values["evaluate"] = evaluate

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#values MailmanagerTrafficPolicy#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionStringExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"analysis": "analysis", "attribute": "attribute"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        attribute: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analysis MailmanagerTrafficPolicy#analysis}
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a560a4da7f9627a31922f475814c75f9f11d1c5f67a1db2c69e42b9c1dde1716)
            check_type(argname="argument analysis", value=analysis, expected_type=type_hints["analysis"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if analysis is not None:
            self._values["analysis"] = analysis
        if attribute is not None:
            self._values["attribute"] = attribute

    @builtins.property
    def analysis(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analysis MailmanagerTrafficPolicy#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.'''
        result = self._values.get("attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analyzer MailmanagerTrafficPolicy#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#result_field MailmanagerTrafficPolicy#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4b3c00aa090f01c21b6c4cafd5a9cf1d945f527fe6336059a133cd273c3387b1)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#analyzer MailmanagerTrafficPolicy#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#result_field MailmanagerTrafficPolicy#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__e4d758935ac86c9f695408bbad52be5762a96439b2e356111918c498a9bb5a19)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1758e46e7546d789fd35b0426e96df8873a585e9cb886636fc32875a764e1f5f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__56ca956a72e9555c13eb76df3773a846e58e9ac801551fa8695981a1239c332e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__667c745376fe802141b1779fe25cd55749d97f8194cfdff57270284f04f654bc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="analyzerInput")
    def analyzer_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "analyzerInput"))

    @builtins.property
    @jsii.member(jsii_name="resultFieldInput")
    def result_field_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "resultFieldInput"))

    @builtins.property
    @jsii.member(jsii_name="analyzer")
    def analyzer(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "analyzer"))

    @analyzer.setter
    def analyzer(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9aa37ead7794344f2befa19e5c98f9aa00ff17c3036d8f76688d2c15dffe90dc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4bbcf501247217fc02fdf48e12d567c2507bca3f5a8b8c0430b416e0cb12cb8d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2c640efa95f6dc9acd594f07ac340897679af965be5b44e4da1dfe1c1d2b94f7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__ee3f2600debac873c60eae5d7ea703b4bf7b5529c14fc29efed94c67239dfe0b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ee8325bad255b5f14a3988ccf804fa1bfa1fd9adc4ca70adee23cfb0ee6bfb23)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8294c150dd023396fd6b958f9716cf56971553b42c7b1b7cc7851a36e8240205)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__8553de6f6cd176d81be4ed1d7196753580bbc33b12d436392f31b37bb55d7469)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b50171c0641a149af89cab521bf29250419108a12c541c3526de8a4a53da8d1f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAnalysis", [value]))

    @jsii.member(jsii_name="resetAnalysis")
    def reset_analysis(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAnalysis", []))

    @jsii.member(jsii_name="resetAttribute")
    def reset_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAttribute", []))

    @builtins.property
    @jsii.member(jsii_name="analysis")
    def analysis(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d60289512a5279fe86ea67a034e335f2c3cf6180ffb10ff6e9dcedfe66d0838d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__50f52b4c5cfedb6df03eb79d4063e9ba23efa09e913845319c89510784a3b99d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__2ae9bb33ec63697b1259566ba77126c2fd75f33ade16daed91308d36405829bc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__650ac7d20ce9ab298251e7bee38740f6b2c9b763349f22f8a0df033655f32b50)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b4fd7c338df61c377a3a5f994c465dbd486e8a45f10bf99381df63d8c20e0c88)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__3558ced835952450ed703df34a30a6192eb0c9b7f6ae7979c5e5659e7efef72e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a8444689b6e708c80a2e2f907d379e5bc84b23658d164dea1f71fec472e921e2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

    @builtins.property
    @jsii.member(jsii_name="operatorInput")
    def operator_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "operatorInput"))

    @builtins.property
    @jsii.member(jsii_name="valuesInput")
    def values_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "valuesInput"))

    @builtins.property
    @jsii.member(jsii_name="operator")
    def operator(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "operator"))

    @operator.setter
    def operator(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a6d1dd83654e7491d04a156a2d3fa913d401945fc4059f4f12fabf8886535115)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17c4c432a170527bbf70135d3ea2e7695cd15538cb04c1d802201cedaa0148ed)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionStringExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f02ad026958e5cbac07982d09a5c37df97432e2aaacee9ea59cb5dc4f64594d6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "value": "value", "evaluate": "evaluate"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        value: builtins.str,
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#value MailmanagerTrafficPolicy#value}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a85a0c954d78c66438971c255666d00365123fa29bb64de334c111157fd7f114)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
            check_type(argname="argument evaluate", value=evaluate, expected_type=type_hints["evaluate"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
            "value": value,
        }
        if evaluate is not None:
            self._values["evaluate"] = evaluate

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#operator MailmanagerTrafficPolicy#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#value MailmanagerTrafficPolicy#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#evaluate MailmanagerTrafficPolicy#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"attribute": "attribute"},
)
class MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate:
    def __init__(self, *, attribute: builtins.str) -> None:
        '''
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fee290b50ee1867a86be3fac6a80ecae3a883704c1e29336d9e004a95b48a295)
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "attribute": attribute,
        }

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_traffic_policy#attribute MailmanagerTrafficPolicy#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__f193f69117418562c1cea9f57f4836c3cd0233d2c9a613d7598dd40ca9e0cabf)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4c85b7ef18a32fb37448b05bbeea1c19059dd47149acc88e23226037a92f78d8)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9721ef494064a019ad4fc597e9b668b023a3d1620a510868025f3c65f937d42f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1ca4327549f4303fbf5def0fca4bf5dbaefffd3c0af0fe6eae6294f368e64d44)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3a3c5f16ea8b25d823fcd1b123509a0978dfb8dd01eb0c3f4168c305f6091797)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7489bd081e40307fb476ca3e8d26cc80fbf44c4804f5df90f10fc3841e898cd4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__f71e3d659fa29912717987ea0c4793af8f0b5d88851da0af0cd25f8f9d8ab2b1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93d4d0ee79bd3f020cd11cf8e9219c17407c1be7bfec9f7cbd7a7ffee4f3dfa9)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1c3bb9c8f22c27946016d5c6191e1801efe41b6e0a5b0974b5af81a2c5ca9d75)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c5c0b7709c40c6dbbe4ea0bd56d344590bfac7a1eeca1dfd76fe7ba2ab67cd3f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c1927db8c70eddaed880a920882269d975ebfe68d3aac38983b901e8ecf6ff2a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(
        self,
    ) -> "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

    @builtins.property
    @jsii.member(jsii_name="operatorInput")
    def operator_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "operatorInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="operator")
    def operator(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "operator"))

    @operator.setter
    def operator(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c1bf9cec3a011c711679bdcb1203bb1fa86e755a181e8eb84bf6bc1dc7f48d6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "value"))

    @value.setter
    def value(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__038394e196267420f4e7618bd8747061aa024db81bc7498de6d9f782422ba1b7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7e5cf714209327725442a61bc96dbdb4518d74620ff25c657eafc1af30a7f179)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementList",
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
            type_hints = cached_type_hints(_typecheckingstub__d09b7e0ee4cd0db5401424f41918991433491b2150643974b3fe3da8cd604ee5)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerTrafficPolicyPolicyStatementOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__60ddb9d27ab85d059f000ec44df870c81ffbb596ec2c1325e893b5f25f41d4d2)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatement"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatement"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatement"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__28e27fdf64fffa56e4dd1704e134e40e122b6ae0055b7d77b4180dd1e01db487)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerTrafficPolicyPolicyStatementOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerTrafficPolicy.MailmanagerTrafficPolicyPolicyStatementOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__db2247652b1000fb2cf21547afd744d76e76c3eee5cd730a6fc081e5459eb825)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putCondition")
    def put_condition(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerTrafficPolicyPolicyStatementCondition", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__25d504dcc80e7a2ec024d9662f8858ba912c5187a484acd5fea032611c3fd8bd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCondition", [value]))

    @jsii.member(jsii_name="resetCondition")
    def reset_condition(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCondition", []))

    @builtins.property
    @jsii.member(jsii_name="condition")
    def condition(self) -> "MailmanagerTrafficPolicyPolicyStatementConditionList":
        return typing.cast("MailmanagerTrafficPolicyPolicyStatementConditionList", jsii.get(self, "condition"))

    @builtins.property
    @jsii.member(jsii_name="actionInput")
    def action_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionInput"))

    @builtins.property
    @jsii.member(jsii_name="conditionInput")
    def condition_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementCondition"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerTrafficPolicyPolicyStatementCondition"]]], jsii.get(self, "conditionInput"))

    @builtins.property
    @jsii.member(jsii_name="action")
    def action(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "action"))

    @action.setter
    def action(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fb7ebe56e8f4c62a471a69c190ab90d6b77754616024c813593a5e87a75b95d5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "action", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatement"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatement"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerTrafficPolicyPolicyStatement"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bbc0f455e73603f1eaaf62eed93af2da8fbd5bb39e46f16333cf6f9f2fd2e3ee)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "MailmanagerTrafficPolicy",
    "MailmanagerTrafficPolicyConfig",
    "MailmanagerTrafficPolicyPolicyStatement",
    "MailmanagerTrafficPolicyPolicyStatementCondition",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisList",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysisOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructList",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateList",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionList",
    "MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpExpression",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateList",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluateOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionList",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateList",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluateOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionList",
    "MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionList",
    "MailmanagerTrafficPolicyPolicyStatementConditionOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpression",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisList",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysisOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateList",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionList",
    "MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression",
    "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate",
    "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateList",
    "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluateOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionList",
    "MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionOutputReference",
    "MailmanagerTrafficPolicyPolicyStatementList",
    "MailmanagerTrafficPolicyPolicyStatementOutputReference",
]

publication.publish()

def _typecheckingstub__66e2025b56be7255bdccb1f694d1ad8fe4f09c463eb57f49bd4f6cb24acae277(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    default_action: builtins.str,
    name: builtins.str,
    max_message_size_bytes: typing.Optional[jsii.Number] = None,
    policy_statement: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatement, typing.Dict[builtins.str, typing.Any]]]]] = None,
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

def _typecheckingstub__2dcd89c8680c2c3cf2db6fe6efd4c4d338fbf6d1c15863f8f0bed1940e6de65f(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8c829410a2104135148b5cb047fc83f4e163b2fff89c4539ff5e678f63bc7e61(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatement, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__45deec0cb9dc9cf32e3431929e81eea0527e97f7ba55b32a3b40d2c6c64d3157(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d3fe967cf03bc9407194b88cabf86ca586cc3a97ef16c4ed44d31c24c5125745(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9dc42c366dd07d52de673cbad9302d56c30ce6dc4f4c3f2d0491902f91a63f61(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa881cfc6497b409a2fb74308a0d616053c941b98372128004abce3c34580afb(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56477d15a6a1dffef03eaf0dd982dcbed672acc5988a37a1d725bebc416c918e(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bbf1478355da2aa974c3438df5d1f431c722a83d10b7f023a2051da501f122c6(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    default_action: builtins.str,
    name: builtins.str,
    max_message_size_bytes: typing.Optional[jsii.Number] = None,
    policy_statement: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatement, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f20af98fe7aafd341fd03b1112429fc195683043f02649e3541a7cbd041bbef7(
    *,
    action: builtins.str,
    condition: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementCondition, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c3afd6bea6b9c43fd5f6739776e76277cb20827c46e672b75b2e6ed26dc6a58(
    *,
    boolean_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ip_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ipv6_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    string_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionStringExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tls_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__135af0513de04ee44900660ccc0d0b082292b738748e72f98ac50cbba49d4f24(
    *,
    operator: builtins.str,
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__797b5a9b44ae755cb9196f95f692b0f3301725fa69e28dddeb6d2def7080d5b9(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    is_in_address_list: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d527464ae01c1b9f3e078b8b4c6d02269fc3df7a7f5865f2f05089d52a4a7a01(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2727f535fabcf4e8c4d9db1ab7f3f9738028ee731edb175304b62497aea324aa(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9dd2ee8fd35c6d34ec56c172da7d30422877734cb086effcc818e78e4be89c50(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__378c98f9ea67871e30c8f951c6078771d4a9bc117ba5737d401dcd6c773a558c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c77b91317e355d5b70357b71a8fa4e49a39e0dc1ea207c9c8960c2c16aa85dad(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__59f2d1a400d607d9fe6cfc7c4500c98d498e9faf0eb4deb5aef626fd8f02fb27(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__29d776aa5ef9a3c506404f3351b62dbeb0163c541ddab0f1aa78993a99f5cc5a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8592d52dee5f10541c37483574223fb8bebc80dedb73f321549bdc6fd7e8d955(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0b089af748afd136f6b8231611a03eb4ac4abe964936473854bed32dd73f390b(
    *,
    address_lists: typing.Sequence[builtins.str],
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55e7908e8688f4ca8e606b1d22c86680c1c77522b42c9b98c04241f53b93d948(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e818c4f749a3a46d7433eeaa1db6197c798336f7e694f85f1fdda07ffdaeb0bf(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__504dfa5c69b214c286f78282561ccec2e6b74009588ed7d67253a7bbe5ae56e0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d4aec17fe213db739f8d653fae22ce99ebcdbb5c04a8f6c2eefc5de8ad2f6eb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__988520799ad368d57be31c0e13ef641080ab295ef4ba46d8b54832415cd5fa2d(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b5a68cf384e9681e3c03923b71eacbada0d40a8ccd29744e10c3d3d5aeb4d09(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__116de2a3168bbda0789772ff396fd14a488462cd5029892b30ea5244303d0814(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d22aed91f3688a3a37f3723de7d156e2d52c9459ad06374924b274252401bffb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83016994d889674498b09a49bbb606a09fdcac1db9ee070b17e482b377895656(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__46104c8ec3ba541972e1aaaacda0bd8af7389a2e6eeac4c95bc20c45317d9f46(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d00df58466e1b9148618127ca62f4f25854b2664b230f2b9624b78869aae3808(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee5c7636243ce75efe48109880eafc04bf93a4ad47ae84cf0788d572ee68e9c1(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f5e503e5971fc51bfbbc26182c83a1e023d5f04eb9a43336e6382291ff2ef8f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluateIsInAddressListStruct, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4841529fbe8d0f50d277863c919df5fa59b7ae4dfc673a0001f036c72e16f5a1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a7d76bfc8f684cce8f0fda0c79faaed9087281cba5075d98971492422d89c82(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a67b3a3970b3b2862a5743f546dbafcb9c41e4fa3d2297ef51b5c88e751ae4ff(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__751e849817238252f0e6575d468f1ccfefe29122aa76d461f60dba06cbe54d97(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__85bc87b7df62798201fb0209d98d5e3349267d1259e59610027e9487d5defc40(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__236d8f7f6160b37c97a202f937def1d68c9ed3695478b2019488728f206d3883(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f907cbfbede1c6ad2ca147e64df487d9092ec78ae8449acbb1b875f5554b737(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7d28a692bcfe0c94bb0635bbd2e5c6be0b84ac8df250aa3997a96d0e88fea5b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e071fc475fc920d5528581110890ce8329a227068e07f98168a32f94e6620b5c(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f18e656dbd16df62b34f7fa6669d135efa8ce6a5924b8be66d3165379dd711b(
    *,
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__669c236979a83da5aa2c34024e60ca9979a178d08159eb66f6a50995362581fd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef1218b20d247975054306182639c4bbdbdae832ac1bd36984b3609c6593e6cb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c8f6f24b48e16dee7534aaac0e854ba8c4f193140172c462928ca7f36f0772b1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__911824b1b6f92b48e9ddf7327a342d6c52339f78f7b94717ca8c90b81e7cc429(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c479d29fd6036d3dcde7dba0d74ccea8224d4389cf2dd980def0453e541f904a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a4aef56a00c9e6832340df08abb132462474bc410603c08a9111368602af4ec7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__77dff1fa8a46697868853b7d965dfb4534a6430cd6069b20c89c2b6b10a95ae7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__96893cb9af9c2dfc4e5d6994372544143defc6fd9495ad01915b9797d04e8ae4(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__32c929dad04cffb3d3b9628c561fe0ab8c144952035f4cc9380347c3a602bac7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionIpExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c56ca7db678ae74eaecdfeca4d5a1cf9e3de15b7d2c72d63272656f3682cf9a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8de422a7796f72ab217d41769e1c8d93e41559edac8fd3a141b0ab2453a8a5db(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__72096d0d5bf85167c0de328212dd1f706948bd6535ee80c88103126bc745d605(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__47318fa83ae3ebd8387e7d7446c27ded33192e238395737f76b20241b026ee3e(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b704a887c2e5ab9b1e43ab1d7c13e165dfc6d7165585fb31591ec01c0283c939(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionIpExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3183bd632710b213db025e0dbdc74376a80aadabbef4fab7054c848cb1c0246c(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f20cf16656ed88c98c61ef790bba2b82bcca288ff317049dee04bdc8c0a40781(
    *,
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e7e0429d08d528563f11e2ed14a28ab2a577d9a16485fbd4112ace65769602b7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9dafa585ec347a97387b46da80a64db16f413ff9a82c1713e90dd3e405bdbb26(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8a8bbd7b9aa78dcaab0df2a2e22cf7ce1df7148f7d2fa55badaac796c7308ea(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd56ff815cf12a182cefc7ffc685909046d7be927367fd427da976e41381e010(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__85796697fb971558582e4992090e5a1e5a1e7c43bb093dc7c2c8c12b2371ce9b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1adda2561bfca2876dbe2e43ca410d4d7b7b87e99a11f4e617941c2a41cf6805(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bf4b505cc5879882e6684e3ac5cea4f06a7793f848aadf9aa6b7eff8ca4735ca(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee758c699ccabf73bb66e66e3032990a2303976105a090282febe5b2ab5039eb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0cf9ba209e9286e4408639ba8b848e2ca28676c461545ef7280e97546b5ba123(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b857c441c120392ee86675630c362ae4924106294d42963d0ec8de7fbe6270f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30b9c51f23459d9c1ae028b2bec75ea8f36e13a37176e3fc1a59f66450a25da9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpv6ExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fd57223628e4826e1f4838f6e9f0f9514ec93c9802b83a6e2fbdfae224adf5d0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5828800fd91606113bd83e71a57f1260f6ccc75172b85df5296011ca122f0434(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93adfe926f0591b9656e8cb9b17e93f07187a19013a11912cbc8fcd09d579783(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00a53c0dc12c0a08aaa65634feae740899c2bfa01e6f98c529479c2767154beb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__15a4a4041b0f8799bb7a3b55a911b665e7544aaa4fe2cfc776833057da6bb1a7(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a573ea1ad1b501ab17bba87cdedac4a05247ef2122d5014fa562d8e6742c3025(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementCondition]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b656ef4fa83c5704480ff2b66a806564050bc87d9095dc44afd58b927fce2aed(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__84d440e3e026ef06066656b27e7f6c893ad2f55a0e44489187d67f7b9493d412(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionBooleanExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14a6f7496fce23816a5d8baaa61fb15faac6da5dcfa3761a6f437b0e39275837(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b71fc450dc4eff620816cc23c9aff9e1c59aa5bb862f098eda831b606854c93(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionIpv6Expression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30d6e55da2a63f866f9611486aced7c76e80b480087d4583bf88a9bc798edd23(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionStringExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ddafb57db7fd7afaebfb5f1990d7a89d80d9ee95fd89082b1277a828db661d9b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e3849c0e7588f77d36590f7cc9d2dee83b9731fb0c005d1aba46889b9e0d646e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementCondition]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d349bac9e265886431ba915a3a9c71e392ef77c97bf46aba64a071a210239e92(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a560a4da7f9627a31922f475814c75f9f11d1c5f67a1db2c69e42b9c1dde1716(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    attribute: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4b3c00aa090f01c21b6c4cafd5a9cf1d945f527fe6336059a133cd273c3387b1(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4d758935ac86c9f695408bbad52be5762a96439b2e356111918c498a9bb5a19(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1758e46e7546d789fd35b0426e96df8873a585e9cb886636fc32875a764e1f5f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56ca956a72e9555c13eb76df3773a846e58e9ac801551fa8695981a1239c332e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__667c745376fe802141b1779fe25cd55749d97f8194cfdff57270284f04f654bc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9aa37ead7794344f2befa19e5c98f9aa00ff17c3036d8f76688d2c15dffe90dc(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4bbcf501247217fc02fdf48e12d567c2507bca3f5a8b8c0430b416e0cb12cb8d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c640efa95f6dc9acd594f07ac340897679af965be5b44e4da1dfe1c1d2b94f7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee3f2600debac873c60eae5d7ea703b4bf7b5529c14fc29efed94c67239dfe0b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee8325bad255b5f14a3988ccf804fa1bfa1fd9adc4ca70adee23cfb0ee6bfb23(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8294c150dd023396fd6b958f9716cf56971553b42c7b1b7cc7851a36e8240205(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8553de6f6cd176d81be4ed1d7196753580bbc33b12d436392f31b37bb55d7469(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b50171c0641a149af89cab521bf29250419108a12c541c3526de8a4a53da8d1f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d60289512a5279fe86ea67a034e335f2c3cf6180ffb10ff6e9dcedfe66d0838d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__50f52b4c5cfedb6df03eb79d4063e9ba23efa09e913845319c89510784a3b99d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2ae9bb33ec63697b1259566ba77126c2fd75f33ade16daed91308d36405829bc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__650ac7d20ce9ab298251e7bee38740f6b2c9b763349f22f8a0df033655f32b50(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b4fd7c338df61c377a3a5f994c465dbd486e8a45f10bf99381df63d8c20e0c88(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionStringExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3558ced835952450ed703df34a30a6192eb0c9b7f6ae7979c5e5659e7efef72e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a8444689b6e708c80a2e2f907d379e5bc84b23658d164dea1f71fec472e921e2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionStringExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a6d1dd83654e7491d04a156a2d3fa913d401945fc4059f4f12fabf8886535115(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17c4c432a170527bbf70135d3ea2e7695cd15538cb04c1d802201cedaa0148ed(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f02ad026958e5cbac07982d09a5c37df97432e2aaacee9ea59cb5dc4f64594d6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionStringExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a85a0c954d78c66438971c255666d00365123fa29bb64de334c111157fd7f114(
    *,
    operator: builtins.str,
    value: builtins.str,
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fee290b50ee1867a86be3fac6a80ecae3a883704c1e29336d9e004a95b48a295(
    *,
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f193f69117418562c1cea9f57f4836c3cd0233d2c9a613d7598dd40ca9e0cabf(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4c85b7ef18a32fb37448b05bbeea1c19059dd47149acc88e23226037a92f78d8(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9721ef494064a019ad4fc597e9b668b023a3d1620a510868025f3c65f937d42f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ca4327549f4303fbf5def0fca4bf5dbaefffd3c0af0fe6eae6294f368e64d44(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a3c5f16ea8b25d823fcd1b123509a0978dfb8dd01eb0c3f4168c305f6091797(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7489bd081e40307fb476ca3e8d26cc80fbf44c4804f5df90f10fc3841e898cd4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f71e3d659fa29912717987ea0c4793af8f0b5d88851da0af0cd25f8f9d8ab2b1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93d4d0ee79bd3f020cd11cf8e9219c17407c1be7bfec9f7cbd7a7ffee4f3dfa9(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c3bb9c8f22c27946016d5c6191e1801efe41b6e0a5b0974b5af81a2c5ca9d75(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c5c0b7709c40c6dbbe4ea0bd56d344590bfac7a1eeca1dfd76fe7ba2ab67cd3f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c1927db8c70eddaed880a920882269d975ebfe68d3aac38983b901e8ecf6ff2a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementConditionTlsExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8c1bf9cec3a011c711679bdcb1203bb1fa86e755a181e8eb84bf6bc1dc7f48d6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__038394e196267420f4e7618bd8747061aa024db81bc7498de6d9f782422ba1b7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7e5cf714209327725442a61bc96dbdb4518d74620ff25c657eafc1af30a7f179(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatementConditionTlsExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d09b7e0ee4cd0db5401424f41918991433491b2150643974b3fe3da8cd604ee5(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60ddb9d27ab85d059f000ec44df870c81ffbb596ec2c1325e893b5f25f41d4d2(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__28e27fdf64fffa56e4dd1704e134e40e122b6ae0055b7d77b4180dd1e01db487(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerTrafficPolicyPolicyStatement]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__db2247652b1000fb2cf21547afd744d76e76c3eee5cd730a6fc081e5459eb825(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25d504dcc80e7a2ec024d9662f8858ba912c5187a484acd5fea032611c3fd8bd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerTrafficPolicyPolicyStatementCondition, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb7ebe56e8f4c62a471a69c190ab90d6b77754616024c813593a5e87a75b95d5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bbc0f455e73603f1eaaf62eed93af2da8fbd5bb39e46f16333cf6f9f2fd2e3ee(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerTrafficPolicyPolicyStatement]],
) -> None:
    """Type checking stubs"""
    pass
