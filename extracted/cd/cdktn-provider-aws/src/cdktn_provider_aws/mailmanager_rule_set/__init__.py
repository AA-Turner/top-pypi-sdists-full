r'''
# `aws_mailmanager_rule_set`

Refer to the Terraform Registry for docs: [`aws_mailmanager_rule_set`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set).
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


class MailmanagerRuleSet(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSet",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set aws_mailmanager_rule_set}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        name: builtins.str,
        region: typing.Optional[builtins.str] = None,
        rule: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRule", typing.Dict[builtins.str, typing.Any]]]]] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set aws_mailmanager_rule_set} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#name MailmanagerRuleSet#name}.
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#region MailmanagerRuleSet#region}
        :param rule: rule block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#rule MailmanagerRuleSet#rule}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#tags MailmanagerRuleSet#tags}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b9df0abf7984413f5d63df1c6d1fe48160185a93fd684968e61bffbb6f9e9396)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = MailmanagerRuleSetConfig(
            name=name,
            region=region,
            rule=rule,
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
        '''Generates CDKTN code for importing a MailmanagerRuleSet resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the MailmanagerRuleSet to import.
        :param import_from_id: The id of the existing MailmanagerRuleSet that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the MailmanagerRuleSet to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8c27dde902228b670f92544e85ba59bb7ac80cadde945c2434c0b29d50246c05)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putRule")
    def put_rule(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRule", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__744f57827a955231f15a15a8eab5054ea699bcf27e976c245ada899bbae2ffd8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRule", [value]))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetRule")
    def reset_rule(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRule", []))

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
    @jsii.member(jsii_name="createdDate")
    def created_date(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createdDate"))

    @builtins.property
    @jsii.member(jsii_name="id")
    def id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "id"))

    @builtins.property
    @jsii.member(jsii_name="lastModificationDate")
    def last_modification_date(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "lastModificationDate"))

    @builtins.property
    @jsii.member(jsii_name="rule")
    def rule(self) -> "MailmanagerRuleSetRuleList":
        return typing.cast("MailmanagerRuleSetRuleList", jsii.get(self, "rule"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleInput")
    def rule_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRule"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRule"]]], jsii.get(self, "ruleInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1530ee9e1a3064252e41f415ef28a47e006f2c0b75f4316f038701ea6c288d09)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd76667ac421809fd07c7732c87655c82ac21598c7fc8050d6eb94818f71c6cf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f0ed489666b5b74d62981a2abbfce2fccdef1a966a2e71cdfbd96480687cd674)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetConfig",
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
        "region": "region",
        "rule": "rule",
        "tags": "tags",
    },
)
class MailmanagerRuleSetConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        region: typing.Optional[builtins.str] = None,
        rule: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRule", typing.Dict[builtins.str, typing.Any]]]]] = None,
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
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#name MailmanagerRuleSet#name}.
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#region MailmanagerRuleSet#region}
        :param rule: rule block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#rule MailmanagerRuleSet#rule}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#tags MailmanagerRuleSet#tags}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__20728adeaaa74e0f333ddcd76d9b5106ccb86f8ac7550ab0dfa68881df81d71d)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument rule", value=rule, expected_type=type_hints["rule"])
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
        if region is not None:
            self._values["region"] = region
        if rule is not None:
            self._values["rule"] = rule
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#name MailmanagerRuleSet#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#region MailmanagerRuleSet#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def rule(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRule"]]]:
        '''rule block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#rule MailmanagerRuleSet#rule}
        '''
        result = self._values.get("rule")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRule"]]], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#tags MailmanagerRuleSet#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRule",
    jsii_struct_bases=[],
    name_mapping={
        "action": "action",
        "condition": "condition",
        "name": "name",
        "unless": "unless",
    },
)
class MailmanagerRuleSetRule:
    def __init__(
        self,
        *,
        action: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleAction", typing.Dict[builtins.str, typing.Any]]]]] = None,
        condition: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleCondition", typing.Dict[builtins.str, typing.Any]]]]] = None,
        name: typing.Optional[builtins.str] = None,
        unless: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnless", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param action: action block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action MailmanagerRuleSet#action}
        :param condition: condition block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#condition MailmanagerRuleSet#condition}
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#name MailmanagerRuleSet#name}.
        :param unless: unless block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#unless MailmanagerRuleSet#unless}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5a5984a91003aa2fc391cc617ae9f3166e68fb5491703ab4471c8aa43fd47b42)
            check_type(argname="argument action", value=action, expected_type=type_hints["action"])
            check_type(argname="argument condition", value=condition, expected_type=type_hints["condition"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument unless", value=unless, expected_type=type_hints["unless"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if action is not None:
            self._values["action"] = action
        if condition is not None:
            self._values["condition"] = condition
        if name is not None:
            self._values["name"] = name
        if unless is not None:
            self._values["unless"] = unless

    @builtins.property
    def action(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleAction"]]]:
        '''action block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action MailmanagerRuleSet#action}
        '''
        result = self._values.get("action")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleAction"]]], result)

    @builtins.property
    def condition(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleCondition"]]]:
        '''condition block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#condition MailmanagerRuleSet#condition}
        '''
        result = self._values.get("condition")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleCondition"]]], result)

    @builtins.property
    def name(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#name MailmanagerRuleSet#name}.'''
        result = self._values.get("name")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def unless(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnless"]]]:
        '''unless block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#unless MailmanagerRuleSet#unless}
        '''
        result = self._values.get("unless")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnless"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRule(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleAction",
    jsii_struct_bases=[],
    name_mapping={
        "add_header": "addHeader",
        "archive": "archive",
        "bounce": "bounce",
        "deliver_to_mailbox": "deliverToMailbox",
        "deliver_to_q_business": "deliverToQBusiness",
        "drop": "drop",
        "invoke_lambda": "invokeLambda",
        "publish_to_sns": "publishToSns",
        "relay": "relay",
        "replace_recipient": "replaceRecipient",
        "send": "send",
        "write_to_s3": "writeToS3",
    },
)
class MailmanagerRuleSetRuleAction:
    def __init__(
        self,
        *,
        add_header: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionAddHeader", typing.Dict[builtins.str, typing.Any]]]]] = None,
        archive: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionArchive", typing.Dict[builtins.str, typing.Any]]]]] = None,
        bounce: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionBounce", typing.Dict[builtins.str, typing.Any]]]]] = None,
        deliver_to_mailbox: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionDeliverToMailbox", typing.Dict[builtins.str, typing.Any]]]]] = None,
        deliver_to_q_business: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionDeliverToQBusiness", typing.Dict[builtins.str, typing.Any]]]]] = None,
        drop: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionDrop", typing.Dict[builtins.str, typing.Any]]]]] = None,
        invoke_lambda: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionInvokeLambda", typing.Dict[builtins.str, typing.Any]]]]] = None,
        publish_to_sns: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionPublishToSns", typing.Dict[builtins.str, typing.Any]]]]] = None,
        relay: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionRelay", typing.Dict[builtins.str, typing.Any]]]]] = None,
        replace_recipient: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionReplaceRecipient", typing.Dict[builtins.str, typing.Any]]]]] = None,
        send: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionSend", typing.Dict[builtins.str, typing.Any]]]]] = None,
        write_to_s3: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionWriteToS3", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param add_header: add_header block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#add_header MailmanagerRuleSet#add_header}
        :param archive: archive block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#archive MailmanagerRuleSet#archive}
        :param bounce: bounce block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#bounce MailmanagerRuleSet#bounce}
        :param deliver_to_mailbox: deliver_to_mailbox block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#deliver_to_mailbox MailmanagerRuleSet#deliver_to_mailbox}
        :param deliver_to_q_business: deliver_to_q_business block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#deliver_to_q_business MailmanagerRuleSet#deliver_to_q_business}
        :param drop: drop block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#drop MailmanagerRuleSet#drop}
        :param invoke_lambda: invoke_lambda block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#invoke_lambda MailmanagerRuleSet#invoke_lambda}
        :param publish_to_sns: publish_to_sns block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#publish_to_sns MailmanagerRuleSet#publish_to_sns}
        :param relay: relay block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#relay MailmanagerRuleSet#relay}
        :param replace_recipient: replace_recipient block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#replace_recipient MailmanagerRuleSet#replace_recipient}
        :param send: send block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#send MailmanagerRuleSet#send}
        :param write_to_s3: write_to_s3 block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#write_to_s3 MailmanagerRuleSet#write_to_s3}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e6db7e1c0dd8103293d5f9b2d2f97e4d19b178701a0afa7049a242e15fe5826f)
            check_type(argname="argument add_header", value=add_header, expected_type=type_hints["add_header"])
            check_type(argname="argument archive", value=archive, expected_type=type_hints["archive"])
            check_type(argname="argument bounce", value=bounce, expected_type=type_hints["bounce"])
            check_type(argname="argument deliver_to_mailbox", value=deliver_to_mailbox, expected_type=type_hints["deliver_to_mailbox"])
            check_type(argname="argument deliver_to_q_business", value=deliver_to_q_business, expected_type=type_hints["deliver_to_q_business"])
            check_type(argname="argument drop", value=drop, expected_type=type_hints["drop"])
            check_type(argname="argument invoke_lambda", value=invoke_lambda, expected_type=type_hints["invoke_lambda"])
            check_type(argname="argument publish_to_sns", value=publish_to_sns, expected_type=type_hints["publish_to_sns"])
            check_type(argname="argument relay", value=relay, expected_type=type_hints["relay"])
            check_type(argname="argument replace_recipient", value=replace_recipient, expected_type=type_hints["replace_recipient"])
            check_type(argname="argument send", value=send, expected_type=type_hints["send"])
            check_type(argname="argument write_to_s3", value=write_to_s3, expected_type=type_hints["write_to_s3"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if add_header is not None:
            self._values["add_header"] = add_header
        if archive is not None:
            self._values["archive"] = archive
        if bounce is not None:
            self._values["bounce"] = bounce
        if deliver_to_mailbox is not None:
            self._values["deliver_to_mailbox"] = deliver_to_mailbox
        if deliver_to_q_business is not None:
            self._values["deliver_to_q_business"] = deliver_to_q_business
        if drop is not None:
            self._values["drop"] = drop
        if invoke_lambda is not None:
            self._values["invoke_lambda"] = invoke_lambda
        if publish_to_sns is not None:
            self._values["publish_to_sns"] = publish_to_sns
        if relay is not None:
            self._values["relay"] = relay
        if replace_recipient is not None:
            self._values["replace_recipient"] = replace_recipient
        if send is not None:
            self._values["send"] = send
        if write_to_s3 is not None:
            self._values["write_to_s3"] = write_to_s3

    @builtins.property
    def add_header(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionAddHeader"]]]:
        '''add_header block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#add_header MailmanagerRuleSet#add_header}
        '''
        result = self._values.get("add_header")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionAddHeader"]]], result)

    @builtins.property
    def archive(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionArchive"]]]:
        '''archive block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#archive MailmanagerRuleSet#archive}
        '''
        result = self._values.get("archive")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionArchive"]]], result)

    @builtins.property
    def bounce(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionBounce"]]]:
        '''bounce block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#bounce MailmanagerRuleSet#bounce}
        '''
        result = self._values.get("bounce")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionBounce"]]], result)

    @builtins.property
    def deliver_to_mailbox(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToMailbox"]]]:
        '''deliver_to_mailbox block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#deliver_to_mailbox MailmanagerRuleSet#deliver_to_mailbox}
        '''
        result = self._values.get("deliver_to_mailbox")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToMailbox"]]], result)

    @builtins.property
    def deliver_to_q_business(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToQBusiness"]]]:
        '''deliver_to_q_business block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#deliver_to_q_business MailmanagerRuleSet#deliver_to_q_business}
        '''
        result = self._values.get("deliver_to_q_business")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToQBusiness"]]], result)

    @builtins.property
    def drop(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDrop"]]]:
        '''drop block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#drop MailmanagerRuleSet#drop}
        '''
        result = self._values.get("drop")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDrop"]]], result)

    @builtins.property
    def invoke_lambda(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionInvokeLambda"]]]:
        '''invoke_lambda block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#invoke_lambda MailmanagerRuleSet#invoke_lambda}
        '''
        result = self._values.get("invoke_lambda")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionInvokeLambda"]]], result)

    @builtins.property
    def publish_to_sns(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionPublishToSns"]]]:
        '''publish_to_sns block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#publish_to_sns MailmanagerRuleSet#publish_to_sns}
        '''
        result = self._values.get("publish_to_sns")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionPublishToSns"]]], result)

    @builtins.property
    def relay(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionRelay"]]]:
        '''relay block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#relay MailmanagerRuleSet#relay}
        '''
        result = self._values.get("relay")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionRelay"]]], result)

    @builtins.property
    def replace_recipient(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionReplaceRecipient"]]]:
        '''replace_recipient block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#replace_recipient MailmanagerRuleSet#replace_recipient}
        '''
        result = self._values.get("replace_recipient")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionReplaceRecipient"]]], result)

    @builtins.property
    def send(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionSend"]]]:
        '''send block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#send MailmanagerRuleSet#send}
        '''
        result = self._values.get("send")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionSend"]]], result)

    @builtins.property
    def write_to_s3(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionWriteToS3"]]]:
        '''write_to_s3 block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#write_to_s3 MailmanagerRuleSet#write_to_s3}
        '''
        result = self._values.get("write_to_s3")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionWriteToS3"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleAction(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionAddHeader",
    jsii_struct_bases=[],
    name_mapping={"header_name": "headerName", "header_value": "headerValue"},
)
class MailmanagerRuleSetRuleActionAddHeader:
    def __init__(
        self,
        *,
        header_name: builtins.str,
        header_value: builtins.str,
    ) -> None:
        '''
        :param header_name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#header_name MailmanagerRuleSet#header_name}.
        :param header_value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#header_value MailmanagerRuleSet#header_value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__55cf51b1b8bd4d66c9d2494fa1d294d547507281a99e2ae1978c29872182955e)
            check_type(argname="argument header_name", value=header_name, expected_type=type_hints["header_name"])
            check_type(argname="argument header_value", value=header_value, expected_type=type_hints["header_value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "header_name": header_name,
            "header_value": header_value,
        }

    @builtins.property
    def header_name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#header_name MailmanagerRuleSet#header_name}.'''
        result = self._values.get("header_name")
        assert result is not None, "Required property 'header_name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def header_value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#header_value MailmanagerRuleSet#header_value}.'''
        result = self._values.get("header_value")
        assert result is not None, "Required property 'header_value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionAddHeader(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionAddHeaderList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionAddHeaderList",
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
            type_hints = cached_type_hints(_typecheckingstub__ed8b1e84cfa7fab50b702db336b9c08f6e3b23e89d475bade475a5e12d6fabf4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionAddHeaderOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__735e84034dc9dd724ff0ed6cb03b705803807fe77bc7c03c379e920c65334ca2)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionAddHeaderOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionAddHeader"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionAddHeader"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionAddHeader"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__44daf171dc4b02b6e20b8d380d2c25b0036b5d7abab3757933432648df978e65)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionAddHeaderOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionAddHeaderOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__530a9ac393b4188fca99cb9689b56b8c5c32670964a7d544ddb5f7ffcabdc4a9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="headerNameInput")
    def header_name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "headerNameInput"))

    @builtins.property
    @jsii.member(jsii_name="headerValueInput")
    def header_value_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "headerValueInput"))

    @builtins.property
    @jsii.member(jsii_name="headerName")
    def header_name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "headerName"))

    @header_name.setter
    def header_name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__593f4a53e48d61956d96de9990d686c1b28e2f4d88a8707367551b4c77e77357)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "headerName", value)

    @builtins.property
    @jsii.member(jsii_name="headerValue")
    def header_value(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "headerValue"))

    @header_value.setter
    def header_value(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7f89d80d5203a22d4dd92d0a6d9ca4feb30885ab6684981eeb5ffec1b1bb515e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "headerValue", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionAddHeader"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionAddHeader"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionAddHeader"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__53ed3c8ef1337e1814b7b709daff7fb158bff0b502eef8ea38b0927597dabf4f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionArchive",
    jsii_struct_bases=[],
    name_mapping={
        "target_archive": "targetArchive",
        "action_failure_policy": "actionFailurePolicy",
    },
)
class MailmanagerRuleSetRuleActionArchive:
    def __init__(
        self,
        *,
        target_archive: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param target_archive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#target_archive MailmanagerRuleSet#target_archive}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a4074d7e16bae93738ff032cd65a89dc073c8e1c853da1b73506652b917c6869)
            check_type(argname="argument target_archive", value=target_archive, expected_type=type_hints["target_archive"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "target_archive": target_archive,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy

    @builtins.property
    def target_archive(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#target_archive MailmanagerRuleSet#target_archive}.'''
        result = self._values.get("target_archive")
        assert result is not None, "Required property 'target_archive' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionArchive(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionArchiveList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionArchiveList",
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
            type_hints = cached_type_hints(_typecheckingstub__c45b4f810cbeaa9d35082bf6d9236758822d53f466d28fec2f3785759dc36aa9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionArchiveOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2b05d182a0fb9d1f026b7b9c3c18a09761097d400c66a0936e059cca96f70ffb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionArchiveOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionArchive"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionArchive"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionArchive"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9b8b9534bca18437deab4db02b6a528055a2d5c266485e07a6b56fa663a68f45)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionArchiveOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionArchiveOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__9f39456835b8372454ba419f8bb939dd1b26a0724d5a255387b381d146efa59b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="targetArchiveInput")
    def target_archive_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "targetArchiveInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__46557f231c7c27d98542e977b9d2760fd342a51dd02674f861e0c51786caf4df)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="targetArchive")
    def target_archive(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "targetArchive"))

    @target_archive.setter
    def target_archive(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__98675f24263fac9aa7a4f4d592f5cb9a7d63b1cb07077b021fea8b9b6a77072e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "targetArchive", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionArchive"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionArchive"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionArchive"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ee1b9f98cc4699f6de117d994ffb61c8901fba3b2e179e71c973aca73f5bc29e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionBounce",
    jsii_struct_bases=[],
    name_mapping={
        "diagnostic_message": "diagnosticMessage",
        "role_arn": "roleArn",
        "sender": "sender",
        "smtp_reply_code": "smtpReplyCode",
        "status_code": "statusCode",
        "action_failure_policy": "actionFailurePolicy",
        "message": "message",
    },
)
class MailmanagerRuleSetRuleActionBounce:
    def __init__(
        self,
        *,
        diagnostic_message: builtins.str,
        role_arn: builtins.str,
        sender: builtins.str,
        smtp_reply_code: builtins.str,
        status_code: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
        message: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param diagnostic_message: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#diagnostic_message MailmanagerRuleSet#diagnostic_message}.
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.
        :param sender: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#sender MailmanagerRuleSet#sender}.
        :param smtp_reply_code: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#smtp_reply_code MailmanagerRuleSet#smtp_reply_code}.
        :param status_code: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#status_code MailmanagerRuleSet#status_code}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        :param message: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#message MailmanagerRuleSet#message}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7dc79d39d2120557a50d9281fad1342f831c328e9c06d062544d5cba76cc9b64)
            check_type(argname="argument diagnostic_message", value=diagnostic_message, expected_type=type_hints["diagnostic_message"])
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument sender", value=sender, expected_type=type_hints["sender"])
            check_type(argname="argument smtp_reply_code", value=smtp_reply_code, expected_type=type_hints["smtp_reply_code"])
            check_type(argname="argument status_code", value=status_code, expected_type=type_hints["status_code"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
            check_type(argname="argument message", value=message, expected_type=type_hints["message"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "diagnostic_message": diagnostic_message,
            "role_arn": role_arn,
            "sender": sender,
            "smtp_reply_code": smtp_reply_code,
            "status_code": status_code,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy
        if message is not None:
            self._values["message"] = message

    @builtins.property
    def diagnostic_message(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#diagnostic_message MailmanagerRuleSet#diagnostic_message}.'''
        result = self._values.get("diagnostic_message")
        assert result is not None, "Required property 'diagnostic_message' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def sender(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#sender MailmanagerRuleSet#sender}.'''
        result = self._values.get("sender")
        assert result is not None, "Required property 'sender' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def smtp_reply_code(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#smtp_reply_code MailmanagerRuleSet#smtp_reply_code}.'''
        result = self._values.get("smtp_reply_code")
        assert result is not None, "Required property 'smtp_reply_code' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def status_code(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#status_code MailmanagerRuleSet#status_code}.'''
        result = self._values.get("status_code")
        assert result is not None, "Required property 'status_code' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def message(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#message MailmanagerRuleSet#message}.'''
        result = self._values.get("message")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionBounce(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionBounceList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionBounceList",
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
            type_hints = cached_type_hints(_typecheckingstub__ef8da10fd18e437692d2ee2d35432ce2444da74860a330de1145df9d3a888b1b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionBounceOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cdd81e38d0affa3efbafd3438fea7357d6cbfc05f70ef823243f525ed0ce304c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionBounceOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionBounce"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionBounce"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionBounce"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c798ba9f4a11d27af25cbb4ba1c5815f9ae09c600fcaf0b5b2f6b372bf6f8d1d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionBounceOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionBounceOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d2fec47a908c13e62b41c9b6fda3fc4aeb3abbbc4c01887062562407cd14afd0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @jsii.member(jsii_name="resetMessage")
    def reset_message(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMessage", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="diagnosticMessageInput")
    def diagnostic_message_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "diagnosticMessageInput"))

    @builtins.property
    @jsii.member(jsii_name="messageInput")
    def message_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "messageInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="senderInput")
    def sender_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "senderInput"))

    @builtins.property
    @jsii.member(jsii_name="smtpReplyCodeInput")
    def smtp_reply_code_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "smtpReplyCodeInput"))

    @builtins.property
    @jsii.member(jsii_name="statusCodeInput")
    def status_code_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "statusCodeInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__249627af6ea6b7e25e0fdb25fd98b48b06e66f823614ca99f066b9b07cd81b0d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="diagnosticMessage")
    def diagnostic_message(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "diagnosticMessage"))

    @diagnostic_message.setter
    def diagnostic_message(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fba713f6a58a33153fbae712b9e3b76a905801ce24fed2789ebf5b23378bebae)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "diagnosticMessage", value)

    @builtins.property
    @jsii.member(jsii_name="message")
    def message(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "message"))

    @message.setter
    def message(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d274a45e4f6b49e958a12f3beffe8ee354e8828a53227e58be91cc588a185c05)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "message", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__80c79264fce5165fec0f99eb3897c40ba3c7a306af8ecb6a39175239cf07744e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="sender")
    def sender(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "sender"))

    @sender.setter
    def sender(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__298a1ded9e24f6b7d3ccc31eaf778009a17816b5eafeac3d6a18be5092ed222e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "sender", value)

    @builtins.property
    @jsii.member(jsii_name="smtpReplyCode")
    def smtp_reply_code(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "smtpReplyCode"))

    @smtp_reply_code.setter
    def smtp_reply_code(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7a193f7547132e2ab03b8085983694a55b79beec47105b43a34afe4e6f8af2ff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "smtpReplyCode", value)

    @builtins.property
    @jsii.member(jsii_name="statusCode")
    def status_code(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "statusCode"))

    @status_code.setter
    def status_code(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7af1d102e4375069f0e0bf6b2f0a19bbd6e0c8328819198359620a043ecdae5e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "statusCode", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionBounce"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionBounce"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionBounce"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4414ded0eeca6f1eac00f1e8afe2be7eb8e003f92387cffe44bf810f09fb1722)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDeliverToMailbox",
    jsii_struct_bases=[],
    name_mapping={
        "mailbox_arn": "mailboxArn",
        "role_arn": "roleArn",
        "action_failure_policy": "actionFailurePolicy",
    },
)
class MailmanagerRuleSetRuleActionDeliverToMailbox:
    def __init__(
        self,
        *,
        mailbox_arn: builtins.str,
        role_arn: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param mailbox_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mailbox_arn MailmanagerRuleSet#mailbox_arn}.
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a7a1a841af99701d56988f13b3f4aefb3550f34ee526406dd3e942cf334e8c62)
            check_type(argname="argument mailbox_arn", value=mailbox_arn, expected_type=type_hints["mailbox_arn"])
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "mailbox_arn": mailbox_arn,
            "role_arn": role_arn,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy

    @builtins.property
    def mailbox_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mailbox_arn MailmanagerRuleSet#mailbox_arn}.'''
        result = self._values.get("mailbox_arn")
        assert result is not None, "Required property 'mailbox_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionDeliverToMailbox(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionDeliverToMailboxList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDeliverToMailboxList",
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
            type_hints = cached_type_hints(_typecheckingstub__b15fcfbef900b4742d2bf3c69872e4ff848c5684eed65dfac1116c079453c575)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionDeliverToMailboxOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e652bbf119aae8876fa0b733722298511dd996cfab9bdfde5e2357a5beaf2836)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionDeliverToMailboxOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToMailbox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToMailbox"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToMailbox"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83c8400eb3808eb65322175488fdfef03f18ef7aa1038e67f6bc2b98133ab068)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionDeliverToMailboxOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDeliverToMailboxOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__eb5fc35e18f3cd74f3bf0ec2426e70875912e66ceb84bf5986a7641ec9e9493c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="mailboxArnInput")
    def mailbox_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mailboxArnInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a4828931a812c82d8edcbf87fae3a6343d6864ee8a1ac5f6a7f794dee26de71a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="mailboxArn")
    def mailbox_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mailboxArn"))

    @mailbox_arn.setter
    def mailbox_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b4be492e373b57a68efa6c31684d670ec4d07538107d51c3c74f88088a31e36)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mailboxArn", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4ca0423a47f7dd9f57adabeb89bd38958f95a71bdfd8b0a715282d12203a2964)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDeliverToMailbox"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDeliverToMailbox"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDeliverToMailbox"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6ff7f03f8a145a47ababfb014671534b5f0fd77d6c9d5b6d075a7f9686025474)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDeliverToQBusiness",
    jsii_struct_bases=[],
    name_mapping={
        "application_id": "applicationId",
        "index_id": "indexId",
        "role_arn": "roleArn",
        "action_failure_policy": "actionFailurePolicy",
    },
)
class MailmanagerRuleSetRuleActionDeliverToQBusiness:
    def __init__(
        self,
        *,
        application_id: builtins.str,
        index_id: builtins.str,
        role_arn: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param application_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#application_id MailmanagerRuleSet#application_id}.
        :param index_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#index_id MailmanagerRuleSet#index_id}.
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__efd7f7d1149cc924b1bedd951494a368cfb7c172345fb32e80e76e2f3c1847ff)
            check_type(argname="argument application_id", value=application_id, expected_type=type_hints["application_id"])
            check_type(argname="argument index_id", value=index_id, expected_type=type_hints["index_id"])
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "application_id": application_id,
            "index_id": index_id,
            "role_arn": role_arn,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy

    @builtins.property
    def application_id(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#application_id MailmanagerRuleSet#application_id}.'''
        result = self._values.get("application_id")
        assert result is not None, "Required property 'application_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def index_id(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#index_id MailmanagerRuleSet#index_id}.'''
        result = self._values.get("index_id")
        assert result is not None, "Required property 'index_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionDeliverToQBusiness(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionDeliverToQBusinessList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDeliverToQBusinessList",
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
            type_hints = cached_type_hints(_typecheckingstub__5ffcb0b823242640917860e15904a4fd7c5f72afa15421d42a50b2139eec55e8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionDeliverToQBusinessOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ffb4df5efdacadeeba62c7687d3b376890bb579aed0b377eb28cbf1031b99cf2)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionDeliverToQBusinessOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToQBusiness"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToQBusiness"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToQBusiness"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5a8fd80476d2ce037c28ed88b13c3d103d30c1103a888e5c850e8b3230803f5b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionDeliverToQBusinessOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDeliverToQBusinessOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__34789b45e66ce88015255a78d1cd43afdc392e6f1fafaeca06ec864af6f6e611)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="applicationIdInput")
    def application_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "applicationIdInput"))

    @builtins.property
    @jsii.member(jsii_name="indexIdInput")
    def index_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "indexIdInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cda172cb10a6781655f4b4ee387464860cdd81b373934e969d44d2bf2b4f01b5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="applicationId")
    def application_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "applicationId"))

    @application_id.setter
    def application_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e68b241678f889b54e25ba9d7d960a7b760e8764d29af5bb0aa893291e7ef7c4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "applicationId", value)

    @builtins.property
    @jsii.member(jsii_name="indexId")
    def index_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "indexId"))

    @index_id.setter
    def index_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ac6d9169b44e93784a09dd3a5d70b6ef6d7b89ae7b15f9dba93f814eb0d56380)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "indexId", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__519f0145c772b67df8d61a6833a56f86b655cd2556b693ae91d6cc25b068e25c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDeliverToQBusiness"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDeliverToQBusiness"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDeliverToQBusiness"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__152d740b20deb85fae5911ae7c26dd63912256e6f8698b9ae3f89a28f5074cff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDrop",
    jsii_struct_bases=[],
    name_mapping={},
)
class MailmanagerRuleSetRuleActionDrop:
    def __init__(self) -> None:
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionDrop(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionDropList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDropList",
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
            type_hints = cached_type_hints(_typecheckingstub__5bf151a24856a0d42a94913e090ce38ce9f21c85182bd0bb2dd1e39677a6ee80)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionDropOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c75c4e394315efb0dfec68118b33db955c2c6388f8e41684b90e9db4a663afeb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionDropOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDrop"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDrop"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDrop"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3371a9746f68b51c23b704c0743fcef183cdf326385a23071d4622350ac2ba20)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionDropOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionDropOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a2f6169c7ea9b2b228f7d7a70250379584eaec39f2761d17ab3f0d43baa252cd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDrop"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDrop"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionDrop"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ef381ab411a08484a6ac12d9e7638b7e2012b104be60a1c8a9833060d29e8405)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionInvokeLambda",
    jsii_struct_bases=[],
    name_mapping={
        "function_arn": "functionArn",
        "invocation_type": "invocationType",
        "role_arn": "roleArn",
        "action_failure_policy": "actionFailurePolicy",
        "retry_time_minutes": "retryTimeMinutes",
    },
)
class MailmanagerRuleSetRuleActionInvokeLambda:
    def __init__(
        self,
        *,
        function_arn: builtins.str,
        invocation_type: builtins.str,
        role_arn: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
        retry_time_minutes: typing.Optional[jsii.Number] = None,
    ) -> None:
        '''
        :param function_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#function_arn MailmanagerRuleSet#function_arn}.
        :param invocation_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#invocation_type MailmanagerRuleSet#invocation_type}.
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        :param retry_time_minutes: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#retry_time_minutes MailmanagerRuleSet#retry_time_minutes}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a8201f0f8926966659a6db7b976f68a69efef5572181f6ae1e6c9784a448894d)
            check_type(argname="argument function_arn", value=function_arn, expected_type=type_hints["function_arn"])
            check_type(argname="argument invocation_type", value=invocation_type, expected_type=type_hints["invocation_type"])
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
            check_type(argname="argument retry_time_minutes", value=retry_time_minutes, expected_type=type_hints["retry_time_minutes"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "function_arn": function_arn,
            "invocation_type": invocation_type,
            "role_arn": role_arn,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy
        if retry_time_minutes is not None:
            self._values["retry_time_minutes"] = retry_time_minutes

    @builtins.property
    def function_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#function_arn MailmanagerRuleSet#function_arn}.'''
        result = self._values.get("function_arn")
        assert result is not None, "Required property 'function_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def invocation_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#invocation_type MailmanagerRuleSet#invocation_type}.'''
        result = self._values.get("invocation_type")
        assert result is not None, "Required property 'invocation_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def retry_time_minutes(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#retry_time_minutes MailmanagerRuleSet#retry_time_minutes}.'''
        result = self._values.get("retry_time_minutes")
        return typing.cast(typing.Optional[jsii.Number], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionInvokeLambda(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionInvokeLambdaList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionInvokeLambdaList",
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
            type_hints = cached_type_hints(_typecheckingstub__52cc9b4894c44edba7ae14e3ca7d7a41b8b5f7f32514d9c65dab420fcbc4fcfd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionInvokeLambdaOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__97b8c3154b67c998e8cc394014411183338d72ad27823a5c25f01076596c14ce)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionInvokeLambdaOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionInvokeLambda"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionInvokeLambda"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionInvokeLambda"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6dd50ba68b7681daa04fdafe203cc9c3f7b5249c0ac74727ccc83af231ae9ffb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionInvokeLambdaOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionInvokeLambdaOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2f9395826a94e82c4a189ca331da32b91cdee6bc7d671a419db56f1f99f06eab)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @jsii.member(jsii_name="resetRetryTimeMinutes")
    def reset_retry_time_minutes(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRetryTimeMinutes", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="functionArnInput")
    def function_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "functionArnInput"))

    @builtins.property
    @jsii.member(jsii_name="invocationTypeInput")
    def invocation_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "invocationTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="retryTimeMinutesInput")
    def retry_time_minutes_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "retryTimeMinutesInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c31816844bf0bf27bceb66e679bfe41daaad28b6fd87f6b59ab238762e8a47a3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="functionArn")
    def function_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "functionArn"))

    @function_arn.setter
    def function_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__837a7bb54994a406a23addfbdfc51cc89e9aa523c34647459a53df532a2e7914)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "functionArn", value)

    @builtins.property
    @jsii.member(jsii_name="invocationType")
    def invocation_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "invocationType"))

    @invocation_type.setter
    def invocation_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d8ed25ba0e26ea74cd044b3aa580055d1a797933ca83791c6c3d9a262600c60)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "invocationType", value)

    @builtins.property
    @jsii.member(jsii_name="retryTimeMinutes")
    def retry_time_minutes(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "retryTimeMinutes"))

    @retry_time_minutes.setter
    def retry_time_minutes(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__da55508f7885ee81967df940b97015b09ec434f16cd1b0f0ce077ad8b284fded)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "retryTimeMinutes", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__118d34cb1d90eff6ded92e0da3d7aff02a0d4aa17d77038576d5d80deb0dac12)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionInvokeLambda"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionInvokeLambda"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionInvokeLambda"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2276835a486815e23f719c3dfec632fa6f8f0ca4cfd4eeee7a817eb5d1e0788b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionList",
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
            type_hints = cached_type_hints(_typecheckingstub__894d0a1a22356867a6c38230540fb72b5f732f9048467181c805040ff5ab58b0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MailmanagerRuleSetRuleActionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b2f69406a20d989033063015c20d95e95440f2b37bfd59d22b20aaf2f54c3fe0)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleAction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleAction"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleAction"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f565c4264eb9caafd5d614cca200933439e26c10721fe74119ca2fe8aa7788f8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__ca7a985e13b7cb2cf1c777b8c3f15198ac953465027433341c6db978d86f923a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAddHeader")
    def put_add_header(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionAddHeader", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ea9b7a7ead3c97939c66a1dd5b27bf02b8494ff5b9e6d3c95b6f44daea62b4af)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAddHeader", [value]))

    @jsii.member(jsii_name="putArchive")
    def put_archive(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionArchive", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d6f325f176fe57d1e8c1243266726eadefaf1bf411ea8473491b33f506742e6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putArchive", [value]))

    @jsii.member(jsii_name="putBounce")
    def put_bounce(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionBounce", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e4caae3e8f9a979daba78f58eaa4a77204f36dee73a7e052880901183c203e6c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBounce", [value]))

    @jsii.member(jsii_name="putDeliverToMailbox")
    def put_deliver_to_mailbox(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionDeliverToMailbox", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa6ee1212660ed8ddfb8aa859e2d72c535c836a69817de23c8c8b75c85345d80)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDeliverToMailbox", [value]))

    @jsii.member(jsii_name="putDeliverToQBusiness")
    def put_deliver_to_q_business(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionDeliverToQBusiness", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3070c9cd15e79f24efc5ab272a24088427a619e4d4ea1015a80f96ca813b17b9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDeliverToQBusiness", [value]))

    @jsii.member(jsii_name="putDrop")
    def put_drop(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionDrop", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__10fb15638e65202f7db5fd684ed9ca3d525b8a02723ffd39d37dd2bf618576c9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDrop", [value]))

    @jsii.member(jsii_name="putInvokeLambda")
    def put_invoke_lambda(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionInvokeLambda", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3180791e1282880716de76bc8f64d02c388eb48b4461d0925d0decbb07ab33ba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putInvokeLambda", [value]))

    @jsii.member(jsii_name="putPublishToSns")
    def put_publish_to_sns(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionPublishToSns", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__381fc242762f0f37dce46e934377cd412dd5db01cffbb0ffe1f07e4e8d77294c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPublishToSns", [value]))

    @jsii.member(jsii_name="putRelay")
    def put_relay(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionRelay", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79287b46a924769a5354b5be3d82e35ba3ab85d992814d7ef3a8176cc173544f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRelay", [value]))

    @jsii.member(jsii_name="putReplaceRecipient")
    def put_replace_recipient(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionReplaceRecipient", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3daaed8222806b350449435148638acf08823d5c148cd0a1070ddb31153e7ac8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putReplaceRecipient", [value]))

    @jsii.member(jsii_name="putSend")
    def put_send(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionSend", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02ac7941c75d9d2d908ca5721579634b2492ee39a2397678299d90acfe7cb92a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSend", [value]))

    @jsii.member(jsii_name="putWriteToS3")
    def put_write_to_s3(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleActionWriteToS3", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__72baf62184f4c322e6035912300194d925d7eb49dce488140272f9181d398f6c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putWriteToS3", [value]))

    @jsii.member(jsii_name="resetAddHeader")
    def reset_add_header(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAddHeader", []))

    @jsii.member(jsii_name="resetArchive")
    def reset_archive(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetArchive", []))

    @jsii.member(jsii_name="resetBounce")
    def reset_bounce(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBounce", []))

    @jsii.member(jsii_name="resetDeliverToMailbox")
    def reset_deliver_to_mailbox(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeliverToMailbox", []))

    @jsii.member(jsii_name="resetDeliverToQBusiness")
    def reset_deliver_to_q_business(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDeliverToQBusiness", []))

    @jsii.member(jsii_name="resetDrop")
    def reset_drop(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDrop", []))

    @jsii.member(jsii_name="resetInvokeLambda")
    def reset_invoke_lambda(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInvokeLambda", []))

    @jsii.member(jsii_name="resetPublishToSns")
    def reset_publish_to_sns(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPublishToSns", []))

    @jsii.member(jsii_name="resetRelay")
    def reset_relay(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRelay", []))

    @jsii.member(jsii_name="resetReplaceRecipient")
    def reset_replace_recipient(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetReplaceRecipient", []))

    @jsii.member(jsii_name="resetSend")
    def reset_send(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSend", []))

    @jsii.member(jsii_name="resetWriteToS3")
    def reset_write_to_s3(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetWriteToS3", []))

    @builtins.property
    @jsii.member(jsii_name="addHeader")
    def add_header(self) -> "MailmanagerRuleSetRuleActionAddHeaderList":
        return typing.cast("MailmanagerRuleSetRuleActionAddHeaderList", jsii.get(self, "addHeader"))

    @builtins.property
    @jsii.member(jsii_name="archive")
    def archive(self) -> "MailmanagerRuleSetRuleActionArchiveList":
        return typing.cast("MailmanagerRuleSetRuleActionArchiveList", jsii.get(self, "archive"))

    @builtins.property
    @jsii.member(jsii_name="bounce")
    def bounce(self) -> "MailmanagerRuleSetRuleActionBounceList":
        return typing.cast("MailmanagerRuleSetRuleActionBounceList", jsii.get(self, "bounce"))

    @builtins.property
    @jsii.member(jsii_name="deliverToMailbox")
    def deliver_to_mailbox(self) -> "MailmanagerRuleSetRuleActionDeliverToMailboxList":
        return typing.cast("MailmanagerRuleSetRuleActionDeliverToMailboxList", jsii.get(self, "deliverToMailbox"))

    @builtins.property
    @jsii.member(jsii_name="deliverToQBusiness")
    def deliver_to_q_business(
        self,
    ) -> "MailmanagerRuleSetRuleActionDeliverToQBusinessList":
        return typing.cast("MailmanagerRuleSetRuleActionDeliverToQBusinessList", jsii.get(self, "deliverToQBusiness"))

    @builtins.property
    @jsii.member(jsii_name="drop")
    def drop(self) -> "MailmanagerRuleSetRuleActionDropList":
        return typing.cast("MailmanagerRuleSetRuleActionDropList", jsii.get(self, "drop"))

    @builtins.property
    @jsii.member(jsii_name="invokeLambda")
    def invoke_lambda(self) -> "MailmanagerRuleSetRuleActionInvokeLambdaList":
        return typing.cast("MailmanagerRuleSetRuleActionInvokeLambdaList", jsii.get(self, "invokeLambda"))

    @builtins.property
    @jsii.member(jsii_name="publishToSns")
    def publish_to_sns(self) -> "MailmanagerRuleSetRuleActionPublishToSnsList":
        return typing.cast("MailmanagerRuleSetRuleActionPublishToSnsList", jsii.get(self, "publishToSns"))

    @builtins.property
    @jsii.member(jsii_name="relay")
    def relay(self) -> "MailmanagerRuleSetRuleActionRelayList":
        return typing.cast("MailmanagerRuleSetRuleActionRelayList", jsii.get(self, "relay"))

    @builtins.property
    @jsii.member(jsii_name="replaceRecipient")
    def replace_recipient(self) -> "MailmanagerRuleSetRuleActionReplaceRecipientList":
        return typing.cast("MailmanagerRuleSetRuleActionReplaceRecipientList", jsii.get(self, "replaceRecipient"))

    @builtins.property
    @jsii.member(jsii_name="send")
    def send(self) -> "MailmanagerRuleSetRuleActionSendList":
        return typing.cast("MailmanagerRuleSetRuleActionSendList", jsii.get(self, "send"))

    @builtins.property
    @jsii.member(jsii_name="writeToS3")
    def write_to_s3(self) -> "MailmanagerRuleSetRuleActionWriteToS3List":
        return typing.cast("MailmanagerRuleSetRuleActionWriteToS3List", jsii.get(self, "writeToS3"))

    @builtins.property
    @jsii.member(jsii_name="addHeaderInput")
    def add_header_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionAddHeader"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionAddHeader"]]], jsii.get(self, "addHeaderInput"))

    @builtins.property
    @jsii.member(jsii_name="archiveInput")
    def archive_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionArchive"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionArchive"]]], jsii.get(self, "archiveInput"))

    @builtins.property
    @jsii.member(jsii_name="bounceInput")
    def bounce_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionBounce"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionBounce"]]], jsii.get(self, "bounceInput"))

    @builtins.property
    @jsii.member(jsii_name="deliverToMailboxInput")
    def deliver_to_mailbox_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToMailbox"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToMailbox"]]], jsii.get(self, "deliverToMailboxInput"))

    @builtins.property
    @jsii.member(jsii_name="deliverToQBusinessInput")
    def deliver_to_q_business_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToQBusiness"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDeliverToQBusiness"]]], jsii.get(self, "deliverToQBusinessInput"))

    @builtins.property
    @jsii.member(jsii_name="dropInput")
    def drop_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDrop"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionDrop"]]], jsii.get(self, "dropInput"))

    @builtins.property
    @jsii.member(jsii_name="invokeLambdaInput")
    def invoke_lambda_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionInvokeLambda"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionInvokeLambda"]]], jsii.get(self, "invokeLambdaInput"))

    @builtins.property
    @jsii.member(jsii_name="publishToSnsInput")
    def publish_to_sns_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionPublishToSns"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionPublishToSns"]]], jsii.get(self, "publishToSnsInput"))

    @builtins.property
    @jsii.member(jsii_name="relayInput")
    def relay_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionRelay"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionRelay"]]], jsii.get(self, "relayInput"))

    @builtins.property
    @jsii.member(jsii_name="replaceRecipientInput")
    def replace_recipient_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionReplaceRecipient"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionReplaceRecipient"]]], jsii.get(self, "replaceRecipientInput"))

    @builtins.property
    @jsii.member(jsii_name="sendInput")
    def send_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionSend"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionSend"]]], jsii.get(self, "sendInput"))

    @builtins.property
    @jsii.member(jsii_name="writeToS3Input")
    def write_to_s3_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionWriteToS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionWriteToS3"]]], jsii.get(self, "writeToS3Input"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleAction"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleAction"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleAction"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6798c22e32afd41cc3c2e327a1474244e1c3253526385edece812fd057dc7683)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionPublishToSns",
    jsii_struct_bases=[],
    name_mapping={
        "role_arn": "roleArn",
        "topic_arn": "topicArn",
        "action_failure_policy": "actionFailurePolicy",
        "encoding": "encoding",
        "payload_type": "payloadType",
    },
)
class MailmanagerRuleSetRuleActionPublishToSns:
    def __init__(
        self,
        *,
        role_arn: builtins.str,
        topic_arn: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
        encoding: typing.Optional[builtins.str] = None,
        payload_type: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.
        :param topic_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#topic_arn MailmanagerRuleSet#topic_arn}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        :param encoding: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#encoding MailmanagerRuleSet#encoding}.
        :param payload_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#payload_type MailmanagerRuleSet#payload_type}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__16ed4e20951522dacdb2525b95496ab8f40417334ca09c2e1d73d17336eec82d)
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument topic_arn", value=topic_arn, expected_type=type_hints["topic_arn"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
            check_type(argname="argument encoding", value=encoding, expected_type=type_hints["encoding"])
            check_type(argname="argument payload_type", value=payload_type, expected_type=type_hints["payload_type"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "role_arn": role_arn,
            "topic_arn": topic_arn,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy
        if encoding is not None:
            self._values["encoding"] = encoding
        if payload_type is not None:
            self._values["payload_type"] = payload_type

    @builtins.property
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def topic_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#topic_arn MailmanagerRuleSet#topic_arn}.'''
        result = self._values.get("topic_arn")
        assert result is not None, "Required property 'topic_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def encoding(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#encoding MailmanagerRuleSet#encoding}.'''
        result = self._values.get("encoding")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def payload_type(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#payload_type MailmanagerRuleSet#payload_type}.'''
        result = self._values.get("payload_type")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionPublishToSns(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionPublishToSnsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionPublishToSnsList",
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
            type_hints = cached_type_hints(_typecheckingstub__ee7a71744fa813a66eeee08bdd224a1eb4b9446152d30b0a01e8543d73ce995f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionPublishToSnsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__debc05fe60afa7c11ac95d2318b3319417a66c01aa7c6bc7a7f109c3abac522f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionPublishToSnsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionPublishToSns"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionPublishToSns"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionPublishToSns"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c0ede3bf10c1afab1fa8a0a288c7bdc1d283e21f3b74623570e525a74b58fef1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionPublishToSnsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionPublishToSnsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__198331cd5681942772241febd170bbf745a60bbd17f464dc87575a84c591b4bb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @jsii.member(jsii_name="resetEncoding")
    def reset_encoding(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEncoding", []))

    @jsii.member(jsii_name="resetPayloadType")
    def reset_payload_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPayloadType", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="encodingInput")
    def encoding_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "encodingInput"))

    @builtins.property
    @jsii.member(jsii_name="payloadTypeInput")
    def payload_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "payloadTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="topicArnInput")
    def topic_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "topicArnInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b5cda0ab6a690ca385415cd3209fd06b4b56c980e77eb84f7932ef065f83db77)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="encoding")
    def encoding(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "encoding"))

    @encoding.setter
    def encoding(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0d82eb0b1db64114da27d0986e8f83fc1be7ab49bbd5fed8586b1318cbea2580)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "encoding", value)

    @builtins.property
    @jsii.member(jsii_name="payloadType")
    def payload_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "payloadType"))

    @payload_type.setter
    def payload_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ec24d3e06b871b9e0ab82597e0a1077fcf1db94db64e69e58eac874b937b8a48)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "payloadType", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__71d0814246203e5ee77c6d0d2ce90a01641488bf046c2c6647f51245ab4d03d3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="topicArn")
    def topic_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "topicArn"))

    @topic_arn.setter
    def topic_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__388730429c6af611671e4fc98d9123d9b3907c9db06da1d52f952ae4b4c793c7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "topicArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionPublishToSns"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionPublishToSns"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionPublishToSns"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cd1c0fc5bbd89b7584fb64ceee972b5dfba575ae59fc8138b7f41b293eb3fc89)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionRelay",
    jsii_struct_bases=[],
    name_mapping={
        "relay": "relay",
        "action_failure_policy": "actionFailurePolicy",
        "mail_from": "mailFrom",
    },
)
class MailmanagerRuleSetRuleActionRelay:
    def __init__(
        self,
        *,
        relay: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
        mail_from: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param relay: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#relay MailmanagerRuleSet#relay}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        :param mail_from: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mail_from MailmanagerRuleSet#mail_from}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fed64ab1120ab76daeb664468469782bf4f6d200994cb302159ceb02557458c1)
            check_type(argname="argument relay", value=relay, expected_type=type_hints["relay"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
            check_type(argname="argument mail_from", value=mail_from, expected_type=type_hints["mail_from"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "relay": relay,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy
        if mail_from is not None:
            self._values["mail_from"] = mail_from

    @builtins.property
    def relay(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#relay MailmanagerRuleSet#relay}.'''
        result = self._values.get("relay")
        assert result is not None, "Required property 'relay' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def mail_from(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mail_from MailmanagerRuleSet#mail_from}.'''
        result = self._values.get("mail_from")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionRelay(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionRelayList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionRelayList",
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
            type_hints = cached_type_hints(_typecheckingstub__2e9ee76108853b01988d1f21e9365529beccf43ee76dcabe06fd8c916f230f44)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionRelayOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__74d39c40410f53e0ae135bfb970078ef571b0c56303186ae6b5e04f1a1ede8f0)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionRelayOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionRelay"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionRelay"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionRelay"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d531d801a734cc2c58c61841e35f64820bab9931f2bdb41cc2fa6061ffe26404)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionRelayOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionRelayOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5e002df2fe0611d77d83cf2624106f11a81b5aae1026f8dabb2485bc22cda0b9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @jsii.member(jsii_name="resetMailFrom")
    def reset_mail_from(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMailFrom", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="mailFromInput")
    def mail_from_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mailFromInput"))

    @builtins.property
    @jsii.member(jsii_name="relayInput")
    def relay_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "relayInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__24eacac54b8c3c50fff7316e6d1159d23ddc08ec797b73f8013106cca876cd7a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="mailFrom")
    def mail_from(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mailFrom"))

    @mail_from.setter
    def mail_from(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0e4702a824d42d492149e92cc5bb237d658973a88d59f0fe8e6ab42a7bdf3af1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mailFrom", value)

    @builtins.property
    @jsii.member(jsii_name="relay")
    def relay(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "relay"))

    @relay.setter
    def relay(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8f6327d1b14921c2a5ce998e60c79f6b4e39b847887938b5a0cacfab82f2f7d6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "relay", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionRelay"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionRelay"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionRelay"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3117214ca4e528beb74b9a84bd07f11f7aa17f4d38d0d096c27ffd9f75ce34bd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionReplaceRecipient",
    jsii_struct_bases=[],
    name_mapping={"replace_with": "replaceWith"},
)
class MailmanagerRuleSetRuleActionReplaceRecipient:
    def __init__(
        self,
        *,
        replace_with: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param replace_with: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#replace_with MailmanagerRuleSet#replace_with}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4d42cb128bf4adfdee17c72d86e9c869e7643f6c67ed2adaf0077083cd8ff6a5)
            check_type(argname="argument replace_with", value=replace_with, expected_type=type_hints["replace_with"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if replace_with is not None:
            self._values["replace_with"] = replace_with

    @builtins.property
    def replace_with(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#replace_with MailmanagerRuleSet#replace_with}.'''
        result = self._values.get("replace_with")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionReplaceRecipient(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionReplaceRecipientList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionReplaceRecipientList",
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
            type_hints = cached_type_hints(_typecheckingstub__f8a21e4beb15b49072823870ca2df9293d90da71c789e643934aecb49da8ec6b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionReplaceRecipientOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bd6d86c6cf0c0a8979ceb7225426b56392724f4ef3dc1c058404c1de32c44eac)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionReplaceRecipientOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionReplaceRecipient"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionReplaceRecipient"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionReplaceRecipient"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd1bcfab623eacf0ca0fc50da38953301dcc489fe7a7f43327926af69454dee2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionReplaceRecipientOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionReplaceRecipientOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__56bea356844817896ef916b7f31ca1add324d30f8ddd1bfbea98f5f48dcfa075)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetReplaceWith")
    def reset_replace_with(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetReplaceWith", []))

    @builtins.property
    @jsii.member(jsii_name="replaceWithInput")
    def replace_with_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "replaceWithInput"))

    @builtins.property
    @jsii.member(jsii_name="replaceWith")
    def replace_with(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "replaceWith"))

    @replace_with.setter
    def replace_with(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cd23984752cc4673cfa8ef55b13b7c6f009400aaa69a5e99164424249338a78b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "replaceWith", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionReplaceRecipient"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionReplaceRecipient"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionReplaceRecipient"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a61e52a28dce0c2ddae1472fce7986194e6043daa74b61ab704ba660108eebec)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionSend",
    jsii_struct_bases=[],
    name_mapping={
        "role_arn": "roleArn",
        "action_failure_policy": "actionFailurePolicy",
    },
)
class MailmanagerRuleSetRuleActionSend:
    def __init__(
        self,
        *,
        role_arn: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a551c47442c0e992728952faa0215c15fd9c420c07e2f13392ce31c0ad25e366)
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "role_arn": role_arn,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy

    @builtins.property
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionSend(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionSendList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionSendList",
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
            type_hints = cached_type_hints(_typecheckingstub__adcb2d44e9424aa475c80a97291b55e6c4bd18cc2fec065b9aaefa0d1ff54359)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionSendOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1bc2e81e247c41a553efd3c8e61974d4659ced66341e35ae67ab63cbf8464cf2)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionSendOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionSend"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionSend"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionSend"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4e0fa1d6ee9b55efa3051a1a8ecf9eb210c607e4364794ba9f1eafc3125b484b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionSendOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionSendOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__78d9492dff2fa01e84e7b814428ab75821ca6aeb5099ec158f5659bc7b52f212)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__49a846f12faaf85501f8e0ee05d13cbfa6caa888b0033bb8deaca8446f16fb46)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__349a4cbfc392cf0cdf7bcf8c73fb70c0c1b46a1e1b0df7636d2e2c227dae3ae0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionSend"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionSend"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionSend"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cb1c920a564457f1085101d6293b91e6a218622bb8f26fb6b5aac16eca6634e0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionWriteToS3",
    jsii_struct_bases=[],
    name_mapping={
        "role_arn": "roleArn",
        "s3_bucket": "s3Bucket",
        "action_failure_policy": "actionFailurePolicy",
        "s3_prefix": "s3Prefix",
        "s3_sse_kms_key_id": "s3SseKmsKeyId",
    },
)
class MailmanagerRuleSetRuleActionWriteToS3:
    def __init__(
        self,
        *,
        role_arn: builtins.str,
        s3_bucket: builtins.str,
        action_failure_policy: typing.Optional[builtins.str] = None,
        s3_prefix: typing.Optional[builtins.str] = None,
        s3_sse_kms_key_id: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param role_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.
        :param s3_bucket: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#s3_bucket MailmanagerRuleSet#s3_bucket}.
        :param action_failure_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.
        :param s3_prefix: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#s3_prefix MailmanagerRuleSet#s3_prefix}.
        :param s3_sse_kms_key_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#s3_sse_kms_key_id MailmanagerRuleSet#s3_sse_kms_key_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__360fcaeae505dac673a2dc849195a3d8acce0fa2e91e89233325ec89f0ecc356)
            check_type(argname="argument role_arn", value=role_arn, expected_type=type_hints["role_arn"])
            check_type(argname="argument s3_bucket", value=s3_bucket, expected_type=type_hints["s3_bucket"])
            check_type(argname="argument action_failure_policy", value=action_failure_policy, expected_type=type_hints["action_failure_policy"])
            check_type(argname="argument s3_prefix", value=s3_prefix, expected_type=type_hints["s3_prefix"])
            check_type(argname="argument s3_sse_kms_key_id", value=s3_sse_kms_key_id, expected_type=type_hints["s3_sse_kms_key_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "role_arn": role_arn,
            "s3_bucket": s3_bucket,
        }
        if action_failure_policy is not None:
            self._values["action_failure_policy"] = action_failure_policy
        if s3_prefix is not None:
            self._values["s3_prefix"] = s3_prefix
        if s3_sse_kms_key_id is not None:
            self._values["s3_sse_kms_key_id"] = s3_sse_kms_key_id

    @builtins.property
    def role_arn(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#role_arn MailmanagerRuleSet#role_arn}.'''
        result = self._values.get("role_arn")
        assert result is not None, "Required property 'role_arn' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def s3_bucket(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#s3_bucket MailmanagerRuleSet#s3_bucket}.'''
        result = self._values.get("s3_bucket")
        assert result is not None, "Required property 's3_bucket' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def action_failure_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#action_failure_policy MailmanagerRuleSet#action_failure_policy}.'''
        result = self._values.get("action_failure_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def s3_prefix(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#s3_prefix MailmanagerRuleSet#s3_prefix}.'''
        result = self._values.get("s3_prefix")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def s3_sse_kms_key_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#s3_sse_kms_key_id MailmanagerRuleSet#s3_sse_kms_key_id}.'''
        result = self._values.get("s3_sse_kms_key_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleActionWriteToS3(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleActionWriteToS3List(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionWriteToS3List",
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
            type_hints = cached_type_hints(_typecheckingstub__50a5e2540c8346370d231314fc3fc0cac1cb3ec559f60a58c1d9357da8f208aa)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleActionWriteToS3OutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__03e242c2c27316c5861040aa3d974374fe68a5725d9892bbdf00c219d06221c8)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleActionWriteToS3OutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionWriteToS3"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionWriteToS3"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleActionWriteToS3"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c709e139e28a2b089737db1664543142b1b153be0bb9a12a65d872dca4ce3a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleActionWriteToS3OutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleActionWriteToS3OutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0bc4779b5f22bbea05bf8ee53e8783ec561f177987cefd8cbb34b9a50af3a9ca)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetActionFailurePolicy")
    def reset_action_failure_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetActionFailurePolicy", []))

    @jsii.member(jsii_name="resetS3Prefix")
    def reset_s3_prefix(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3Prefix", []))

    @jsii.member(jsii_name="resetS3SseKmsKeyId")
    def reset_s3_sse_kms_key_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetS3SseKmsKeyId", []))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicyInput")
    def action_failure_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionFailurePolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="roleArnInput")
    def role_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "roleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="s3BucketInput")
    def s3_bucket_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3BucketInput"))

    @builtins.property
    @jsii.member(jsii_name="s3PrefixInput")
    def s3_prefix_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3PrefixInput"))

    @builtins.property
    @jsii.member(jsii_name="s3SseKmsKeyIdInput")
    def s3_sse_kms_key_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "s3SseKmsKeyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="actionFailurePolicy")
    def action_failure_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "actionFailurePolicy"))

    @action_failure_policy.setter
    def action_failure_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__14fd98864393222c3594d026700f1a2b110e3726840bf6782ae7806ca9f3a253)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "actionFailurePolicy", value)

    @builtins.property
    @jsii.member(jsii_name="roleArn")
    def role_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "roleArn"))

    @role_arn.setter
    def role_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__84966f56ad28a0ac9fdd79005efd8262a2be886fddbd0e1e846f46d6b16a656c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "roleArn", value)

    @builtins.property
    @jsii.member(jsii_name="s3Bucket")
    def s3_bucket(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3Bucket"))

    @s3_bucket.setter
    def s3_bucket(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4861d07ee22c909951b7987a3373d08b169519b1c8fe512dcc06a7e8d2762d90)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3Bucket", value)

    @builtins.property
    @jsii.member(jsii_name="s3Prefix")
    def s3_prefix(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3Prefix"))

    @s3_prefix.setter
    def s3_prefix(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b052e878bc1bdd280ee2dbbd9cdfccfe045b652736a192dbfe2dcaaefb7f1bea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3Prefix", value)

    @builtins.property
    @jsii.member(jsii_name="s3SseKmsKeyId")
    def s3_sse_kms_key_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "s3SseKmsKeyId"))

    @s3_sse_kms_key_id.setter
    def s3_sse_kms_key_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__504792ce70babfdda072c05fd640a968e87f1eeecf6d0d8fc7c668b052e78ec5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "s3SseKmsKeyId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionWriteToS3"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionWriteToS3"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleActionWriteToS3"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aceca8f67427bfcf48199be99ab321bb1432a116007ce05a4d42143a3e12b4fc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleCondition",
    jsii_struct_bases=[],
    name_mapping={
        "boolean_expression": "booleanExpression",
        "dmarc_expression": "dmarcExpression",
        "ip_expression": "ipExpression",
        "number_expression": "numberExpression",
        "string_expression": "stringExpression",
        "verdict_expression": "verdictExpression",
    },
)
class MailmanagerRuleSetRuleCondition:
    def __init__(
        self,
        *,
        boolean_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        dmarc_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionDmarcExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ip_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionIpExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        number_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionNumberExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        string_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionStringExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        verdict_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionVerdictExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param boolean_expression: boolean_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#boolean_expression MailmanagerRuleSet#boolean_expression}
        :param dmarc_expression: dmarc_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#dmarc_expression MailmanagerRuleSet#dmarc_expression}
        :param ip_expression: ip_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#ip_expression MailmanagerRuleSet#ip_expression}
        :param number_expression: number_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#number_expression MailmanagerRuleSet#number_expression}
        :param string_expression: string_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#string_expression MailmanagerRuleSet#string_expression}
        :param verdict_expression: verdict_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#verdict_expression MailmanagerRuleSet#verdict_expression}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11828be71f199548dbe624182060e1ea18bf728eaf29d190b22c119d5a222910)
            check_type(argname="argument boolean_expression", value=boolean_expression, expected_type=type_hints["boolean_expression"])
            check_type(argname="argument dmarc_expression", value=dmarc_expression, expected_type=type_hints["dmarc_expression"])
            check_type(argname="argument ip_expression", value=ip_expression, expected_type=type_hints["ip_expression"])
            check_type(argname="argument number_expression", value=number_expression, expected_type=type_hints["number_expression"])
            check_type(argname="argument string_expression", value=string_expression, expected_type=type_hints["string_expression"])
            check_type(argname="argument verdict_expression", value=verdict_expression, expected_type=type_hints["verdict_expression"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if boolean_expression is not None:
            self._values["boolean_expression"] = boolean_expression
        if dmarc_expression is not None:
            self._values["dmarc_expression"] = dmarc_expression
        if ip_expression is not None:
            self._values["ip_expression"] = ip_expression
        if number_expression is not None:
            self._values["number_expression"] = number_expression
        if string_expression is not None:
            self._values["string_expression"] = string_expression
        if verdict_expression is not None:
            self._values["verdict_expression"] = verdict_expression

    @builtins.property
    def boolean_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpression"]]]:
        '''boolean_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#boolean_expression MailmanagerRuleSet#boolean_expression}
        '''
        result = self._values.get("boolean_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpression"]]], result)

    @builtins.property
    def dmarc_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionDmarcExpression"]]]:
        '''dmarc_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#dmarc_expression MailmanagerRuleSet#dmarc_expression}
        '''
        result = self._values.get("dmarc_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionDmarcExpression"]]], result)

    @builtins.property
    def ip_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpression"]]]:
        '''ip_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#ip_expression MailmanagerRuleSet#ip_expression}
        '''
        result = self._values.get("ip_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpression"]]], result)

    @builtins.property
    def number_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpression"]]]:
        '''number_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#number_expression MailmanagerRuleSet#number_expression}
        '''
        result = self._values.get("number_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpression"]]], result)

    @builtins.property
    def string_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpression"]]]:
        '''string_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#string_expression MailmanagerRuleSet#string_expression}
        '''
        result = self._values.get("string_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpression"]]], result)

    @builtins.property
    def verdict_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpression"]]]:
        '''verdict_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#verdict_expression MailmanagerRuleSet#verdict_expression}
        '''
        result = self._values.get("verdict_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpression"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleCondition(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleConditionBooleanExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fc231388a89350b676278b798a4c94e887e22c3aaf87f8cf403377d365b01f7d)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument evaluate", value=evaluate, expected_type=type_hints["evaluate"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
        }
        if evaluate is not None:
            self._values["evaluate"] = evaluate

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionBooleanExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={
        "analysis": "analysis",
        "attribute": "attribute",
        "is_in_address_list": "isInAddressList",
    },
)
class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        attribute: typing.Optional[builtins.str] = None,
        is_in_address_list: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        :param is_in_address_list: is_in_address_list block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#is_in_address_list MailmanagerRuleSet#is_in_address_list}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__73503fda5199879a5053026cc5d9b4b1f11a47f2176e7f147ea1fc5b90cda4d7)
            check_type(argname="argument analysis", value=analysis, expected_type=type_hints["analysis"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
            check_type(argname="argument is_in_address_list", value=is_in_address_list, expected_type=type_hints["is_in_address_list"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if analysis is not None:
            self._values["analysis"] = analysis
        if attribute is not None:
            self._values["attribute"] = attribute
        if is_in_address_list is not None:
            self._values["is_in_address_list"] = is_in_address_list

    @builtins.property
    def analysis(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def is_in_address_list(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        '''is_in_address_list block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#is_in_address_list MailmanagerRuleSet#is_in_address_list}
        '''
        result = self._values.get("is_in_address_list")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f8a14efac2da51ed1a8abff56665e0785bb325c4d2711ad7ab8fccd1c1caa262)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__6319dd3f7f967edbfb3edbeb6636274dd48fd2d446816c178cc2e0a722462192)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7d7cbd4a4fc23deaf52d32f61058d4beb570b6c691272501bc5f9bbe0af32105)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b0bcc4b69ce31e9208dfa491c5baa4e0fddad3b9fe7e8bf3eed830a0965f112)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4831111cca5edb496060c78953f5b698ceed5ec7278cd2ebd1f32652240706c1)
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
            type_hints = cached_type_hints(_typecheckingstub__8dd6ecabf9a76bb2166d412d02d55e7338d1ef648c64eae9f968a24e13fef149)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5b4f5149921280bc46eec9287bbad1abdf1203bb4b73ebb9a0ef1e47bd62f4e9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__10b361368d542d973999b514e6df2dafa36bb958555010b2251ccd62c8cdfbbb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct",
    jsii_struct_bases=[],
    name_mapping={"address_lists": "addressLists", "attribute": "attribute"},
)
class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct:
    def __init__(
        self,
        *,
        address_lists: typing.Sequence[builtins.str],
        attribute: builtins.str,
    ) -> None:
        '''
        :param address_lists: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#address_lists MailmanagerRuleSet#address_lists}.
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f9ad4eb02f90c28d7c143e615f091b52615a49afb3ae1aea92771fe09ed6e64c)
            check_type(argname="argument address_lists", value=address_lists, expected_type=type_hints["address_lists"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "address_lists": address_lists,
            "attribute": attribute,
        }

    @builtins.property
    def address_lists(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#address_lists MailmanagerRuleSet#address_lists}.'''
        result = self._values.get("address_lists")
        assert result is not None, "Required property 'address_lists' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructList",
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
            type_hints = cached_type_hints(_typecheckingstub__5f91e9ddefd5e2d9d28c7955ec4e53d0589da1b9397959f492a79e4132744bb1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9a13b55bcb7af4babc0edc8fc3cea4d68b679b2f0881e0f63381bc4d6940f088)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__55ef93180d2ed5aa7999661990e5ebc54db621c0b288cf18c68dccdf91b026ea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__464e2e5abcb2dc447273cd972639c753a74a6fbd24f76d57972ff1e4353c8dd8)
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
            type_hints = cached_type_hints(_typecheckingstub__f4448178c069f9bbfc8b28c45957ea2266caf167fd816f7469c2264b63598604)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "addressLists", value)

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__291794a14e226936e9b70b0997825975625400f1a2dc3dad633385ef5299b237)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0980e5f40a9ff9e3e07f8075d42ed00d508ffbd86cf2e14c0aca16ee4964bbf2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__3d4370fa1fdba048e6e153993e9d16c070234d8b37e5f7089fc7203e7ceb7771)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__92359f50a21de572c173424e9b15786fe2e86520001f313caf5398173d721a36)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__39b61ef8b3982638d22ed59f83b3d768cbbeee7db13e708708393a4f0ac8aa08)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0ba5a2f506d441ecb90ed11f86efb15b03eee84a64d9e74f22cfab2c1f933496)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ef15687f45478e1929caf5341b1c8ea3f80915183109989bb32e13ec60b12044)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAnalysis", [value]))

    @jsii.member(jsii_name="putIsInAddressList")
    def put_is_in_address_list(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__56eea95147884370d045f6f576cbb59a9e60b9fa501b3b52e6b81918f62d5c92)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIsInAddressList", [value]))

    @jsii.member(jsii_name="resetAnalysis")
    def reset_analysis(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAnalysis", []))

    @jsii.member(jsii_name="resetAttribute")
    def reset_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAttribute", []))

    @jsii.member(jsii_name="resetIsInAddressList")
    def reset_is_in_address_list(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsInAddressList", []))

    @builtins.property
    @jsii.member(jsii_name="analysis")
    def analysis(
        self,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="isInAddressList")
    def is_in_address_list(
        self,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructList":
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructList", jsii.get(self, "isInAddressList"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="isInAddressListInput")
    def is_in_address_list_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct"]]], jsii.get(self, "isInAddressListInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f649de6be4d8f28ff428bf6773553d7a44319f45b92aa413c420ff7f3f8a1cb7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__207ebee2f83d75fdb544bd496d2e498ad5fdf6533b63b961610feefdb9df2ce3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionBooleanExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__adbcfb5ae22325899137ebdd7f74dd11b70756bee4d7301635ea688201f1f104)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ca4ab767a6812ca798f6ffc44d7bf8af0cf2b3f1807649613e4ead040bbe694)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2434a751547e9e37cb1efefbbfa0d34abc59962eb4afec011cbaa1b8a79b458)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionBooleanExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionBooleanExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__55ab21efb1f2acef4bb61d8157f1be8215f22d4283aac3e4eddc355adbfbe949)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__48fe1246722b5ea8b68e75f1bbd0921cc98702cb88ff01226fada159a2a1fee6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(
        self,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__2c74e4377bbc2ab25d900e64f6ac0e91b0ced7928735a5d1769b3da43d4d6685)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionBooleanExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__43d9023e584ec64ae3a69baabee2e90d326e8a9ff943f7af1c6119dc29baa732)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionDmarcExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values"},
)
class MailmanagerRuleSetRuleConditionDmarcExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__03621a590416d636af32ab707ac4dfd477a4da727faa77bb779ed68551a42c0f)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument values", value=values, expected_type=type_hints["values"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
            "values": values,
        }

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionDmarcExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleConditionDmarcExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionDmarcExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__79432700cd0c961256a05f4bec47ff56b55d48b912535f9c7b0554ba3dbbc1fc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionDmarcExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ab694da65ec97d88eac9ac6589f7195a4e9efa7a9f307be8062ad6897171f8a5)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionDmarcExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionDmarcExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionDmarcExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionDmarcExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a8f41c2bae5a206d0334e3f07c8476c149fa73b23a61e13815f73905ae9c3ed6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionDmarcExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionDmarcExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0a2740a3802cedeb8883528da319d1b01aa6d53ef54c4cfc6533765f2d04aea6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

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
            type_hints = cached_type_hints(_typecheckingstub__42640f6fd6699d28d8c8a081202ce2a06d729fda1d4316f3f8ce5e53712b00bc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e4e4724b2f3695e155545157f85b9e32b91f8024dacea37f9af1ba269cc14112)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionDmarcExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionDmarcExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionDmarcExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5b75e794e745a9e56e9972ba54171b83bb4efc82dfad79c2a75486bea287f636)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionIpExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleConditionIpExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionIpExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__34d4ccd226b2e4109ddfc5e40647a0a4270023bd002136f76f1e78dc0705c503)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionIpExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionIpExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"attribute": "attribute"},
)
class MailmanagerRuleSetRuleConditionIpExpressionEvaluate:
    def __init__(self, *, attribute: builtins.str) -> None:
        '''
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__de8af9e1824be9438d25fe585e025aec4fa39c296bfc94e3568ac06c37533d33)
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "attribute": attribute,
        }

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionIpExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleConditionIpExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionIpExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__7e989cd1883079b1c18b4036c8ce1ae863989c370f26cff9a389606c13d849dc)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionIpExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a625b64755f0b87b88e7c18722b0e3b7fa1dc86ec0dc9cdae145ae116af32d9c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionIpExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f57d30e077f3bc331ed9e49b79f136c4be33d8d32bd1001b94df5d1d0a5b6b2b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionIpExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionIpExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__7d9a0f9203f42e4d6348e3629c70d1fe9574e6def98dc803d3dffa6409a4f509)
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
            type_hints = cached_type_hints(_typecheckingstub__ba9808b74875fa89dec08a975717542c0ccb9e110b7341bafa72b0037fce012c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d742f8de7391adcb5cd5a2580aa1969bdd386813b5c6bca035716eda3a1575b7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionIpExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionIpExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__dd3e18c8d689cde6de5d2148695850f6e0c412e63272e6ed1b30bce1b4ead799)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionIpExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f45e5ad679879e0ecaa264f2bd319a72a6fa61bc503012d5aced95051c03f5f7)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionIpExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a1bf375d1feab87cc76e9dbf5ff19b2ceecb2564c28e42b12071bd80685b13a7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionIpExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionIpExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__05d310f5f42a5c2816a17e87388c9544fc3bef53d21055c6497cefd7790de76a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionIpExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__90af0b57b903c902bb61db35ca112a67e4fbd8ac3df6c6ef740cd7dbf56f8c24)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleConditionIpExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleConditionIpExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__9fd0547d0765894843091841d0d9a5c91a37c0012b2d29d9e6f8ba7d7070a627)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__05ba4f0dfb2c8179139c7cb8d4af81c5b97eaf9ef6a609ca5f49c9df410085de)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionIpExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionIpExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionIpExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f6508b273c2addf8f6bb6648f2b2e6453ed76ba55eb2e8e21ee204e1c531fbe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionList",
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
            type_hints = cached_type_hints(_typecheckingstub__5f845ebd6e571d821f382f262d79a18bb4e2c546ebd92ef3f831aec26796e3e9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7aef7ef4c77a5412f4397bd8fdfdf11978549e7dbe82a9aff46df2eef8cb45b6)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleCondition"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleCondition"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleCondition"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7d9e369bdde3609a01a633bb7a2f8920092c19b631bff5b5642c2cd9e85c287a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionNumberExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "value": "value", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleConditionNumberExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        value: jsii.Number,
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#value MailmanagerRuleSet#value}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02456a00d580e590fca657c052f9d91dd6e9984e7404e5cb25b08049fba700d1)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#value MailmanagerRuleSet#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionNumberExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionNumberExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"attribute": "attribute"},
)
class MailmanagerRuleSetRuleConditionNumberExpressionEvaluate:
    def __init__(self, *, attribute: builtins.str) -> None:
        '''
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d14419f8754c85eef5dff5fcc5872179b65fdb5f7d39c0aa6bcb2b6408390138)
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "attribute": attribute,
        }

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionNumberExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleConditionNumberExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionNumberExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__a3ac680dee22e890bbc3eb51df25952805f723fb52c68ec019138913657e945d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionNumberExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bd241c9639b2c8374aaca6ad1805acad16c099ed1021c36565b30f28da9888be)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionNumberExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__360dcbe7656c003d5f21f22d1ef7f629b6a1b3d2d2259b667ee12b8c87d3e813)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionNumberExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionNumberExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__955a99b272b282453c987b993d7eb41d316c769e37e697c17bf1e27bc16fec4c)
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
            type_hints = cached_type_hints(_typecheckingstub__d8cedd99d247f26dafc1f89bafc1438716509e7d615a0c57e6742e63b492d22f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1a5a5a6da137291576068ca714bf0d9085893aaa38737942b737802dd8c6f441)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionNumberExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionNumberExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__439563cd1bb91b60dbe91ab1246e15188a3f2f89be0bda38adaf54ff4457a7b6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionNumberExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f3fcfcf77267019b4df280c37170ec8af1b3b5bf207c110246c2fec514776c08)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionNumberExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__195874549f331463b63d7c60fc1837f7414da32555647a7eee928b05eecabd86)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionNumberExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionNumberExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__24d1090ceaba8030d25ac8289fc2c2f7b3ed6cc43b839b65d949931ebab5017e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f90bc4523d6116ebe9218cb0cffc5b58911d3327889299e61985a57a92084612)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleConditionNumberExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleConditionNumberExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

    @builtins.property
    @jsii.member(jsii_name="operatorInput")
    def operator_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "operatorInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="operator")
    def operator(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "operator"))

    @operator.setter
    def operator(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d3f4f305bdc402214aa6ea8b5f8ff7023c45abc19748d59055b117b2e3987f22)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "value"))

    @value.setter
    def value(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc930e3aadac706646a6412fc7fa9371712bf350e8da1929ae13bf93cf53aac5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionNumberExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionNumberExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionNumberExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__471ffab84512f48a666d1796e63548f4a84ce35189573a9bc49d8ff4ae78902c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__60a1f0605e10ec7fdc50dc92a52216867cfb1a5a29519adff6241fc82945790c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putBooleanExpression")
    def put_boolean_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionBooleanExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f5bfa8e606d263806077a74603abd5fa952b0b60ff7420b96854bcb6a1fba5f2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBooleanExpression", [value]))

    @jsii.member(jsii_name="putDmarcExpression")
    def put_dmarc_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionDmarcExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2547f50350e52918beafdf365e5dc9766d75511f90c3763ce864bc8b4380405)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDmarcExpression", [value]))

    @jsii.member(jsii_name="putIpExpression")
    def put_ip_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionIpExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__139d36b5456cd9df603364661831959a068d4a1bbe1c4fbeab84a4c0364c0f56)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIpExpression", [value]))

    @jsii.member(jsii_name="putNumberExpression")
    def put_number_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionNumberExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0801c61c48b8b63d0c707c9ac3828fccf7e2370efd99192cf032510920979afb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putNumberExpression", [value]))

    @jsii.member(jsii_name="putStringExpression")
    def put_string_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionStringExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d7147d22c39d6c582bd6d7c941ca09ec75309f5de520ba37a1023919b1160308)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStringExpression", [value]))

    @jsii.member(jsii_name="putVerdictExpression")
    def put_verdict_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionVerdictExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__33bcf00df0c706e70b5e90f9fd9c0a9536cd0d96efe1deee4065780e44e182b9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVerdictExpression", [value]))

    @jsii.member(jsii_name="resetBooleanExpression")
    def reset_boolean_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBooleanExpression", []))

    @jsii.member(jsii_name="resetDmarcExpression")
    def reset_dmarc_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDmarcExpression", []))

    @jsii.member(jsii_name="resetIpExpression")
    def reset_ip_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIpExpression", []))

    @jsii.member(jsii_name="resetNumberExpression")
    def reset_number_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNumberExpression", []))

    @jsii.member(jsii_name="resetStringExpression")
    def reset_string_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStringExpression", []))

    @jsii.member(jsii_name="resetVerdictExpression")
    def reset_verdict_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVerdictExpression", []))

    @builtins.property
    @jsii.member(jsii_name="booleanExpression")
    def boolean_expression(
        self,
    ) -> "MailmanagerRuleSetRuleConditionBooleanExpressionList":
        return typing.cast("MailmanagerRuleSetRuleConditionBooleanExpressionList", jsii.get(self, "booleanExpression"))

    @builtins.property
    @jsii.member(jsii_name="dmarcExpression")
    def dmarc_expression(self) -> "MailmanagerRuleSetRuleConditionDmarcExpressionList":
        return typing.cast("MailmanagerRuleSetRuleConditionDmarcExpressionList", jsii.get(self, "dmarcExpression"))

    @builtins.property
    @jsii.member(jsii_name="ipExpression")
    def ip_expression(self) -> "MailmanagerRuleSetRuleConditionIpExpressionList":
        return typing.cast("MailmanagerRuleSetRuleConditionIpExpressionList", jsii.get(self, "ipExpression"))

    @builtins.property
    @jsii.member(jsii_name="numberExpression")
    def number_expression(
        self,
    ) -> "MailmanagerRuleSetRuleConditionNumberExpressionList":
        return typing.cast("MailmanagerRuleSetRuleConditionNumberExpressionList", jsii.get(self, "numberExpression"))

    @builtins.property
    @jsii.member(jsii_name="stringExpression")
    def string_expression(
        self,
    ) -> "MailmanagerRuleSetRuleConditionStringExpressionList":
        return typing.cast("MailmanagerRuleSetRuleConditionStringExpressionList", jsii.get(self, "stringExpression"))

    @builtins.property
    @jsii.member(jsii_name="verdictExpression")
    def verdict_expression(
        self,
    ) -> "MailmanagerRuleSetRuleConditionVerdictExpressionList":
        return typing.cast("MailmanagerRuleSetRuleConditionVerdictExpressionList", jsii.get(self, "verdictExpression"))

    @builtins.property
    @jsii.member(jsii_name="booleanExpressionInput")
    def boolean_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionBooleanExpression"]]], jsii.get(self, "booleanExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="dmarcExpressionInput")
    def dmarc_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionDmarcExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionDmarcExpression"]]], jsii.get(self, "dmarcExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="ipExpressionInput")
    def ip_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionIpExpression"]]], jsii.get(self, "ipExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="numberExpressionInput")
    def number_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionNumberExpression"]]], jsii.get(self, "numberExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="stringExpressionInput")
    def string_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpression"]]], jsii.get(self, "stringExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="verdictExpressionInput")
    def verdict_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpression"]]], jsii.get(self, "verdictExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleCondition"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleCondition"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleCondition"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9367fbda8398e4656d261d32e1c36cc9ffa0df234ec3b4e7a74eed1a74c018c0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleConditionStringExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionStringExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0770875deb546badc1639ad489491b1c1462461720440549fa98240f9261d5b3)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionStringExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={
        "analysis": "analysis",
        "attribute": "attribute",
        "client_certificate_attribute": "clientCertificateAttribute",
        "mime_header_attribute": "mimeHeaderAttribute",
    },
)
class MailmanagerRuleSetRuleConditionStringExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        attribute: typing.Optional[builtins.str] = None,
        client_certificate_attribute: typing.Optional[builtins.str] = None,
        mime_header_attribute: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        :param client_certificate_attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#client_certificate_attribute MailmanagerRuleSet#client_certificate_attribute}.
        :param mime_header_attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mime_header_attribute MailmanagerRuleSet#mime_header_attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__39a78e1c9946ae7dcbb63bcffe2e12efe0b9a90de97c9297e7c615a15e714d69)
            check_type(argname="argument analysis", value=analysis, expected_type=type_hints["analysis"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
            check_type(argname="argument client_certificate_attribute", value=client_certificate_attribute, expected_type=type_hints["client_certificate_attribute"])
            check_type(argname="argument mime_header_attribute", value=mime_header_attribute, expected_type=type_hints["mime_header_attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if analysis is not None:
            self._values["analysis"] = analysis
        if attribute is not None:
            self._values["attribute"] = attribute
        if client_certificate_attribute is not None:
            self._values["client_certificate_attribute"] = client_certificate_attribute
        if mime_header_attribute is not None:
            self._values["mime_header_attribute"] = mime_header_attribute

    @builtins.property
    def analysis(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def client_certificate_attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#client_certificate_attribute MailmanagerRuleSet#client_certificate_attribute}.'''
        result = self._values.get("client_certificate_attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def mime_header_attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mime_header_attribute MailmanagerRuleSet#mime_header_attribute}.'''
        result = self._values.get("mime_header_attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionStringExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6908bff72330f5b114d4889a88e20677f6f834058932bb242d084aa92cbbb0c7)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__78e1d0d36906fa0baf655437b73dab4e3946b432b34af354e5f3cebd317307eb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bb68c43a9cb7fd45e20bdcc6217ec825102671da2cecae56762759a973597e1e)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ec267d435b38f463ae923145a84b0440d38dda63d8e18eb335d0eeba6f05cf58)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b0c18c084bc71f8d464da537b7abc169c73cccd8c7a51f4fb7fe33233341843b)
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
            type_hints = cached_type_hints(_typecheckingstub__3a58bc23de76805269cb1ed93e18d419be38a98fd4905bf6db08a2d5c8d6e442)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2bfa97f5475bc9bf3ece22352317002c24a4ca750c3845167edd54845de3eaf4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f4acd3a990f161011d7631679f2518ad92564585b74de3f35019e1bf3bdd171c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionStringExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__11753250b92456c871490bc4f541386a1e1db75b9bbe56040920f8aabf8e7a7f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionStringExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__13a3c0b4e9a2af4fa03a3c79a9fbc8d87811984421522999dd23aeafb6708e84)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionStringExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0d9369ca5ea05e18b4a749390caf3b05c5ef66cd4193b4c9c1d07594ac72367e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionStringExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a3e843bd010854b33c6a33376086af3137f0661583e772fdaccd8e86203e9192)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c42e4fa052e8a8ec24b0e485e5526a3884f410583a76bf10fc99d7a22011bf4b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAnalysis", [value]))

    @jsii.member(jsii_name="resetAnalysis")
    def reset_analysis(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAnalysis", []))

    @jsii.member(jsii_name="resetAttribute")
    def reset_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAttribute", []))

    @jsii.member(jsii_name="resetClientCertificateAttribute")
    def reset_client_certificate_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetClientCertificateAttribute", []))

    @jsii.member(jsii_name="resetMimeHeaderAttribute")
    def reset_mime_header_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMimeHeaderAttribute", []))

    @builtins.property
    @jsii.member(jsii_name="analysis")
    def analysis(
        self,
    ) -> "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="clientCertificateAttributeInput")
    def client_certificate_attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "clientCertificateAttributeInput"))

    @builtins.property
    @jsii.member(jsii_name="mimeHeaderAttributeInput")
    def mime_header_attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mimeHeaderAttributeInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8a598d7828d9c01af4282ca37eefce385e07dbd3c22b5de90e8e1cbb30b1a255)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="clientCertificateAttribute")
    def client_certificate_attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "clientCertificateAttribute"))

    @client_certificate_attribute.setter
    def client_certificate_attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7a891d04947b9726ffaccc64522065be598fed4dfcbe40d0b3a501666ab0746e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "clientCertificateAttribute", value)

    @builtins.property
    @jsii.member(jsii_name="mimeHeaderAttribute")
    def mime_header_attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mimeHeaderAttribute"))

    @mime_header_attribute.setter
    def mime_header_attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__559a22057ad56e58db7a60b7b039bfc8b9ac9e9cfa77f7a3a1d77bd9b5fbce91)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mimeHeaderAttribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c6eea9926bb488297d7d76cf5402c5dbe6cc2fdcbac7a1b4678bbd80e8496c1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionStringExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__5c3dc273f8d03892ca34dbd3d76e94b5c28714fab84655562d7a1c813b8aa503)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionStringExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__429be218c0c896a153246fbd0fd0b6eed61fa19897fe99619992e4b98f4a8764)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionStringExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7e3cebac592293ff90bc31428164941a2329f33cad38fd8ca72050d6ab40a5b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionStringExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionStringExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b8a89d6be59e1e8c1eabc2aab3423d73464799988663681d19c8e7d39a7cb004)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionStringExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c154dcba05d4d3072207946f68a97283e561419c8cc441a8178be9e638a68b34)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleConditionStringExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleConditionStringExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionStringExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__61864853a03f28137ce55925919099932b17bbb69d79044db915af8296e63889)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__feaed2b1fede094ef9c8dcf3fdaffa1827bc13d50eead9cbe5382d360b95b018)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionStringExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a04b3947919884fc9775c855f83002d50a9d159f46cabe6bd8ff0dc9e06cf12f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleConditionVerdictExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dec482c447b8b2960177b722487efe315996a7ff3bf7d40c04396b2f3c800bf5)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionVerdictExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"analysis": "analysis", "attribute": "attribute"},
)
class MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        attribute: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1b9cb5514796fdf8bafb0b198212a40c8c2733e575ed5fe000788b80025e96d)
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
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d037bb96a38d780e81336769f6e38fbb1cd6c8567de6ce3e9a439f2eb376d0b9)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__677816db75b893669c547b9fcdebbb8a6ea60de30f3deb5af09c594f2261fbf1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e6c7fdbe48b787a914c0fa714782afa728563b48e4870ff1b43797676e23eb52)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c68d53dfeca25c2761e06051caba763bd9ecc2e536f616339ba623c8e215628b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b37c5273385f1af49db68fc3efc347e28000349437c083c4a7bf3c01f40a71cc)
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
            type_hints = cached_type_hints(_typecheckingstub__29c9cf75704c566b36f16276a684efd03a663e070bdd990e5aca7bd87ac79f29)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3638d51e9c366123de6ba17769a620611b7c3ba200f499d352a2a5ea42b452f8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f53ddf75c517c05f5a8584efaae99326ec03db45c5c6f595193368e00f5c16c5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__4441384257ba15fdc1db38531dd7e17e30d473fdbb0935717bf77c93e711207d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3966e3f6f1a8b7e2b6bcbaa1c0964770b0797fe8d3c27efce50e525e49baef69)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f31f38197a690ee490e289cd885d50cb7f49a7eff4e28e17805ae6dac3d956f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a39f697814014a00a258867a20ad26274e7a6c038a5f13690368bbe63a6a6b6a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc6cdc3fcd10de6c8eaaf2d909134526d81855be88bcae1f7e9d4b16ab67b6a9)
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
    ) -> "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__a3e7d650480450f0b6aa4a5628a7640eefd6d8240b32d4dcf97e2602fa1a6e4d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e55f3588e3fe19910dd513561e6c2ecba56b12a5289c3ad234a8cb32f23589d2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionVerdictExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__3fd47e2592afa9fcd3f94b05b9c5038e40834b8b8db47aef3ce214e274e1cea4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleConditionVerdictExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cad37a50eb4e62f7b4c7d472134237ddcaa5092215b13b0ecdd957ea202984eb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleConditionVerdictExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e315a068c1dce73a8308c101efd4f729b13a3851cc1d9f75bf638e15016c6822)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleConditionVerdictExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleConditionVerdictExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__9174c69f69acdde302572432324ec1a4ff2e98c5903a778a9035ffb2acc89b0c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__be7f9a49549fa91e876d85be6a67db3c47758ca1b486c92ea88787d6b816f421)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(
        self,
    ) -> "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__f76bb8ae8c4de8ace1166988d5fe9022bdd8033e06035c91607270b2b7276e51)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e21fa51f98ff6dbdf2eeed296091458b49929b64021935a3ed46f04e0f9b52f7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleConditionVerdictExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7cc7370a0e8a8886f8f5c08556da2b038da50a77cdd20e818d1c509e71cb5e10)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleList",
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
            type_hints = cached_type_hints(_typecheckingstub__1af2b1d274231fda04ef0dcad292a9a84fe1d262ad7f16bd07d62bbc54cc22ff)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MailmanagerRuleSetRuleOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__19fb5c2cb7628e002f079d0729e072fc46560407a42e9ca1b8d884001657f23c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRule"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRule"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRule"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f4754b135fc93639feea06a8940478ba8a25f96ef1fc4ba842eb71ef5138af15)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__592d8fb688646f93b7f95912bd0f8cc13d1bf385ee9f72f6ffd80fa41a3f04b9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAction")
    def put_action(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleAction", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__acdf796c6bc45bcaa98373dfa115d310fa0deaf481052caeff68c81b02ba17d7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAction", [value]))

    @jsii.member(jsii_name="putCondition")
    def put_condition(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleCondition", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__420bdbc5e192c2c442bc3aab4ed0c5a2fa3dd71fc854591af17d5314a44dc04d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCondition", [value]))

    @jsii.member(jsii_name="putUnless")
    def put_unless(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnless", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__176f5091f9bb11a710f916f8aee0fd92a59f0b2f6e88ee8b3e8f943e08335b66)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putUnless", [value]))

    @jsii.member(jsii_name="resetAction")
    def reset_action(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAction", []))

    @jsii.member(jsii_name="resetCondition")
    def reset_condition(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCondition", []))

    @jsii.member(jsii_name="resetName")
    def reset_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetName", []))

    @jsii.member(jsii_name="resetUnless")
    def reset_unless(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUnless", []))

    @builtins.property
    @jsii.member(jsii_name="action")
    def action(self) -> "MailmanagerRuleSetRuleActionList":
        return typing.cast("MailmanagerRuleSetRuleActionList", jsii.get(self, "action"))

    @builtins.property
    @jsii.member(jsii_name="condition")
    def condition(self) -> "MailmanagerRuleSetRuleConditionList":
        return typing.cast("MailmanagerRuleSetRuleConditionList", jsii.get(self, "condition"))

    @builtins.property
    @jsii.member(jsii_name="unless")
    def unless(self) -> "MailmanagerRuleSetRuleUnlessList":
        return typing.cast("MailmanagerRuleSetRuleUnlessList", jsii.get(self, "unless"))

    @builtins.property
    @jsii.member(jsii_name="actionInput")
    def action_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleAction"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleAction"]]], jsii.get(self, "actionInput"))

    @builtins.property
    @jsii.member(jsii_name="conditionInput")
    def condition_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleCondition"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleCondition"]]], jsii.get(self, "conditionInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="unlessInput")
    def unless_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnless"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnless"]]], jsii.get(self, "unlessInput"))

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d8bd35e93cd4693f4cfdb2caac365a053fa4ebd943ac2081ca725aeced894a17)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRule"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRule"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRule"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e38e1097c0019629f87adc43dd5b915575fd655d52e60ba9de0dada9e5d65b6a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnless",
    jsii_struct_bases=[],
    name_mapping={
        "boolean_expression": "booleanExpression",
        "dmarc_expression": "dmarcExpression",
        "ip_expression": "ipExpression",
        "number_expression": "numberExpression",
        "string_expression": "stringExpression",
        "verdict_expression": "verdictExpression",
    },
)
class MailmanagerRuleSetRuleUnless:
    def __init__(
        self,
        *,
        boolean_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        dmarc_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessDmarcExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ip_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessIpExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        number_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessNumberExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        string_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessStringExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
        verdict_expression: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessVerdictExpression", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param boolean_expression: boolean_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#boolean_expression MailmanagerRuleSet#boolean_expression}
        :param dmarc_expression: dmarc_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#dmarc_expression MailmanagerRuleSet#dmarc_expression}
        :param ip_expression: ip_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#ip_expression MailmanagerRuleSet#ip_expression}
        :param number_expression: number_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#number_expression MailmanagerRuleSet#number_expression}
        :param string_expression: string_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#string_expression MailmanagerRuleSet#string_expression}
        :param verdict_expression: verdict_expression block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#verdict_expression MailmanagerRuleSet#verdict_expression}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b56d28b677637bda10c193aee1a9365efba124658e172ac195069fe8a441740)
            check_type(argname="argument boolean_expression", value=boolean_expression, expected_type=type_hints["boolean_expression"])
            check_type(argname="argument dmarc_expression", value=dmarc_expression, expected_type=type_hints["dmarc_expression"])
            check_type(argname="argument ip_expression", value=ip_expression, expected_type=type_hints["ip_expression"])
            check_type(argname="argument number_expression", value=number_expression, expected_type=type_hints["number_expression"])
            check_type(argname="argument string_expression", value=string_expression, expected_type=type_hints["string_expression"])
            check_type(argname="argument verdict_expression", value=verdict_expression, expected_type=type_hints["verdict_expression"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if boolean_expression is not None:
            self._values["boolean_expression"] = boolean_expression
        if dmarc_expression is not None:
            self._values["dmarc_expression"] = dmarc_expression
        if ip_expression is not None:
            self._values["ip_expression"] = ip_expression
        if number_expression is not None:
            self._values["number_expression"] = number_expression
        if string_expression is not None:
            self._values["string_expression"] = string_expression
        if verdict_expression is not None:
            self._values["verdict_expression"] = verdict_expression

    @builtins.property
    def boolean_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpression"]]]:
        '''boolean_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#boolean_expression MailmanagerRuleSet#boolean_expression}
        '''
        result = self._values.get("boolean_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpression"]]], result)

    @builtins.property
    def dmarc_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessDmarcExpression"]]]:
        '''dmarc_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#dmarc_expression MailmanagerRuleSet#dmarc_expression}
        '''
        result = self._values.get("dmarc_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessDmarcExpression"]]], result)

    @builtins.property
    def ip_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpression"]]]:
        '''ip_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#ip_expression MailmanagerRuleSet#ip_expression}
        '''
        result = self._values.get("ip_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpression"]]], result)

    @builtins.property
    def number_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpression"]]]:
        '''number_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#number_expression MailmanagerRuleSet#number_expression}
        '''
        result = self._values.get("number_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpression"]]], result)

    @builtins.property
    def string_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpression"]]]:
        '''string_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#string_expression MailmanagerRuleSet#string_expression}
        '''
        result = self._values.get("string_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpression"]]], result)

    @builtins.property
    def verdict_expression(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpression"]]]:
        '''verdict_expression block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#verdict_expression MailmanagerRuleSet#verdict_expression}
        '''
        result = self._values.get("verdict_expression")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpression"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnless(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleUnlessBooleanExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8f1dcab6f32c577e48a260e33fef4f717b668a87ad72490fc6772ac8a56bab81)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument evaluate", value=evaluate, expected_type=type_hints["evaluate"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
        }
        if evaluate is not None:
            self._values["evaluate"] = evaluate

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessBooleanExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={
        "analysis": "analysis",
        "attribute": "attribute",
        "is_in_address_list": "isInAddressList",
    },
)
class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        attribute: typing.Optional[builtins.str] = None,
        is_in_address_list: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        :param is_in_address_list: is_in_address_list block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#is_in_address_list MailmanagerRuleSet#is_in_address_list}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5c68583ef15142119d25169bb38e8c7cfa984abbffde80e6f7c4c322311af235)
            check_type(argname="argument analysis", value=analysis, expected_type=type_hints["analysis"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
            check_type(argname="argument is_in_address_list", value=is_in_address_list, expected_type=type_hints["is_in_address_list"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if analysis is not None:
            self._values["analysis"] = analysis
        if attribute is not None:
            self._values["attribute"] = attribute
        if is_in_address_list is not None:
            self._values["is_in_address_list"] = is_in_address_list

    @builtins.property
    def analysis(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def is_in_address_list(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        '''is_in_address_list block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#is_in_address_list MailmanagerRuleSet#is_in_address_list}
        '''
        result = self._values.get("is_in_address_list")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ab5e9961a4518fb03dbe1be6aa852574f631f909caad36e13f1d6df5ad5cd20e)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__9c82245b04d6127585c28b7039a51843163eb0d4b4890b512b72c423604db752)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__39de1ffee7dba04c6d160d4c316464c57325e57a4cee507c82ee8db8895d0d27)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2973411e8f8a9accd9accd515ea514338a32248e1ccf3c75f6fa9b1f356bbd4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4a34207c3b34d152bf028dc59cc067c79c3981084970614d908d2b253f04747c)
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
            type_hints = cached_type_hints(_typecheckingstub__fff243f45f572d695a5ccfc81e3d2fdd9de3e9eb59cb629874e2e43e9a485f44)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7303429ffe915fa8447efc985db92f581a5c74e3388f1cfc0e0d970f2f784617)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fab64b9e0d54d6e30ff2e2f9285af6580676ecc1396e0aa9fe64332bcdcf0692)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct",
    jsii_struct_bases=[],
    name_mapping={"address_lists": "addressLists", "attribute": "attribute"},
)
class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct:
    def __init__(
        self,
        *,
        address_lists: typing.Sequence[builtins.str],
        attribute: builtins.str,
    ) -> None:
        '''
        :param address_lists: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#address_lists MailmanagerRuleSet#address_lists}.
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__89935c9caa9cb884bfaf509cd397cf57bb89662ab4e24724b22770bf610aaa4d)
            check_type(argname="argument address_lists", value=address_lists, expected_type=type_hints["address_lists"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "address_lists": address_lists,
            "attribute": attribute,
        }

    @builtins.property
    def address_lists(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#address_lists MailmanagerRuleSet#address_lists}.'''
        result = self._values.get("address_lists")
        assert result is not None, "Required property 'address_lists' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructList",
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
            type_hints = cached_type_hints(_typecheckingstub__1ee4f98073d33ac51920601ea4d0d5ea4fe2687a475ffe58305c0ddd1ba50c62)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0fd891462b688a14d915349bc4a0caa948cfc13c8cb7f77048fd38f2ea376a35)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f491972b261aab1fb51d582826f6bde9067abe5fe8b35ff199528c9790b42a63)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__192d17e78702e3cb5da5d629e1b849bc48c41437f92da0b296b022ef45c7738b)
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
            type_hints = cached_type_hints(_typecheckingstub__79000ae7d33a55b9403b14169ef3eb47f667b7c771a8939ed01b74234f044e28)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "addressLists", value)

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00c371f4fc50d3b1c7e01ded668185024a7a3797ea422e4ca8e2d13326891407)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__823e5c4daea47cd1b9b9174a82876bb0889bd2d36d45897d385c0925137b40b1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__cfe9fc5bfa3b39b7caa91d0b8bf8fb93f88a0ee43142ce9952a2b5b72789a72e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0a4f93a4ee1726fe1d848037fae5b02da3d3ec54d7379a29926046d072f53bdb)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17b8d63fb5548837359b7542cbe3ee8773d78c1a142f24601d015ba6401ecef8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__6e2c9e24b24a81f5856877ebed49cf7cafc67250e282f7d52982e1071d2c1cd1)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f056c93a32584e89e47bdf9877f1cea139b0f9c72fb96eec97a882e2eacdccd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAnalysis", [value]))

    @jsii.member(jsii_name="putIsInAddressList")
    def put_is_in_address_list(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__74d5063ee5e40da510300be42d8e9ee542f9bc21c314d6aad72157faa10766df)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIsInAddressList", [value]))

    @jsii.member(jsii_name="resetAnalysis")
    def reset_analysis(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAnalysis", []))

    @jsii.member(jsii_name="resetAttribute")
    def reset_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAttribute", []))

    @jsii.member(jsii_name="resetIsInAddressList")
    def reset_is_in_address_list(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIsInAddressList", []))

    @builtins.property
    @jsii.member(jsii_name="analysis")
    def analysis(
        self,
    ) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="isInAddressList")
    def is_in_address_list(
        self,
    ) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructList":
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructList", jsii.get(self, "isInAddressList"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="isInAddressListInput")
    def is_in_address_list_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct"]]], jsii.get(self, "isInAddressListInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__40089674a28bded1b8252515273ba9e307cbdb4a475690ab556668a5f94089fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__19ac90a1e2ffdaed930bdb315920ac3f7d8131f8f41c1bf52265ce40b13572c5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessBooleanExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__a9592af0a7c079dd5b54f1873cf3972777356ab09b2525908abbea003aff75a9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6c6ecc091fd95bea594152838f8ea01aeb629546230f2d84f641855b82ef85ab)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d3979ec05666ad423859058608362adba6b451142d47169e089ce8f835e0a21c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessBooleanExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessBooleanExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__ea52a872a0360b641ffcfabdbd19a5c16fea35f335747a847c128e5938bb1ebb)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__38a35507c284b0d807cae117c77062b6b507002dcc731ab8448a4eefbe5bc8fa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__03fc5c452e9bab47e38e011f7d4197d4ab8e2720b81cad01aa5e2fd4f0f38216)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessBooleanExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__463a23207f227d2e9e79537cbdcde3e9bd5a7ca8bb080a9be6f84d677fd7baba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessDmarcExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values"},
)
class MailmanagerRuleSetRuleUnlessDmarcExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1384f3fca7b039e82f7c1df2c15375ab8bea8b3a57a9349a1563bd80a8b60bb0)
            check_type(argname="argument operator", value=operator, expected_type=type_hints["operator"])
            check_type(argname="argument values", value=values, expected_type=type_hints["values"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "operator": operator,
            "values": values,
        }

    @builtins.property
    def operator(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessDmarcExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleUnlessDmarcExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessDmarcExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__cfa0b02de19df1c37fed2df6274ec7187cb503a20c7d80b0d732fa826c027e46)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessDmarcExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b113a8e8325dc129a2e3051b489c84f5fa8b6ce14467909dd023fc8dcc4fe17c)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessDmarcExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessDmarcExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessDmarcExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessDmarcExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd32be888326ba23b733bf8d415ef5783fff9fe858e9d0baa8a851563894a7dc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessDmarcExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessDmarcExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__0e7d3c007722fee11b71faa35dd6a14394b24d0e1aefeb8f71a4f0db9e67b52f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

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
            type_hints = cached_type_hints(_typecheckingstub__75cc58a4fdf710a6c3670bfccf78821f4e23b09b5f489a5df0dfdeb92bf07065)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b667e23d3604e51bd29ff5a0808ef156f129e5689ea9ffb6c8b17f0b02666861)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessDmarcExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessDmarcExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessDmarcExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__adf0adc2fab9b33c9626e6c3dcffde7aaac378b87fc83b19ddb28d2e3ccf20fc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessIpExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleUnlessIpExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0019912348a9ed7f2bd4007f1541a38499c74a3698f2b1af8b4872336f6ac4ff)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessIpExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessIpExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"attribute": "attribute"},
)
class MailmanagerRuleSetRuleUnlessIpExpressionEvaluate:
    def __init__(self, *, attribute: builtins.str) -> None:
        '''
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7fd610c966dcf49288322fb19b0789e56aefb624ee6bf82a3656131fd2b01abf)
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "attribute": attribute,
        }

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessIpExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleUnlessIpExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessIpExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__96cb331df4214879cbbba534925c77a821a6b01b5c2713a7c9b5d9eb65c735ea)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessIpExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b6307edc0d98dc60ee060345129db2ca68ce7a5e374dbd16888cd3cd89f842a1)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessIpExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3aff236d8b769da3f5c3caccfb2af164af8011141a39f058f7b5c527c8c9dff5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessIpExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessIpExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f13ab4f7ad31d7db2c4aa2b560bed48e84c4148cf6438b5504a7616ab46fc219)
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
            type_hints = cached_type_hints(_typecheckingstub__1df611e527de20bcaf8523f3b0fd1713db9164d89f02770e7ccad6497d2de368)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c6e3928d4ae727027eadf0a74470ce1c348cf5786bec86845bcd94143ce6315)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessIpExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessIpExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__ee18096deef2409ea7adb68c0e2ec3694eba0dc5dacc040360f1ea4ebd3c8e33)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessIpExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e8b80da9077e7c10cddf1a05a2a38b08f5b48e3817a551ddd477a2628a24c68e)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessIpExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__41177737129756684570f5811b74ac9b5bdaab160f27c1715caf5688e39feca5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessIpExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessIpExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1c525cf84b476f38805c7205b55eee9beeb14c15e243c7162d192b6b94329c4b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dc9ada83625d1a204a5f4187f54d09f41b683238abe88e3b877ef83f54ec7c82)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleUnlessIpExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleUnlessIpExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__20f684583ff4c6c77add6749f7cbda90a0e7018abfc90dcfaa1c31ca75eb2465)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0cc057e8c45555238714962ed0c0911cc9315db50c8bffec6ca7511b3ef7c441)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessIpExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessIpExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessIpExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a8645ca758caa025937c696458e1ad36fbc8b374df79794c7b98ebbcd2fd6578)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessList",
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
            type_hints = cached_type_hints(_typecheckingstub__cbb33712896c1c7ebce5865c6de01a7ad371f107156fa61892a97214456c05f5)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "MailmanagerRuleSetRuleUnlessOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c721cbe7c8f593a04ebcc9e64ffd7241b19fe086c3f85fdde1cdeeea2d56446f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnless"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnless"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnless"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b27fbdfc79103810f59e13f162df3c69ffad1dcd355fa8b47449b38a84ffc4a3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessNumberExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "value": "value", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleUnlessNumberExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        value: jsii.Number,
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#value MailmanagerRuleSet#value}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e52ef66513be5e059b1639003ce26658efc4ab02d85020e96d44a04c8bf62ec4)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#value MailmanagerRuleSet#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessNumberExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"attribute": "attribute"},
)
class MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate:
    def __init__(self, *, attribute: builtins.str) -> None:
        '''
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d2d738df225376f4d3b7eba62aa3a7ca509d0025d7235c2ff5b80562313d3e3)
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "attribute": attribute,
        }

    @builtins.property
    def attribute(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        assert result is not None, "Required property 'attribute' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__8b8c896fcf17c1f09915e7c6449e1cd513af6d792866b6abc9270d3eb5fc0b7b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d7762d2cabf079144a36e6bd4e9bf2affe74043ac853b7d9840fe5c0e0d40b0a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__21dbf2868758c2e13de60c5421f6712b31b2a0fc7b2818a3f38a279816af8f2e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__d012f44dd8f2f7df6088cb659217b13736f7d10a9a99d755b2b73086f1dc0e86)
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
            type_hints = cached_type_hints(_typecheckingstub__7aff0598cee7a6b882916cf99a3a7f9f3161913056c04931bef5c44d17585e70)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__85c5bda03601caa38010ff25cecfa5a6df3ec1cd0b9c97e43dabe71ae3b9029c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessNumberExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessNumberExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__14d505e7b5ef761a049e1fdc8f0e978d53b809769c5bec18b98a5694e687e940)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessNumberExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__16a58faeaa2dbb56f5388d9545ccc9fcb44dbfe0c719c1c10bda93f40f854a7f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessNumberExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__10bf023472f1c2cd309f56c8d3eb092fe9c484543700c7f6ff4c573b0e05cb00)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessNumberExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessNumberExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__77012f0c412c8d4d123d588c0ed1ffdee28530ff19cdcc743ae778616d69b78a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c7be0ca875cfac8b08ec83fc2a417c225c4d5aaf49f4966adb31256d782e986e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

    @builtins.property
    @jsii.member(jsii_name="operatorInput")
    def operator_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "operatorInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="operator")
    def operator(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "operator"))

    @operator.setter
    def operator(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cb1285f933c8ebc7ff53173070aa756cda11ee647d4abab920aeffd4fa2a9344)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "value"))

    @value.setter
    def value(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d29bb3747170450c7072d00da515034c25e41c41492af8387a66e483c6bba949)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessNumberExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessNumberExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessNumberExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1debc655499ae140f35e0a25a88f575b9d097ac6a6606ee5b7e7a5101197973f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__3b3010bb334dca64e9f390030421ac9f873c536a3db2c7bc6ff16a0ad7e29d20)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putBooleanExpression")
    def put_boolean_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessBooleanExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dabb449ecef4dd9dad32a056ba6125e445ba020984fedbe87f3cd4bc0beae004)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putBooleanExpression", [value]))

    @jsii.member(jsii_name="putDmarcExpression")
    def put_dmarc_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessDmarcExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f62bede1d0f9053b73eb4d742e3a9d8b5d0ba3ee687d3e759d2a530552f23b8f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDmarcExpression", [value]))

    @jsii.member(jsii_name="putIpExpression")
    def put_ip_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessIpExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c49db6ac482d873ec375cf648eed4807040ae6c3c16f01f83b561bd003702754)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIpExpression", [value]))

    @jsii.member(jsii_name="putNumberExpression")
    def put_number_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessNumberExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__da518956cf4da46ccc900cc419a0ba6a5bba50f1a2e15285e99b785314632010)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putNumberExpression", [value]))

    @jsii.member(jsii_name="putStringExpression")
    def put_string_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessStringExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4b21ddb7e85ce383f41af68ef61f68b05b644806ba13267efe29da48c846bbad)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putStringExpression", [value]))

    @jsii.member(jsii_name="putVerdictExpression")
    def put_verdict_expression(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessVerdictExpression", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d38d09de9390c0af61cffa2edd6e21461b963948fbccc9861fae4ef5c2311cd2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVerdictExpression", [value]))

    @jsii.member(jsii_name="resetBooleanExpression")
    def reset_boolean_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetBooleanExpression", []))

    @jsii.member(jsii_name="resetDmarcExpression")
    def reset_dmarc_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDmarcExpression", []))

    @jsii.member(jsii_name="resetIpExpression")
    def reset_ip_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIpExpression", []))

    @jsii.member(jsii_name="resetNumberExpression")
    def reset_number_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNumberExpression", []))

    @jsii.member(jsii_name="resetStringExpression")
    def reset_string_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStringExpression", []))

    @jsii.member(jsii_name="resetVerdictExpression")
    def reset_verdict_expression(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVerdictExpression", []))

    @builtins.property
    @jsii.member(jsii_name="booleanExpression")
    def boolean_expression(self) -> "MailmanagerRuleSetRuleUnlessBooleanExpressionList":
        return typing.cast("MailmanagerRuleSetRuleUnlessBooleanExpressionList", jsii.get(self, "booleanExpression"))

    @builtins.property
    @jsii.member(jsii_name="dmarcExpression")
    def dmarc_expression(self) -> "MailmanagerRuleSetRuleUnlessDmarcExpressionList":
        return typing.cast("MailmanagerRuleSetRuleUnlessDmarcExpressionList", jsii.get(self, "dmarcExpression"))

    @builtins.property
    @jsii.member(jsii_name="ipExpression")
    def ip_expression(self) -> "MailmanagerRuleSetRuleUnlessIpExpressionList":
        return typing.cast("MailmanagerRuleSetRuleUnlessIpExpressionList", jsii.get(self, "ipExpression"))

    @builtins.property
    @jsii.member(jsii_name="numberExpression")
    def number_expression(self) -> "MailmanagerRuleSetRuleUnlessNumberExpressionList":
        return typing.cast("MailmanagerRuleSetRuleUnlessNumberExpressionList", jsii.get(self, "numberExpression"))

    @builtins.property
    @jsii.member(jsii_name="stringExpression")
    def string_expression(self) -> "MailmanagerRuleSetRuleUnlessStringExpressionList":
        return typing.cast("MailmanagerRuleSetRuleUnlessStringExpressionList", jsii.get(self, "stringExpression"))

    @builtins.property
    @jsii.member(jsii_name="verdictExpression")
    def verdict_expression(self) -> "MailmanagerRuleSetRuleUnlessVerdictExpressionList":
        return typing.cast("MailmanagerRuleSetRuleUnlessVerdictExpressionList", jsii.get(self, "verdictExpression"))

    @builtins.property
    @jsii.member(jsii_name="booleanExpressionInput")
    def boolean_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessBooleanExpression"]]], jsii.get(self, "booleanExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="dmarcExpressionInput")
    def dmarc_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessDmarcExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessDmarcExpression"]]], jsii.get(self, "dmarcExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="ipExpressionInput")
    def ip_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessIpExpression"]]], jsii.get(self, "ipExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="numberExpressionInput")
    def number_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessNumberExpression"]]], jsii.get(self, "numberExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="stringExpressionInput")
    def string_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpression"]]], jsii.get(self, "stringExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="verdictExpressionInput")
    def verdict_expression_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpression"]]], jsii.get(self, "verdictExpressionInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnless"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnless"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnless"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0b90465033784bdfacc5ba6fde36f362875f964da38b0ad2611f66733fae3359)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleUnlessStringExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f3f89ee79e2687e9ba9288a110d14552369615a4dce892b7c68e7798db2071fe)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessStringExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={
        "analysis": "analysis",
        "attribute": "attribute",
        "client_certificate_attribute": "clientCertificateAttribute",
        "mime_header_attribute": "mimeHeaderAttribute",
    },
)
class MailmanagerRuleSetRuleUnlessStringExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        attribute: typing.Optional[builtins.str] = None,
        client_certificate_attribute: typing.Optional[builtins.str] = None,
        mime_header_attribute: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        :param client_certificate_attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#client_certificate_attribute MailmanagerRuleSet#client_certificate_attribute}.
        :param mime_header_attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mime_header_attribute MailmanagerRuleSet#mime_header_attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d62019d52eeb71231a9cbe40b294843a4e2d3e6d73466ff322f40b80b475cdf0)
            check_type(argname="argument analysis", value=analysis, expected_type=type_hints["analysis"])
            check_type(argname="argument attribute", value=attribute, expected_type=type_hints["attribute"])
            check_type(argname="argument client_certificate_attribute", value=client_certificate_attribute, expected_type=type_hints["client_certificate_attribute"])
            check_type(argname="argument mime_header_attribute", value=mime_header_attribute, expected_type=type_hints["mime_header_attribute"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if analysis is not None:
            self._values["analysis"] = analysis
        if attribute is not None:
            self._values["attribute"] = attribute
        if client_certificate_attribute is not None:
            self._values["client_certificate_attribute"] = client_certificate_attribute
        if mime_header_attribute is not None:
            self._values["mime_header_attribute"] = mime_header_attribute

    @builtins.property
    def analysis(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def client_certificate_attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#client_certificate_attribute MailmanagerRuleSet#client_certificate_attribute}.'''
        result = self._values.get("client_certificate_attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def mime_header_attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#mime_header_attribute MailmanagerRuleSet#mime_header_attribute}.'''
        result = self._values.get("mime_header_attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessStringExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4d0ccf28b3517c5cf0db1d7e979b96e81750292ebeb72fc5e5256a993bd44f0b)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__93f5b723ad2adab39f9381295d8b7ddd62edbb7a7321a67ebc345da32be441ac)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9702afc94b45817f1ad314da8e45f3e4dcfc7f6e4a7cd02af6db13e350c64cee)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c2b58b27962c986ea971e4176989285f5d6c73cb460e6988abe8fa345be13f42)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c295c2830cea110ec9e7926ab12cc287c9b94efc96ea2026313d273b96ba0f8e)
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
            type_hints = cached_type_hints(_typecheckingstub__afbb19797f5a529727ad007ee9294bc883aded10a7b83f7cac1e5d3890691dcd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fefbae88a10722d4fe3f6bb500b441410a8ff5c36c096da181df3b056c39ceb8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cda1824ea7732fb5fd875761b4faa1a4890e4f43d96f91290cb9e4f47473a87a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessStringExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__a7c6c95bb2b27e952441973b897eadb9696b8305985bdf4c8e98e3c715e417a3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1395dfda40ccaf69a87f727996f96e50359cd0281161078632c04c0780f8695)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessStringExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a34966de2dbb85f6129816c5dead16986684eb2cd896420a8a30d9ab2a1aac2a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessStringExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__14b2e9eb326b389e9efaf805a377211e9d00eed3cdbc1e4ad2171287ffcce8ec)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e08b700075dcecc9af0873ceca2799931e4f422e2ff619175f982b649822c7a0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAnalysis", [value]))

    @jsii.member(jsii_name="resetAnalysis")
    def reset_analysis(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAnalysis", []))

    @jsii.member(jsii_name="resetAttribute")
    def reset_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAttribute", []))

    @jsii.member(jsii_name="resetClientCertificateAttribute")
    def reset_client_certificate_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetClientCertificateAttribute", []))

    @jsii.member(jsii_name="resetMimeHeaderAttribute")
    def reset_mime_header_attribute(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetMimeHeaderAttribute", []))

    @builtins.property
    @jsii.member(jsii_name="analysis")
    def analysis(
        self,
    ) -> "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

    @builtins.property
    @jsii.member(jsii_name="attributeInput")
    def attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "attributeInput"))

    @builtins.property
    @jsii.member(jsii_name="clientCertificateAttributeInput")
    def client_certificate_attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "clientCertificateAttributeInput"))

    @builtins.property
    @jsii.member(jsii_name="mimeHeaderAttributeInput")
    def mime_header_attribute_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "mimeHeaderAttributeInput"))

    @builtins.property
    @jsii.member(jsii_name="attribute")
    def attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "attribute"))

    @attribute.setter
    def attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__01b3ae9c66e9a0a5daf42331fb5aaabbb83de95a210549a37be855b782c6a117)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="clientCertificateAttribute")
    def client_certificate_attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "clientCertificateAttribute"))

    @client_certificate_attribute.setter
    def client_certificate_attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ddc574351e5a5edb1b879de02440ffc44e1d103055d022a957023bcb2163aca0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "clientCertificateAttribute", value)

    @builtins.property
    @jsii.member(jsii_name="mimeHeaderAttribute")
    def mime_header_attribute(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "mimeHeaderAttribute"))

    @mime_header_attribute.setter
    def mime_header_attribute(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fe938e393197f36a057dd96ddabded3edb971a43a9e52b848c950cf6b6d41d70)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "mimeHeaderAttribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__340645f2b0868499f22a925e15ffe17e742c5efc29b29352dc62ca8861a58c14)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessStringExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__8f1b656dc9295278aa972a6bd5cb74c0b81e537b2105429c2bcd63eb707180d8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessStringExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2a07a5025ceea5061e32bd7050178b237152824346fa9d199574136f636d1590)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessStringExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9f1597c4294797843cd3d9417cbf13fb6cd93c6e63dbbb2988b02b6ee9cf46fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessStringExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessStringExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f839187069296f8a9e810d459047225e4d16bc4dd6b27868d8a5b69a92b7283e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fc60487e4c66486db01d70a6ebf5ddb237a2231c0d3a287240ebd75af93161ae)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleUnlessStringExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessStringExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__7947063f5eeffdc9144e3485d6f0a204bb9af56ecb4206c85415644eb5d21d31)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9ab1f02b6bf1b4244244e945542e91275be1dcd1e9158a37961327f4918f85b0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessStringExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__66106d4ccdacf2f2cb985e99ced3d505d4cfad004893216c928b495a3f5f3e53)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpression",
    jsii_struct_bases=[],
    name_mapping={"operator": "operator", "values": "values", "evaluate": "evaluate"},
)
class MailmanagerRuleSetRuleUnlessVerdictExpression:
    def __init__(
        self,
        *,
        operator: builtins.str,
        values: typing.Sequence[builtins.str],
        evaluate: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param operator: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.
        :param values: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.
        :param evaluate: evaluate block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f42805945036f97b38695d27f65b055dbde2197e602474249307828201091731)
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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#operator MailmanagerRuleSet#operator}.'''
        result = self._values.get("operator")
        assert result is not None, "Required property 'operator' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def values(self) -> typing.List[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#values MailmanagerRuleSet#values}.'''
        result = self._values.get("values")
        assert result is not None, "Required property 'values' is missing"
        return typing.cast(typing.List[builtins.str], result)

    @builtins.property
    def evaluate(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]]:
        '''evaluate block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#evaluate MailmanagerRuleSet#evaluate}
        '''
        result = self._values.get("evaluate")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessVerdictExpression(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate",
    jsii_struct_bases=[],
    name_mapping={"analysis": "analysis", "attribute": "attribute"},
)
class MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate:
    def __init__(
        self,
        *,
        analysis: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]]] = None,
        attribute: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param analysis: analysis block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        :param attribute: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e01dc9c19bac6d00a80bbe022fe40d989cdd74f10070676e27ee054a6a24b14)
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
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]]:
        '''analysis block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analysis MailmanagerRuleSet#analysis}
        '''
        result = self._values.get("analysis")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]], result)

    @builtins.property
    def attribute(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#attribute MailmanagerRuleSet#attribute}.'''
        result = self._values.get("attribute")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis",
    jsii_struct_bases=[],
    name_mapping={"analyzer": "analyzer", "result_field": "resultField"},
)
class MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis:
    def __init__(self, *, analyzer: builtins.str, result_field: builtins.str) -> None:
        '''
        :param analyzer: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.
        :param result_field: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__187f021f24ec165241b152540d842ea3a3c65016e1a6392f12e41ac599f0355a)
            check_type(argname="argument analyzer", value=analyzer, expected_type=type_hints["analyzer"])
            check_type(argname="argument result_field", value=result_field, expected_type=type_hints["result_field"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "analyzer": analyzer,
            "result_field": result_field,
        }

    @builtins.property
    def analyzer(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#analyzer MailmanagerRuleSet#analyzer}.'''
        result = self._values.get("analyzer")
        assert result is not None, "Required property 'analyzer' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def result_field(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_rule_set#result_field MailmanagerRuleSet#result_field}.'''
        result = self._values.get("result_field")
        assert result is not None, "Required property 'result_field' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisList",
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
            type_hints = cached_type_hints(_typecheckingstub__8830a5339b30d24ddd3e8582b493c3c6181b1478ab7ba5a2fe2cd56c8d790730)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ed69a55154f6502b6bfb4fd66f126eff1cd8516c91858a7a3e9f765e4d477658)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1632555843b7969809e4cb82ef644fe4c6dfe0116b04817155bcb9401a95692f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__fb257fdc82492f4f84b6de0c20e60887b304981957191094bf6c89353081163d)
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
            type_hints = cached_type_hints(_typecheckingstub__fde4297910fe693e704493e631bbb1a7ecc7fcbbd2092b16128ef6a7cb6c43a2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "analyzer", value)

    @builtins.property
    @jsii.member(jsii_name="resultField")
    def result_field(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "resultField"))

    @result_field.setter
    def result_field(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__be50692aef4bbe883043d23d3b27254cc9c8f9f1b0f7156c5ab2cb93833bac26)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "resultField", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fd976bd3fb72836a0c16d1b56e80714a38e9d530cf1688a76dfd53d5457ccc79)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateList",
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
            type_hints = cached_type_hints(_typecheckingstub__b6c377120c8f44eb29da7d29f7301967cd448df880e9a9ec8193b9df261d9643)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__711f7f046a388da132b91fec2f4eb591a88f243f08d33387f30b6aa51cebc0f9)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e20496e8992329c3362578fb843d43035ee3bdf859ba91596daec35a7e4400b0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e868f07a3fd12535dd94e992a81b305a949e096cee181695decfec66a81ca840)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAnalysis")
    def put_analysis(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__806557333730278fa8c378a3c2bf46779ebeb876fbcafbe841c91c96f89d9c38)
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
    ) -> "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisList":
        return typing.cast("MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisList", jsii.get(self, "analysis"))

    @builtins.property
    @jsii.member(jsii_name="analysisInput")
    def analysis_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis"]]], jsii.get(self, "analysisInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__bf3b49eb68b69a37d1518c009a103e490fd84d3799c10d7ebb47a84e4a5dbbd1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "attribute", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__386e22c6a438dd488927f8f51307cc5081910122b8f383ef6116a51f2ac72f76)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessVerdictExpressionList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionList",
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
            type_hints = cached_type_hints(_typecheckingstub__b17e0d27552b67d34ff933c096a15e50c24425ca9d4a50fd3adebb00b4848f1d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerRuleSetRuleUnlessVerdictExpressionOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f3915b33b147040bece18e7b9b813d019fbd351b0e365cf243d3dd74ddaaa4a6)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerRuleSetRuleUnlessVerdictExpressionOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpression"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpression"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpression"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79fc37c51a8d50ea3443077b93bbc6fb1e09d391505f75858bd58277e94f0f2d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerRuleSetRuleUnlessVerdictExpressionOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerRuleSet.MailmanagerRuleSetRuleUnlessVerdictExpressionOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__cd5cb5767cee524eb862e24708e186ded25860686344c4e1186011f922f45e48)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putEvaluate")
    def put_evaluate(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__96cbf09dcd94e326a5eeb23e62bcbec9706750115c174283478b163f1fd08ca4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEvaluate", [value]))

    @jsii.member(jsii_name="resetEvaluate")
    def reset_evaluate(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEvaluate", []))

    @builtins.property
    @jsii.member(jsii_name="evaluate")
    def evaluate(self) -> "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateList":
        return typing.cast("MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateList", jsii.get(self, "evaluate"))

    @builtins.property
    @jsii.member(jsii_name="evaluateInput")
    def evaluate_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate"]]], jsii.get(self, "evaluateInput"))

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
            type_hints = cached_type_hints(_typecheckingstub__7c1bd2cb3fa350eded2c027861550382ebe980e529c634e8bb249607057eefdf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "operator", value)

    @builtins.property
    @jsii.member(jsii_name="values")
    def values(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "values"))

    @values.setter
    def values(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__41b8ad1c8a70b86414c4832468739b7faa88982300ed1369261de52043d115ee)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "values", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpression"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpression"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerRuleSetRuleUnlessVerdictExpression"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__df3623eb159b88ac1ecaa5d5ad4fa4d80ddc8abc8362b78a13f5e6ce502eed50)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "MailmanagerRuleSet",
    "MailmanagerRuleSetConfig",
    "MailmanagerRuleSetRule",
    "MailmanagerRuleSetRuleAction",
    "MailmanagerRuleSetRuleActionAddHeader",
    "MailmanagerRuleSetRuleActionAddHeaderList",
    "MailmanagerRuleSetRuleActionAddHeaderOutputReference",
    "MailmanagerRuleSetRuleActionArchive",
    "MailmanagerRuleSetRuleActionArchiveList",
    "MailmanagerRuleSetRuleActionArchiveOutputReference",
    "MailmanagerRuleSetRuleActionBounce",
    "MailmanagerRuleSetRuleActionBounceList",
    "MailmanagerRuleSetRuleActionBounceOutputReference",
    "MailmanagerRuleSetRuleActionDeliverToMailbox",
    "MailmanagerRuleSetRuleActionDeliverToMailboxList",
    "MailmanagerRuleSetRuleActionDeliverToMailboxOutputReference",
    "MailmanagerRuleSetRuleActionDeliverToQBusiness",
    "MailmanagerRuleSetRuleActionDeliverToQBusinessList",
    "MailmanagerRuleSetRuleActionDeliverToQBusinessOutputReference",
    "MailmanagerRuleSetRuleActionDrop",
    "MailmanagerRuleSetRuleActionDropList",
    "MailmanagerRuleSetRuleActionDropOutputReference",
    "MailmanagerRuleSetRuleActionInvokeLambda",
    "MailmanagerRuleSetRuleActionInvokeLambdaList",
    "MailmanagerRuleSetRuleActionInvokeLambdaOutputReference",
    "MailmanagerRuleSetRuleActionList",
    "MailmanagerRuleSetRuleActionOutputReference",
    "MailmanagerRuleSetRuleActionPublishToSns",
    "MailmanagerRuleSetRuleActionPublishToSnsList",
    "MailmanagerRuleSetRuleActionPublishToSnsOutputReference",
    "MailmanagerRuleSetRuleActionRelay",
    "MailmanagerRuleSetRuleActionRelayList",
    "MailmanagerRuleSetRuleActionRelayOutputReference",
    "MailmanagerRuleSetRuleActionReplaceRecipient",
    "MailmanagerRuleSetRuleActionReplaceRecipientList",
    "MailmanagerRuleSetRuleActionReplaceRecipientOutputReference",
    "MailmanagerRuleSetRuleActionSend",
    "MailmanagerRuleSetRuleActionSendList",
    "MailmanagerRuleSetRuleActionSendOutputReference",
    "MailmanagerRuleSetRuleActionWriteToS3",
    "MailmanagerRuleSetRuleActionWriteToS3List",
    "MailmanagerRuleSetRuleActionWriteToS3OutputReference",
    "MailmanagerRuleSetRuleCondition",
    "MailmanagerRuleSetRuleConditionBooleanExpression",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisList",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysisOutputReference",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructList",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStructOutputReference",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateList",
    "MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleConditionBooleanExpressionList",
    "MailmanagerRuleSetRuleConditionBooleanExpressionOutputReference",
    "MailmanagerRuleSetRuleConditionDmarcExpression",
    "MailmanagerRuleSetRuleConditionDmarcExpressionList",
    "MailmanagerRuleSetRuleConditionDmarcExpressionOutputReference",
    "MailmanagerRuleSetRuleConditionIpExpression",
    "MailmanagerRuleSetRuleConditionIpExpressionEvaluate",
    "MailmanagerRuleSetRuleConditionIpExpressionEvaluateList",
    "MailmanagerRuleSetRuleConditionIpExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleConditionIpExpressionList",
    "MailmanagerRuleSetRuleConditionIpExpressionOutputReference",
    "MailmanagerRuleSetRuleConditionList",
    "MailmanagerRuleSetRuleConditionNumberExpression",
    "MailmanagerRuleSetRuleConditionNumberExpressionEvaluate",
    "MailmanagerRuleSetRuleConditionNumberExpressionEvaluateList",
    "MailmanagerRuleSetRuleConditionNumberExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleConditionNumberExpressionList",
    "MailmanagerRuleSetRuleConditionNumberExpressionOutputReference",
    "MailmanagerRuleSetRuleConditionOutputReference",
    "MailmanagerRuleSetRuleConditionStringExpression",
    "MailmanagerRuleSetRuleConditionStringExpressionEvaluate",
    "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis",
    "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisList",
    "MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysisOutputReference",
    "MailmanagerRuleSetRuleConditionStringExpressionEvaluateList",
    "MailmanagerRuleSetRuleConditionStringExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleConditionStringExpressionList",
    "MailmanagerRuleSetRuleConditionStringExpressionOutputReference",
    "MailmanagerRuleSetRuleConditionVerdictExpression",
    "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate",
    "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis",
    "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisList",
    "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysisOutputReference",
    "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateList",
    "MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleConditionVerdictExpressionList",
    "MailmanagerRuleSetRuleConditionVerdictExpressionOutputReference",
    "MailmanagerRuleSetRuleList",
    "MailmanagerRuleSetRuleOutputReference",
    "MailmanagerRuleSetRuleUnless",
    "MailmanagerRuleSetRuleUnlessBooleanExpression",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisList",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysisOutputReference",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructList",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStructOutputReference",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateList",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionList",
    "MailmanagerRuleSetRuleUnlessBooleanExpressionOutputReference",
    "MailmanagerRuleSetRuleUnlessDmarcExpression",
    "MailmanagerRuleSetRuleUnlessDmarcExpressionList",
    "MailmanagerRuleSetRuleUnlessDmarcExpressionOutputReference",
    "MailmanagerRuleSetRuleUnlessIpExpression",
    "MailmanagerRuleSetRuleUnlessIpExpressionEvaluate",
    "MailmanagerRuleSetRuleUnlessIpExpressionEvaluateList",
    "MailmanagerRuleSetRuleUnlessIpExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleUnlessIpExpressionList",
    "MailmanagerRuleSetRuleUnlessIpExpressionOutputReference",
    "MailmanagerRuleSetRuleUnlessList",
    "MailmanagerRuleSetRuleUnlessNumberExpression",
    "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate",
    "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateList",
    "MailmanagerRuleSetRuleUnlessNumberExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleUnlessNumberExpressionList",
    "MailmanagerRuleSetRuleUnlessNumberExpressionOutputReference",
    "MailmanagerRuleSetRuleUnlessOutputReference",
    "MailmanagerRuleSetRuleUnlessStringExpression",
    "MailmanagerRuleSetRuleUnlessStringExpressionEvaluate",
    "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis",
    "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisList",
    "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysisOutputReference",
    "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateList",
    "MailmanagerRuleSetRuleUnlessStringExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleUnlessStringExpressionList",
    "MailmanagerRuleSetRuleUnlessStringExpressionOutputReference",
    "MailmanagerRuleSetRuleUnlessVerdictExpression",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisList",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysisOutputReference",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateList",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateOutputReference",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionList",
    "MailmanagerRuleSetRuleUnlessVerdictExpressionOutputReference",
]

publication.publish()

def _typecheckingstub__b9df0abf7984413f5d63df1c6d1fe48160185a93fd684968e61bffbb6f9e9396(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    name: builtins.str,
    region: typing.Optional[builtins.str] = None,
    rule: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRule, typing.Dict[builtins.str, typing.Any]]]]] = None,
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

def _typecheckingstub__8c27dde902228b670f92544e85ba59bb7ac80cadde945c2434c0b29d50246c05(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__744f57827a955231f15a15a8eab5054ea699bcf27e976c245ada899bbae2ffd8(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRule, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1530ee9e1a3064252e41f415ef28a47e006f2c0b75f4316f038701ea6c288d09(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd76667ac421809fd07c7732c87655c82ac21598c7fc8050d6eb94818f71c6cf(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f0ed489666b5b74d62981a2abbfce2fccdef1a966a2e71cdfbd96480687cd674(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__20728adeaaa74e0f333ddcd76d9b5106ccb86f8ac7550ab0dfa68881df81d71d(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: builtins.str,
    region: typing.Optional[builtins.str] = None,
    rule: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRule, typing.Dict[builtins.str, typing.Any]]]]] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5a5984a91003aa2fc391cc617ae9f3166e68fb5491703ab4471c8aa43fd47b42(
    *,
    action: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleAction, typing.Dict[builtins.str, typing.Any]]]]] = None,
    condition: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleCondition, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: typing.Optional[builtins.str] = None,
    unless: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnless, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e6db7e1c0dd8103293d5f9b2d2f97e4d19b178701a0afa7049a242e15fe5826f(
    *,
    add_header: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionAddHeader, typing.Dict[builtins.str, typing.Any]]]]] = None,
    archive: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionArchive, typing.Dict[builtins.str, typing.Any]]]]] = None,
    bounce: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionBounce, typing.Dict[builtins.str, typing.Any]]]]] = None,
    deliver_to_mailbox: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionDeliverToMailbox, typing.Dict[builtins.str, typing.Any]]]]] = None,
    deliver_to_q_business: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionDeliverToQBusiness, typing.Dict[builtins.str, typing.Any]]]]] = None,
    drop: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionDrop, typing.Dict[builtins.str, typing.Any]]]]] = None,
    invoke_lambda: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionInvokeLambda, typing.Dict[builtins.str, typing.Any]]]]] = None,
    publish_to_sns: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionPublishToSns, typing.Dict[builtins.str, typing.Any]]]]] = None,
    relay: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionRelay, typing.Dict[builtins.str, typing.Any]]]]] = None,
    replace_recipient: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionReplaceRecipient, typing.Dict[builtins.str, typing.Any]]]]] = None,
    send: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionSend, typing.Dict[builtins.str, typing.Any]]]]] = None,
    write_to_s3: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionWriteToS3, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55cf51b1b8bd4d66c9d2494fa1d294d547507281a99e2ae1978c29872182955e(
    *,
    header_name: builtins.str,
    header_value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ed8b1e84cfa7fab50b702db336b9c08f6e3b23e89d475bade475a5e12d6fabf4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__735e84034dc9dd724ff0ed6cb03b705803807fe77bc7c03c379e920c65334ca2(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__44daf171dc4b02b6e20b8d380d2c25b0036b5d7abab3757933432648df978e65(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionAddHeader]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__530a9ac393b4188fca99cb9689b56b8c5c32670964a7d544ddb5f7ffcabdc4a9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__593f4a53e48d61956d96de9990d686c1b28e2f4d88a8707367551b4c77e77357(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7f89d80d5203a22d4dd92d0a6d9ca4feb30885ab6684981eeb5ffec1b1bb515e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__53ed3c8ef1337e1814b7b709daff7fb158bff0b502eef8ea38b0927597dabf4f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionAddHeader]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a4074d7e16bae93738ff032cd65a89dc073c8e1c853da1b73506652b917c6869(
    *,
    target_archive: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c45b4f810cbeaa9d35082bf6d9236758822d53f466d28fec2f3785759dc36aa9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b05d182a0fb9d1f026b7b9c3c18a09761097d400c66a0936e059cca96f70ffb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9b8b9534bca18437deab4db02b6a528055a2d5c266485e07a6b56fa663a68f45(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionArchive]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f39456835b8372454ba419f8bb939dd1b26a0724d5a255387b381d146efa59b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__46557f231c7c27d98542e977b9d2760fd342a51dd02674f861e0c51786caf4df(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__98675f24263fac9aa7a4f4d592f5cb9a7d63b1cb07077b021fea8b9b6a77072e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee1b9f98cc4699f6de117d994ffb61c8901fba3b2e179e71c973aca73f5bc29e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionArchive]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7dc79d39d2120557a50d9281fad1342f831c328e9c06d062544d5cba76cc9b64(
    *,
    diagnostic_message: builtins.str,
    role_arn: builtins.str,
    sender: builtins.str,
    smtp_reply_code: builtins.str,
    status_code: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
    message: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef8da10fd18e437692d2ee2d35432ce2444da74860a330de1145df9d3a888b1b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cdd81e38d0affa3efbafd3438fea7357d6cbfc05f70ef823243f525ed0ce304c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c798ba9f4a11d27af25cbb4ba1c5815f9ae09c600fcaf0b5b2f6b372bf6f8d1d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionBounce]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d2fec47a908c13e62b41c9b6fda3fc4aeb3abbbc4c01887062562407cd14afd0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__249627af6ea6b7e25e0fdb25fd98b48b06e66f823614ca99f066b9b07cd81b0d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fba713f6a58a33153fbae712b9e3b76a905801ce24fed2789ebf5b23378bebae(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d274a45e4f6b49e958a12f3beffe8ee354e8828a53227e58be91cc588a185c05(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__80c79264fce5165fec0f99eb3897c40ba3c7a306af8ecb6a39175239cf07744e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__298a1ded9e24f6b7d3ccc31eaf778009a17816b5eafeac3d6a18be5092ed222e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7a193f7547132e2ab03b8085983694a55b79beec47105b43a34afe4e6f8af2ff(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7af1d102e4375069f0e0bf6b2f0a19bbd6e0c8328819198359620a043ecdae5e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4414ded0eeca6f1eac00f1e8afe2be7eb8e003f92387cffe44bf810f09fb1722(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionBounce]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a7a1a841af99701d56988f13b3f4aefb3550f34ee526406dd3e942cf334e8c62(
    *,
    mailbox_arn: builtins.str,
    role_arn: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b15fcfbef900b4742d2bf3c69872e4ff848c5684eed65dfac1116c079453c575(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e652bbf119aae8876fa0b733722298511dd996cfab9bdfde5e2357a5beaf2836(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83c8400eb3808eb65322175488fdfef03f18ef7aa1038e67f6bc2b98133ab068(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionDeliverToMailbox]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__eb5fc35e18f3cd74f3bf0ec2426e70875912e66ceb84bf5986a7641ec9e9493c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a4828931a812c82d8edcbf87fae3a6343d6864ee8a1ac5f6a7f794dee26de71a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b4be492e373b57a68efa6c31684d670ec4d07538107d51c3c74f88088a31e36(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4ca0423a47f7dd9f57adabeb89bd38958f95a71bdfd8b0a715282d12203a2964(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ff7f03f8a145a47ababfb014671534b5f0fd77d6c9d5b6d075a7f9686025474(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionDeliverToMailbox]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__efd7f7d1149cc924b1bedd951494a368cfb7c172345fb32e80e76e2f3c1847ff(
    *,
    application_id: builtins.str,
    index_id: builtins.str,
    role_arn: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5ffcb0b823242640917860e15904a4fd7c5f72afa15421d42a50b2139eec55e8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ffb4df5efdacadeeba62c7687d3b376890bb579aed0b377eb28cbf1031b99cf2(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5a8fd80476d2ce037c28ed88b13c3d103d30c1103a888e5c850e8b3230803f5b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionDeliverToQBusiness]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__34789b45e66ce88015255a78d1cd43afdc392e6f1fafaeca06ec864af6f6e611(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cda172cb10a6781655f4b4ee387464860cdd81b373934e969d44d2bf2b4f01b5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e68b241678f889b54e25ba9d7d960a7b760e8764d29af5bb0aa893291e7ef7c4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ac6d9169b44e93784a09dd3a5d70b6ef6d7b89ae7b15f9dba93f814eb0d56380(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__519f0145c772b67df8d61a6833a56f86b655cd2556b693ae91d6cc25b068e25c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__152d740b20deb85fae5911ae7c26dd63912256e6f8698b9ae3f89a28f5074cff(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionDeliverToQBusiness]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5bf151a24856a0d42a94913e090ce38ce9f21c85182bd0bb2dd1e39677a6ee80(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c75c4e394315efb0dfec68118b33db955c2c6388f8e41684b90e9db4a663afeb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3371a9746f68b51c23b704c0743fcef183cdf326385a23071d4622350ac2ba20(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionDrop]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a2f6169c7ea9b2b228f7d7a70250379584eaec39f2761d17ab3f0d43baa252cd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef381ab411a08484a6ac12d9e7638b7e2012b104be60a1c8a9833060d29e8405(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionDrop]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a8201f0f8926966659a6db7b976f68a69efef5572181f6ae1e6c9784a448894d(
    *,
    function_arn: builtins.str,
    invocation_type: builtins.str,
    role_arn: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
    retry_time_minutes: typing.Optional[jsii.Number] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__52cc9b4894c44edba7ae14e3ca7d7a41b8b5f7f32514d9c65dab420fcbc4fcfd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__97b8c3154b67c998e8cc394014411183338d72ad27823a5c25f01076596c14ce(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6dd50ba68b7681daa04fdafe203cc9c3f7b5249c0ac74727ccc83af231ae9ffb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionInvokeLambda]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2f9395826a94e82c4a189ca331da32b91cdee6bc7d671a419db56f1f99f06eab(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c31816844bf0bf27bceb66e679bfe41daaad28b6fd87f6b59ab238762e8a47a3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__837a7bb54994a406a23addfbdfc51cc89e9aa523c34647459a53df532a2e7914(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d8ed25ba0e26ea74cd044b3aa580055d1a797933ca83791c6c3d9a262600c60(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__da55508f7885ee81967df940b97015b09ec434f16cd1b0f0ce077ad8b284fded(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__118d34cb1d90eff6ded92e0da3d7aff02a0d4aa17d77038576d5d80deb0dac12(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2276835a486815e23f719c3dfec632fa6f8f0ca4cfd4eeee7a817eb5d1e0788b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionInvokeLambda]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__894d0a1a22356867a6c38230540fb72b5f732f9048467181c805040ff5ab58b0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b2f69406a20d989033063015c20d95e95440f2b37bfd59d22b20aaf2f54c3fe0(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f565c4264eb9caafd5d614cca200933439e26c10721fe74119ca2fe8aa7788f8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleAction]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ca7a985e13b7cb2cf1c777b8c3f15198ac953465027433341c6db978d86f923a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ea9b7a7ead3c97939c66a1dd5b27bf02b8494ff5b9e6d3c95b6f44daea62b4af(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionAddHeader, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d6f325f176fe57d1e8c1243266726eadefaf1bf411ea8473491b33f506742e6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionArchive, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4caae3e8f9a979daba78f58eaa4a77204f36dee73a7e052880901183c203e6c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionBounce, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa6ee1212660ed8ddfb8aa859e2d72c535c836a69817de23c8c8b75c85345d80(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionDeliverToMailbox, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3070c9cd15e79f24efc5ab272a24088427a619e4d4ea1015a80f96ca813b17b9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionDeliverToQBusiness, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__10fb15638e65202f7db5fd684ed9ca3d525b8a02723ffd39d37dd2bf618576c9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionDrop, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3180791e1282880716de76bc8f64d02c388eb48b4461d0925d0decbb07ab33ba(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionInvokeLambda, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__381fc242762f0f37dce46e934377cd412dd5db01cffbb0ffe1f07e4e8d77294c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionPublishToSns, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79287b46a924769a5354b5be3d82e35ba3ab85d992814d7ef3a8176cc173544f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionRelay, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3daaed8222806b350449435148638acf08823d5c148cd0a1070ddb31153e7ac8(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionReplaceRecipient, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02ac7941c75d9d2d908ca5721579634b2492ee39a2397678299d90acfe7cb92a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionSend, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__72baf62184f4c322e6035912300194d925d7eb49dce488140272f9181d398f6c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleActionWriteToS3, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6798c22e32afd41cc3c2e327a1474244e1c3253526385edece812fd057dc7683(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleAction]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__16ed4e20951522dacdb2525b95496ab8f40417334ca09c2e1d73d17336eec82d(
    *,
    role_arn: builtins.str,
    topic_arn: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
    encoding: typing.Optional[builtins.str] = None,
    payload_type: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee7a71744fa813a66eeee08bdd224a1eb4b9446152d30b0a01e8543d73ce995f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__debc05fe60afa7c11ac95d2318b3319417a66c01aa7c6bc7a7f109c3abac522f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c0ede3bf10c1afab1fa8a0a288c7bdc1d283e21f3b74623570e525a74b58fef1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionPublishToSns]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__198331cd5681942772241febd170bbf745a60bbd17f464dc87575a84c591b4bb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b5cda0ab6a690ca385415cd3209fd06b4b56c980e77eb84f7932ef065f83db77(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0d82eb0b1db64114da27d0986e8f83fc1be7ab49bbd5fed8586b1318cbea2580(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ec24d3e06b871b9e0ab82597e0a1077fcf1db94db64e69e58eac874b937b8a48(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__71d0814246203e5ee77c6d0d2ce90a01641488bf046c2c6647f51245ab4d03d3(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__388730429c6af611671e4fc98d9123d9b3907c9db06da1d52f952ae4b4c793c7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd1c0fc5bbd89b7584fb64ceee972b5dfba575ae59fc8138b7f41b293eb3fc89(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionPublishToSns]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fed64ab1120ab76daeb664468469782bf4f6d200994cb302159ceb02557458c1(
    *,
    relay: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
    mail_from: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2e9ee76108853b01988d1f21e9365529beccf43ee76dcabe06fd8c916f230f44(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__74d39c40410f53e0ae135bfb970078ef571b0c56303186ae6b5e04f1a1ede8f0(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d531d801a734cc2c58c61841e35f64820bab9931f2bdb41cc2fa6061ffe26404(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionRelay]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5e002df2fe0611d77d83cf2624106f11a81b5aae1026f8dabb2485bc22cda0b9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__24eacac54b8c3c50fff7316e6d1159d23ddc08ec797b73f8013106cca876cd7a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0e4702a824d42d492149e92cc5bb237d658973a88d59f0fe8e6ab42a7bdf3af1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8f6327d1b14921c2a5ce998e60c79f6b4e39b847887938b5a0cacfab82f2f7d6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3117214ca4e528beb74b9a84bd07f11f7aa17f4d38d0d096c27ffd9f75ce34bd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionRelay]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4d42cb128bf4adfdee17c72d86e9c869e7643f6c67ed2adaf0077083cd8ff6a5(
    *,
    replace_with: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f8a21e4beb15b49072823870ca2df9293d90da71c789e643934aecb49da8ec6b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd6d86c6cf0c0a8979ceb7225426b56392724f4ef3dc1c058404c1de32c44eac(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd1bcfab623eacf0ca0fc50da38953301dcc489fe7a7f43327926af69454dee2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionReplaceRecipient]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56bea356844817896ef916b7f31ca1add324d30f8ddd1bfbea98f5f48dcfa075(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd23984752cc4673cfa8ef55b13b7c6f009400aaa69a5e99164424249338a78b(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a61e52a28dce0c2ddae1472fce7986194e6043daa74b61ab704ba660108eebec(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionReplaceRecipient]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a551c47442c0e992728952faa0215c15fd9c420c07e2f13392ce31c0ad25e366(
    *,
    role_arn: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__adcb2d44e9424aa475c80a97291b55e6c4bd18cc2fec065b9aaefa0d1ff54359(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1bc2e81e247c41a553efd3c8e61974d4659ced66341e35ae67ab63cbf8464cf2(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4e0fa1d6ee9b55efa3051a1a8ecf9eb210c607e4364794ba9f1eafc3125b484b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionSend]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__78d9492dff2fa01e84e7b814428ab75821ca6aeb5099ec158f5659bc7b52f212(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__49a846f12faaf85501f8e0ee05d13cbfa6caa888b0033bb8deaca8446f16fb46(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__349a4cbfc392cf0cdf7bcf8c73fb70c0c1b46a1e1b0df7636d2e2c227dae3ae0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb1c920a564457f1085101d6293b91e6a218622bb8f26fb6b5aac16eca6634e0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionSend]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__360fcaeae505dac673a2dc849195a3d8acce0fa2e91e89233325ec89f0ecc356(
    *,
    role_arn: builtins.str,
    s3_bucket: builtins.str,
    action_failure_policy: typing.Optional[builtins.str] = None,
    s3_prefix: typing.Optional[builtins.str] = None,
    s3_sse_kms_key_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__50a5e2540c8346370d231314fc3fc0cac1cb3ec559f60a58c1d9357da8f208aa(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__03e242c2c27316c5861040aa3d974374fe68a5725d9892bbdf00c219d06221c8(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c709e139e28a2b089737db1664543142b1b153be0bb9a12a65d872dca4ce3a4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleActionWriteToS3]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0bc4779b5f22bbea05bf8ee53e8783ec561f177987cefd8cbb34b9a50af3a9ca(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14fd98864393222c3594d026700f1a2b110e3726840bf6782ae7806ca9f3a253(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__84966f56ad28a0ac9fdd79005efd8262a2be886fddbd0e1e846f46d6b16a656c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4861d07ee22c909951b7987a3373d08b169519b1c8fe512dcc06a7e8d2762d90(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b052e878bc1bdd280ee2dbbd9cdfccfe045b652736a192dbfe2dcaaefb7f1bea(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__504792ce70babfdda072c05fd640a968e87f1eeecf6d0d8fc7c668b052e78ec5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aceca8f67427bfcf48199be99ab321bb1432a116007ce05a4d42143a3e12b4fc(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleActionWriteToS3]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11828be71f199548dbe624182060e1ea18bf728eaf29d190b22c119d5a222910(
    *,
    boolean_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    dmarc_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionDmarcExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ip_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionIpExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    number_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionNumberExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    string_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionStringExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    verdict_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionVerdictExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fc231388a89350b676278b798a4c94e887e22c3aaf87f8cf403377d365b01f7d(
    *,
    operator: builtins.str,
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__73503fda5199879a5053026cc5d9b4b1f11a47f2176e7f147ea1fc5b90cda4d7(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    attribute: typing.Optional[builtins.str] = None,
    is_in_address_list: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f8a14efac2da51ed1a8abff56665e0785bb325c4d2711ad7ab8fccd1c1caa262(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6319dd3f7f967edbfb3edbeb6636274dd48fd2d446816c178cc2e0a722462192(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7d7cbd4a4fc23deaf52d32f61058d4beb570b6c691272501bc5f9bbe0af32105(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b0bcc4b69ce31e9208dfa491c5baa4e0fddad3b9fe7e8bf3eed830a0965f112(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4831111cca5edb496060c78953f5b698ceed5ec7278cd2ebd1f32652240706c1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8dd6ecabf9a76bb2166d412d02d55e7338d1ef648c64eae9f968a24e13fef149(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b4f5149921280bc46eec9287bbad1abdf1203bb4b73ebb9a0ef1e47bd62f4e9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__10b361368d542d973999b514e6df2dafa36bb958555010b2251ccd62c8cdfbbb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f9ad4eb02f90c28d7c143e615f091b52615a49afb3ae1aea92771fe09ed6e64c(
    *,
    address_lists: typing.Sequence[builtins.str],
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f91e9ddefd5e2d9d28c7955ec4e53d0589da1b9397959f492a79e4132744bb1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9a13b55bcb7af4babc0edc8fc3cea4d68b679b2f0881e0f63381bc4d6940f088(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55ef93180d2ed5aa7999661990e5ebc54db621c0b288cf18c68dccdf91b026ea(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__464e2e5abcb2dc447273cd972639c753a74a6fbd24f76d57972ff1e4353c8dd8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f4448178c069f9bbfc8b28c45957ea2266caf167fd816f7469c2264b63598604(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__291794a14e226936e9b70b0997825975625400f1a2dc3dad633385ef5299b237(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0980e5f40a9ff9e3e07f8075d42ed00d508ffbd86cf2e14c0aca16ee4964bbf2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d4370fa1fdba048e6e153993e9d16c070234d8b37e5f7089fc7203e7ceb7771(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__92359f50a21de572c173424e9b15786fe2e86520001f313caf5398173d721a36(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__39b61ef8b3982638d22ed59f83b3d768cbbeee7db13e708708393a4f0ac8aa08(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ba5a2f506d441ecb90ed11f86efb15b03eee84a64d9e74f22cfab2c1f933496(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef15687f45478e1929caf5341b1c8ea3f80915183109989bb32e13ec60b12044(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56eea95147884370d045f6f576cbb59a9e60b9fa501b3b52e6b81918f62d5c92(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluateIsInAddressListStruct, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f649de6be4d8f28ff428bf6773553d7a44319f45b92aa413c420ff7f3f8a1cb7(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__207ebee2f83d75fdb544bd496d2e498ad5fdf6533b63b961610feefdb9df2ce3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__adbcfb5ae22325899137ebdd7f74dd11b70756bee4d7301635ea688201f1f104(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ca4ab767a6812ca798f6ffc44d7bf8af0cf2b3f1807649613e4ead040bbe694(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2434a751547e9e37cb1efefbbfa0d34abc59962eb4afec011cbaa1b8a79b458(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionBooleanExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55ab21efb1f2acef4bb61d8157f1be8215f22d4283aac3e4eddc355adbfbe949(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__48fe1246722b5ea8b68e75f1bbd0921cc98702cb88ff01226fada159a2a1fee6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2c74e4377bbc2ab25d900e64f6ac0e91b0ced7928735a5d1769b3da43d4d6685(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__43d9023e584ec64ae3a69baabee2e90d326e8a9ff943f7af1c6119dc29baa732(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionBooleanExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__03621a590416d636af32ab707ac4dfd477a4da727faa77bb779ed68551a42c0f(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79432700cd0c961256a05f4bec47ff56b55d48b912535f9c7b0554ba3dbbc1fc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab694da65ec97d88eac9ac6589f7195a4e9efa7a9f307be8062ad6897171f8a5(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a8f41c2bae5a206d0334e3f07c8476c149fa73b23a61e13815f73905ae9c3ed6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionDmarcExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0a2740a3802cedeb8883528da319d1b01aa6d53ef54c4cfc6533765f2d04aea6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__42640f6fd6699d28d8c8a081202ce2a06d729fda1d4316f3f8ce5e53712b00bc(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e4e4724b2f3695e155545157f85b9e32b91f8024dacea37f9af1ba269cc14112(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b75e794e745a9e56e9972ba54171b83bb4efc82dfad79c2a75486bea287f636(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionDmarcExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__34d4ccd226b2e4109ddfc5e40647a0a4270023bd002136f76f1e78dc0705c503(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionIpExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__de8af9e1824be9438d25fe585e025aec4fa39c296bfc94e3568ac06c37533d33(
    *,
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7e989cd1883079b1c18b4036c8ce1ae863989c370f26cff9a389606c13d849dc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a625b64755f0b87b88e7c18722b0e3b7fa1dc86ec0dc9cdae145ae116af32d9c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f57d30e077f3bc331ed9e49b79f136c4be33d8d32bd1001b94df5d1d0a5b6b2b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionIpExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7d9a0f9203f42e4d6348e3629c70d1fe9574e6def98dc803d3dffa6409a4f509(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ba9808b74875fa89dec08a975717542c0ccb9e110b7341bafa72b0037fce012c(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d742f8de7391adcb5cd5a2580aa1969bdd386813b5c6bca035716eda3a1575b7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionIpExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd3e18c8d689cde6de5d2148695850f6e0c412e63272e6ed1b30bce1b4ead799(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f45e5ad679879e0ecaa264f2bd319a72a6fa61bc503012d5aced95051c03f5f7(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a1bf375d1feab87cc76e9dbf5ff19b2ceecb2564c28e42b12071bd80685b13a7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionIpExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__05d310f5f42a5c2816a17e87388c9544fc3bef53d21055c6497cefd7790de76a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__90af0b57b903c902bb61db35ca112a67e4fbd8ac3df6c6ef740cd7dbf56f8c24(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionIpExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9fd0547d0765894843091841d0d9a5c91a37c0012b2d29d9e6f8ba7d7070a627(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__05ba4f0dfb2c8179139c7cb8d4af81c5b97eaf9ef6a609ca5f49c9df410085de(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f6508b273c2addf8f6bb6648f2b2e6453ed76ba55eb2e8e21ee204e1c531fbe(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionIpExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f845ebd6e571d821f382f262d79a18bb4e2c546ebd92ef3f831aec26796e3e9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7aef7ef4c77a5412f4397bd8fdfdf11978549e7dbe82a9aff46df2eef8cb45b6(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7d9e369bdde3609a01a633bb7a2f8920092c19b631bff5b5642c2cd9e85c287a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleCondition]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02456a00d580e590fca657c052f9d91dd6e9984e7404e5cb25b08049fba700d1(
    *,
    operator: builtins.str,
    value: jsii.Number,
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionNumberExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d14419f8754c85eef5dff5fcc5872179b65fdb5f7d39c0aa6bcb2b6408390138(
    *,
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3ac680dee22e890bbc3eb51df25952805f723fb52c68ec019138913657e945d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd241c9639b2c8374aaca6ad1805acad16c099ed1021c36565b30f28da9888be(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__360dcbe7656c003d5f21f22d1ef7f629b6a1b3d2d2259b667ee12b8c87d3e813(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionNumberExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__955a99b272b282453c987b993d7eb41d316c769e37e697c17bf1e27bc16fec4c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8cedd99d247f26dafc1f89bafc1438716509e7d615a0c57e6742e63b492d22f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1a5a5a6da137291576068ca714bf0d9085893aaa38737942b737802dd8c6f441(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionNumberExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__439563cd1bb91b60dbe91ab1246e15188a3f2f89be0bda38adaf54ff4457a7b6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3fcfcf77267019b4df280c37170ec8af1b3b5bf207c110246c2fec514776c08(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__195874549f331463b63d7c60fc1837f7414da32555647a7eee928b05eecabd86(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionNumberExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__24d1090ceaba8030d25ac8289fc2c2f7b3ed6cc43b839b65d949931ebab5017e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f90bc4523d6116ebe9218cb0cffc5b58911d3327889299e61985a57a92084612(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionNumberExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d3f4f305bdc402214aa6ea8b5f8ff7023c45abc19748d59055b117b2e3987f22(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc930e3aadac706646a6412fc7fa9371712bf350e8da1929ae13bf93cf53aac5(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__471ffab84512f48a666d1796e63548f4a84ce35189573a9bc49d8ff4ae78902c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionNumberExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__60a1f0605e10ec7fdc50dc92a52216867cfb1a5a29519adff6241fc82945790c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f5bfa8e606d263806077a74603abd5fa952b0b60ff7420b96854bcb6a1fba5f2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionBooleanExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2547f50350e52918beafdf365e5dc9766d75511f90c3763ce864bc8b4380405(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionDmarcExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__139d36b5456cd9df603364661831959a068d4a1bbe1c4fbeab84a4c0364c0f56(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionIpExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0801c61c48b8b63d0c707c9ac3828fccf7e2370efd99192cf032510920979afb(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionNumberExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d7147d22c39d6c582bd6d7c941ca09ec75309f5de520ba37a1023919b1160308(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionStringExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__33bcf00df0c706e70b5e90f9fd9c0a9536cd0d96efe1deee4065780e44e182b9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionVerdictExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9367fbda8398e4656d261d32e1c36cc9ffa0df234ec3b4e7a74eed1a74c018c0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleCondition]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0770875deb546badc1639ad489491b1c1462461720440549fa98240f9261d5b3(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionStringExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__39a78e1c9946ae7dcbb63bcffe2e12efe0b9a90de97c9297e7c615a15e714d69(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    attribute: typing.Optional[builtins.str] = None,
    client_certificate_attribute: typing.Optional[builtins.str] = None,
    mime_header_attribute: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6908bff72330f5b114d4889a88e20677f6f834058932bb242d084aa92cbbb0c7(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__78e1d0d36906fa0baf655437b73dab4e3946b432b34af354e5f3cebd317307eb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bb68c43a9cb7fd45e20bdcc6217ec825102671da2cecae56762759a973597e1e(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ec267d435b38f463ae923145a84b0440d38dda63d8e18eb335d0eeba6f05cf58(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b0c18c084bc71f8d464da537b7abc169c73cccd8c7a51f4fb7fe33233341843b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a58bc23de76805269cb1ed93e18d419be38a98fd4905bf6db08a2d5c8d6e442(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2bfa97f5475bc9bf3ece22352317002c24a4ca750c3845167edd54845de3eaf4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f4acd3a990f161011d7631679f2518ad92564585b74de3f35019e1bf3bdd171c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11753250b92456c871490bc4f541386a1e1db75b9bbe56040920f8aabf8e7a7f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__13a3c0b4e9a2af4fa03a3c79a9fbc8d87811984421522999dd23aeafb6708e84(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0d9369ca5ea05e18b4a749390caf3b05c5ef66cd4193b4c9c1d07594ac72367e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionStringExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3e843bd010854b33c6a33376086af3137f0661583e772fdaccd8e86203e9192(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c42e4fa052e8a8ec24b0e485e5526a3884f410583a76bf10fc99d7a22011bf4b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionStringExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8a598d7828d9c01af4282ca37eefce385e07dbd3c22b5de90e8e1cbb30b1a255(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7a891d04947b9726ffaccc64522065be598fed4dfcbe40d0b3a501666ab0746e(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__559a22057ad56e58db7a60b7b039bfc8b9ac9e9cfa77f7a3a1d77bd9b5fbce91(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c6eea9926bb488297d7d76cf5402c5dbe6cc2fdcbac7a1b4678bbd80e8496c1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionStringExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c3dc273f8d03892ca34dbd3d76e94b5c28714fab84655562d7a1c813b8aa503(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__429be218c0c896a153246fbd0fd0b6eed61fa19897fe99619992e4b98f4a8764(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7e3cebac592293ff90bc31428164941a2329f33cad38fd8ca72050d6ab40a5b1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionStringExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8a89d6be59e1e8c1eabc2aab3423d73464799988663681d19c8e7d39a7cb004(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c154dcba05d4d3072207946f68a97283e561419c8cc441a8178be9e638a68b34(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionStringExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__61864853a03f28137ce55925919099932b17bbb69d79044db915af8296e63889(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__feaed2b1fede094ef9c8dcf3fdaffa1827bc13d50eead9cbe5382d360b95b018(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a04b3947919884fc9775c855f83002d50a9d159f46cabe6bd8ff0dc9e06cf12f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionStringExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dec482c447b8b2960177b722487efe315996a7ff3bf7d40c04396b2f3c800bf5(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1b9cb5514796fdf8bafb0b198212a40c8c2733e575ed5fe000788b80025e96d(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    attribute: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d037bb96a38d780e81336769f6e38fbb1cd6c8567de6ce3e9a439f2eb376d0b9(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__677816db75b893669c547b9fcdebbb8a6ea60de30f3deb5af09c594f2261fbf1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e6c7fdbe48b787a914c0fa714782afa728563b48e4870ff1b43797676e23eb52(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c68d53dfeca25c2761e06051caba763bd9ecc2e536f616339ba623c8e215628b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b37c5273385f1af49db68fc3efc347e28000349437c083c4a7bf3c01f40a71cc(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__29c9cf75704c566b36f16276a684efd03a663e070bdd990e5aca7bd87ac79f29(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3638d51e9c366123de6ba17769a620611b7c3ba200f499d352a2a5ea42b452f8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f53ddf75c517c05f5a8584efaae99326ec03db45c5c6f595193368e00f5c16c5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4441384257ba15fdc1db38531dd7e17e30d473fdbb0935717bf77c93e711207d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3966e3f6f1a8b7e2b6bcbaa1c0964770b0797fe8d3c27efce50e525e49baef69(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f31f38197a690ee490e289cd885d50cb7f49a7eff4e28e17805ae6dac3d956f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a39f697814014a00a258867a20ad26274e7a6c038a5f13690368bbe63a6a6b6a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc6cdc3fcd10de6c8eaaf2d909134526d81855be88bcae1f7e9d4b16ab67b6a9(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionVerdictExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3e7d650480450f0b6aa4a5628a7640eefd6d8240b32d4dcf97e2602fa1a6e4d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e55f3588e3fe19910dd513561e6c2ecba56b12a5289c3ad234a8cb32f23589d2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3fd47e2592afa9fcd3f94b05b9c5038e40834b8b8db47aef3ce214e274e1cea4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cad37a50eb4e62f7b4c7d472134237ddcaa5092215b13b0ecdd957ea202984eb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e315a068c1dce73a8308c101efd4f729b13a3851cc1d9f75bf638e15016c6822(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleConditionVerdictExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9174c69f69acdde302572432324ec1a4ff2e98c5903a778a9035ffb2acc89b0c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__be7f9a49549fa91e876d85be6a67db3c47758ca1b486c92ea88787d6b816f421(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleConditionVerdictExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f76bb8ae8c4de8ace1166988d5fe9022bdd8033e06035c91607270b2b7276e51(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e21fa51f98ff6dbdf2eeed296091458b49929b64021935a3ed46f04e0f9b52f7(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7cc7370a0e8a8886f8f5c08556da2b038da50a77cdd20e818d1c509e71cb5e10(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleConditionVerdictExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1af2b1d274231fda04ef0dcad292a9a84fe1d262ad7f16bd07d62bbc54cc22ff(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__19fb5c2cb7628e002f079d0729e072fc46560407a42e9ca1b8d884001657f23c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f4754b135fc93639feea06a8940478ba8a25f96ef1fc4ba842eb71ef5138af15(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRule]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__592d8fb688646f93b7f95912bd0f8cc13d1bf385ee9f72f6ffd80fa41a3f04b9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__acdf796c6bc45bcaa98373dfa115d310fa0deaf481052caeff68c81b02ba17d7(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleAction, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__420bdbc5e192c2c442bc3aab4ed0c5a2fa3dd71fc854591af17d5314a44dc04d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleCondition, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__176f5091f9bb11a710f916f8aee0fd92a59f0b2f6e88ee8b3e8f943e08335b66(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnless, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d8bd35e93cd4693f4cfdb2caac365a053fa4ebd943ac2081ca725aeced894a17(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e38e1097c0019629f87adc43dd5b915575fd655d52e60ba9de0dada9e5d65b6a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRule]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b56d28b677637bda10c193aee1a9365efba124658e172ac195069fe8a441740(
    *,
    boolean_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    dmarc_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessDmarcExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ip_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessIpExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    number_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessNumberExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    string_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessStringExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
    verdict_expression: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessVerdictExpression, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8f1dcab6f32c577e48a260e33fef4f717b668a87ad72490fc6772ac8a56bab81(
    *,
    operator: builtins.str,
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5c68583ef15142119d25169bb38e8c7cfa984abbffde80e6f7c4c322311af235(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    attribute: typing.Optional[builtins.str] = None,
    is_in_address_list: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab5e9961a4518fb03dbe1be6aa852574f631f909caad36e13f1d6df5ad5cd20e(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c82245b04d6127585c28b7039a51843163eb0d4b4890b512b72c423604db752(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__39de1ffee7dba04c6d160d4c316464c57325e57a4cee507c82ee8db8895d0d27(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2973411e8f8a9accd9accd515ea514338a32248e1ccf3c75f6fa9b1f356bbd4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4a34207c3b34d152bf028dc59cc067c79c3981084970614d908d2b253f04747c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fff243f45f572d695a5ccfc81e3d2fdd9de3e9eb59cb629874e2e43e9a485f44(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7303429ffe915fa8447efc985db92f581a5c74e3388f1cfc0e0d970f2f784617(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fab64b9e0d54d6e30ff2e2f9285af6580676ecc1396e0aa9fe64332bcdcf0692(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__89935c9caa9cb884bfaf509cd397cf57bb89662ab4e24724b22770bf610aaa4d(
    *,
    address_lists: typing.Sequence[builtins.str],
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1ee4f98073d33ac51920601ea4d0d5ea4fe2687a475ffe58305c0ddd1ba50c62(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0fd891462b688a14d915349bc4a0caa948cfc13c8cb7f77048fd38f2ea376a35(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f491972b261aab1fb51d582826f6bde9067abe5fe8b35ff199528c9790b42a63(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__192d17e78702e3cb5da5d629e1b849bc48c41437f92da0b296b022ef45c7738b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79000ae7d33a55b9403b14169ef3eb47f667b7c771a8939ed01b74234f044e28(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00c371f4fc50d3b1c7e01ded668185024a7a3797ea422e4ca8e2d13326891407(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__823e5c4daea47cd1b9b9174a82876bb0889bd2d36d45897d385c0925137b40b1(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cfe9fc5bfa3b39b7caa91d0b8bf8fb93f88a0ee43142ce9952a2b5b72789a72e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0a4f93a4ee1726fe1d848037fae5b02da3d3ec54d7379a29926046d072f53bdb(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17b8d63fb5548837359b7542cbe3ee8773d78c1a142f24601d015ba6401ecef8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6e2c9e24b24a81f5856877ebed49cf7cafc67250e282f7d52982e1071d2c1cd1(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f056c93a32584e89e47bdf9877f1cea139b0f9c72fb96eec97a882e2eacdccd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__74d5063ee5e40da510300be42d8e9ee542f9bc21c314d6aad72157faa10766df(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluateIsInAddressListStruct, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__40089674a28bded1b8252515273ba9e307cbdb4a475690ab556668a5f94089fd(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__19ac90a1e2ffdaed930bdb315920ac3f7d8131f8f41c1bf52265ce40b13572c5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a9592af0a7c079dd5b54f1873cf3972777356ab09b2525908abbea003aff75a9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6c6ecc091fd95bea594152838f8ea01aeb629546230f2d84f641855b82ef85ab(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d3979ec05666ad423859058608362adba6b451142d47169e089ce8f835e0a21c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessBooleanExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ea52a872a0360b641ffcfabdbd19a5c16fea35f335747a847c128e5938bb1ebb(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__38a35507c284b0d807cae117c77062b6b507002dcc731ab8448a4eefbe5bc8fa(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__03fc5c452e9bab47e38e011f7d4197d4ab8e2720b81cad01aa5e2fd4f0f38216(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__463a23207f227d2e9e79537cbdcde3e9bd5a7ca8bb080a9be6f84d677fd7baba(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessBooleanExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1384f3fca7b039e82f7c1df2c15375ab8bea8b3a57a9349a1563bd80a8b60bb0(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cfa0b02de19df1c37fed2df6274ec7187cb503a20c7d80b0d732fa826c027e46(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b113a8e8325dc129a2e3051b489c84f5fa8b6ce14467909dd023fc8dcc4fe17c(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd32be888326ba23b733bf8d415ef5783fff9fe858e9d0baa8a851563894a7dc(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessDmarcExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0e7d3c007722fee11b71faa35dd6a14394b24d0e1aefeb8f71a4f0db9e67b52f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__75cc58a4fdf710a6c3670bfccf78821f4e23b09b5f489a5df0dfdeb92bf07065(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b667e23d3604e51bd29ff5a0808ef156f129e5689ea9ffb6c8b17f0b02666861(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__adf0adc2fab9b33c9626e6c3dcffde7aaac378b87fc83b19ddb28d2e3ccf20fc(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessDmarcExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0019912348a9ed7f2bd4007f1541a38499c74a3698f2b1af8b4872336f6ac4ff(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessIpExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7fd610c966dcf49288322fb19b0789e56aefb624ee6bf82a3656131fd2b01abf(
    *,
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__96cb331df4214879cbbba534925c77a821a6b01b5c2713a7c9b5d9eb65c735ea(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b6307edc0d98dc60ee060345129db2ca68ce7a5e374dbd16888cd3cd89f842a1(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3aff236d8b769da3f5c3caccfb2af164af8011141a39f058f7b5c527c8c9dff5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessIpExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f13ab4f7ad31d7db2c4aa2b560bed48e84c4148cf6438b5504a7616ab46fc219(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1df611e527de20bcaf8523f3b0fd1713db9164d89f02770e7ccad6497d2de368(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c6e3928d4ae727027eadf0a74470ce1c348cf5786bec86845bcd94143ce6315(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessIpExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ee18096deef2409ea7adb68c0e2ec3694eba0dc5dacc040360f1ea4ebd3c8e33(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e8b80da9077e7c10cddf1a05a2a38b08f5b48e3817a551ddd477a2628a24c68e(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__41177737129756684570f5811b74ac9b5bdaab160f27c1715caf5688e39feca5(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessIpExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c525cf84b476f38805c7205b55eee9beeb14c15e243c7162d192b6b94329c4b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dc9ada83625d1a204a5f4187f54d09f41b683238abe88e3b877ef83f54ec7c82(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessIpExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__20f684583ff4c6c77add6749f7cbda90a0e7018abfc90dcfaa1c31ca75eb2465(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0cc057e8c45555238714962ed0c0911cc9315db50c8bffec6ca7511b3ef7c441(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a8645ca758caa025937c696458e1ad36fbc8b374df79794c7b98ebbcd2fd6578(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessIpExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cbb33712896c1c7ebce5865c6de01a7ad371f107156fa61892a97214456c05f5(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c721cbe7c8f593a04ebcc9e64ffd7241b19fe086c3f85fdde1cdeeea2d56446f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b27fbdfc79103810f59e13f162df3c69ffad1dcd355fa8b47449b38a84ffc4a3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnless]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e52ef66513be5e059b1639003ce26658efc4ab02d85020e96d44a04c8bf62ec4(
    *,
    operator: builtins.str,
    value: jsii.Number,
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d2d738df225376f4d3b7eba62aa3a7ca509d0025d7235c2ff5b80562313d3e3(
    *,
    attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8b8c896fcf17c1f09915e7c6449e1cd513af6d792866b6abc9270d3eb5fc0b7b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d7762d2cabf079144a36e6bd4e9bf2affe74043ac853b7d9840fe5c0e0d40b0a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__21dbf2868758c2e13de60c5421f6712b31b2a0fc7b2818a3f38a279816af8f2e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d012f44dd8f2f7df6088cb659217b13736f7d10a9a99d755b2b73086f1dc0e86(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7aff0598cee7a6b882916cf99a3a7f9f3161913056c04931bef5c44d17585e70(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__85c5bda03601caa38010ff25cecfa5a6df3ec1cd0b9c97e43dabe71ae3b9029c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14d505e7b5ef761a049e1fdc8f0e978d53b809769c5bec18b98a5694e687e940(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__16a58faeaa2dbb56f5388d9545ccc9fcb44dbfe0c719c1c10bda93f40f854a7f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__10bf023472f1c2cd309f56c8d3eb092fe9c484543700c7f6ff4c573b0e05cb00(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessNumberExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__77012f0c412c8d4d123d588c0ed1ffdee28530ff19cdcc743ae778616d69b78a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c7be0ca875cfac8b08ec83fc2a417c225c4d5aaf49f4966adb31256d782e986e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessNumberExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb1285f933c8ebc7ff53173070aa756cda11ee647d4abab920aeffd4fa2a9344(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d29bb3747170450c7072d00da515034c25e41c41492af8387a66e483c6bba949(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1debc655499ae140f35e0a25a88f575b9d097ac6a6606ee5b7e7a5101197973f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessNumberExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b3010bb334dca64e9f390030421ac9f873c536a3db2c7bc6ff16a0ad7e29d20(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dabb449ecef4dd9dad32a056ba6125e445ba020984fedbe87f3cd4bc0beae004(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessBooleanExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f62bede1d0f9053b73eb4d742e3a9d8b5d0ba3ee687d3e759d2a530552f23b8f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessDmarcExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c49db6ac482d873ec375cf648eed4807040ae6c3c16f01f83b561bd003702754(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessIpExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__da518956cf4da46ccc900cc419a0ba6a5bba50f1a2e15285e99b785314632010(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessNumberExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4b21ddb7e85ce383f41af68ef61f68b05b644806ba13267efe29da48c846bbad(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessStringExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d38d09de9390c0af61cffa2edd6e21461b963948fbccc9861fae4ef5c2311cd2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessVerdictExpression, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0b90465033784bdfacc5ba6fde36f362875f964da38b0ad2611f66733fae3359(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnless]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3f89ee79e2687e9ba9288a110d14552369615a4dce892b7c68e7798db2071fe(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessStringExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d62019d52eeb71231a9cbe40b294843a4e2d3e6d73466ff322f40b80b475cdf0(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    attribute: typing.Optional[builtins.str] = None,
    client_certificate_attribute: typing.Optional[builtins.str] = None,
    mime_header_attribute: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4d0ccf28b3517c5cf0db1d7e979b96e81750292ebeb72fc5e5256a993bd44f0b(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93f5b723ad2adab39f9381295d8b7ddd62edbb7a7321a67ebc345da32be441ac(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9702afc94b45817f1ad314da8e45f3e4dcfc7f6e4a7cd02af6db13e350c64cee(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c2b58b27962c986ea971e4176989285f5d6c73cb460e6988abe8fa345be13f42(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c295c2830cea110ec9e7926ab12cc287c9b94efc96ea2026313d273b96ba0f8e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__afbb19797f5a529727ad007ee9294bc883aded10a7b83f7cac1e5d3890691dcd(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fefbae88a10722d4fe3f6bb500b441410a8ff5c36c096da181df3b056c39ceb8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cda1824ea7732fb5fd875761b4faa1a4890e4f43d96f91290cb9e4f47473a87a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a7c6c95bb2b27e952441973b897eadb9696b8305985bdf4c8e98e3c715e417a3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1395dfda40ccaf69a87f727996f96e50359cd0281161078632c04c0780f8695(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a34966de2dbb85f6129816c5dead16986684eb2cd896420a8a30d9ab2a1aac2a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessStringExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__14b2e9eb326b389e9efaf805a377211e9d00eed3cdbc1e4ad2171287ffcce8ec(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e08b700075dcecc9af0873ceca2799931e4f422e2ff619175f982b649822c7a0(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessStringExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__01b3ae9c66e9a0a5daf42331fb5aaabbb83de95a210549a37be855b782c6a117(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ddc574351e5a5edb1b879de02440ffc44e1d103055d022a957023bcb2163aca0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fe938e393197f36a057dd96ddabded3edb971a43a9e52b848c950cf6b6d41d70(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__340645f2b0868499f22a925e15ffe17e742c5efc29b29352dc62ca8861a58c14(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessStringExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8f1b656dc9295278aa972a6bd5cb74c0b81e537b2105429c2bcd63eb707180d8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2a07a5025ceea5061e32bd7050178b237152824346fa9d199574136f636d1590(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f1597c4294797843cd3d9417cbf13fb6cd93c6e63dbbb2988b02b6ee9cf46fd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessStringExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f839187069296f8a9e810d459047225e4d16bc4dd6b27868d8a5b69a92b7283e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fc60487e4c66486db01d70a6ebf5ddb237a2231c0d3a287240ebd75af93161ae(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessStringExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7947063f5eeffdc9144e3485d6f0a204bb9af56ecb4206c85415644eb5d21d31(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9ab1f02b6bf1b4244244e945542e91275be1dcd1e9158a37961327f4918f85b0(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__66106d4ccdacf2f2cb985e99ced3d505d4cfad004893216c928b495a3f5f3e53(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessStringExpression]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f42805945036f97b38695d27f65b055dbde2197e602474249307828201091731(
    *,
    operator: builtins.str,
    values: typing.Sequence[builtins.str],
    evaluate: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e01dc9c19bac6d00a80bbe022fe40d989cdd74f10070676e27ee054a6a24b14(
    *,
    analysis: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]]] = None,
    attribute: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__187f021f24ec165241b152540d842ea3a3c65016e1a6392f12e41ac599f0355a(
    *,
    analyzer: builtins.str,
    result_field: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8830a5339b30d24ddd3e8582b493c3c6181b1478ab7ba5a2fe2cd56c8d790730(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ed69a55154f6502b6bfb4fd66f126eff1cd8516c91858a7a3e9f765e4d477658(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1632555843b7969809e4cb82ef644fe4c6dfe0116b04817155bcb9401a95692f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fb257fdc82492f4f84b6de0c20e60887b304981957191094bf6c89353081163d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fde4297910fe693e704493e631bbb1a7ecc7fcbbd2092b16128ef6a7cb6c43a2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__be50692aef4bbe883043d23d3b27254cc9c8f9f1b0f7156c5ab2cb93833bac26(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fd976bd3fb72836a0c16d1b56e80714a38e9d530cf1688a76dfd53d5457ccc79(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b6c377120c8f44eb29da7d29f7301967cd448df880e9a9ec8193b9df261d9643(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__711f7f046a388da132b91fec2f4eb591a88f243f08d33387f30b6aa51cebc0f9(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e20496e8992329c3362578fb843d43035ee3bdf859ba91596daec35a7e4400b0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e868f07a3fd12535dd94e992a81b305a949e096cee181695decfec66a81ca840(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__806557333730278fa8c378a3c2bf46779ebeb876fbcafbe841c91c96f89d9c38(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluateAnalysis, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bf3b49eb68b69a37d1518c009a103e490fd84d3799c10d7ebb47a84e4a5dbbd1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__386e22c6a438dd488927f8f51307cc5081910122b8f383ef6116a51f2ac72f76(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b17e0d27552b67d34ff933c096a15e50c24425ca9d4a50fd3adebb00b4848f1d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3915b33b147040bece18e7b9b813d019fbd351b0e365cf243d3dd74ddaaa4a6(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79fc37c51a8d50ea3443077b93bbc6fb1e09d391505f75858bd58277e94f0f2d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerRuleSetRuleUnlessVerdictExpression]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd5cb5767cee524eb862e24708e186ded25860686344c4e1186011f922f45e48(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__96cbf09dcd94e326a5eeb23e62bcbec9706750115c174283478b163f1fd08ca4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerRuleSetRuleUnlessVerdictExpressionEvaluate, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7c1bd2cb3fa350eded2c027861550382ebe980e529c634e8bb249607057eefdf(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__41b8ad1c8a70b86414c4832468739b7faa88982300ed1369261de52043d115ee(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__df3623eb159b88ac1ecaa5d5ad4fa4d80ddc8abc8362b78a13f5e6ce502eed50(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerRuleSetRuleUnlessVerdictExpression]],
) -> None:
    """Type checking stubs"""
    pass
