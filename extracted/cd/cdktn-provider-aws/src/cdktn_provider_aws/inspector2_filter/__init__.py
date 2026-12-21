r'''
# `aws_inspector2_filter`

Refer to the Terraform Registry for docs: [`aws_inspector2_filter`](https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter).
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


class Inspector2Filter(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2Filter",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter aws_inspector2_filter}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        action: builtins.str,
        name: builtins.str,
        description: typing.Optional[builtins.str] = None,
        filter_criteria: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteria", typing.Dict[builtins.str, typing.Any]]]]] = None,
        reason: typing.Optional[builtins.str] = None,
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
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter aws_inspector2_filter} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param action: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#action Inspector2Filter#action}.
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#name Inspector2Filter#name}.
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#description Inspector2Filter#description}.
        :param filter_criteria: filter_criteria block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#filter_criteria Inspector2Filter#filter_criteria}
        :param reason: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#reason Inspector2Filter#reason}.
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#region Inspector2Filter#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#tags Inspector2Filter#tags}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1157ec13b7cdc55eb5dc0aa7fc7eb836ac9d8fe0f8287487c887bdc343657468)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = Inspector2FilterConfig(
            action=action,
            name=name,
            description=description,
            filter_criteria=filter_criteria,
            reason=reason,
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
        '''Generates CDKTN code for importing a Inspector2Filter resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the Inspector2Filter to import.
        :param import_from_id: The id of the existing Inspector2Filter that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the Inspector2Filter to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__07fe2b4867d2e00847eb3a118c38fac68ceb31e18eadee52cb2ec3760191f985)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putFilterCriteria")
    def put_filter_criteria(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteria", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3e3f18be39ccc164093409ebcfb53c1d13fc278d58bf23878668a3bcf584f271)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFilterCriteria", [value]))

    @jsii.member(jsii_name="resetDescription")
    def reset_description(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDescription", []))

    @jsii.member(jsii_name="resetFilterCriteria")
    def reset_filter_criteria(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFilterCriteria", []))

    @jsii.member(jsii_name="resetReason")
    def reset_reason(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetReason", []))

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
    @jsii.member(jsii_name="filterCriteria")
    def filter_criteria(self) -> "Inspector2FilterFilterCriteriaList":
        return typing.cast("Inspector2FilterFilterCriteriaList", jsii.get(self, "filterCriteria"))

    @builtins.property
    @jsii.member(jsii_name="tagsAll")
    def tags_all(self) -> "_cdktn_78ede62e.StringMap":
        return typing.cast("_cdktn_78ede62e.StringMap", jsii.get(self, "tagsAll"))

    @builtins.property
    @jsii.member(jsii_name="actionInput")
    def action_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "actionInput"))

    @builtins.property
    @jsii.member(jsii_name="descriptionInput")
    def description_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "descriptionInput"))

    @builtins.property
    @jsii.member(jsii_name="filterCriteriaInput")
    def filter_criteria_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteria"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteria"]]], jsii.get(self, "filterCriteriaInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="reasonInput")
    def reason_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "reasonInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="action")
    def action(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "action"))

    @action.setter
    def action(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1d1c989ced865d9e5592a102a74a69ab667087300cc3672682f2fc063ab7f731)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "action", value)

    @builtins.property
    @jsii.member(jsii_name="description")
    def description(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "description"))

    @description.setter
    def description(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8e116864ed08fc41b969e88afe4d06122a1626ce2728cbc9ddc256dd46f79cd5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "description", value)

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f6dc1c7a0a16006a6ed842aac09f18e7a4acf1fc0e10c02a808515f6be432ff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="reason")
    def reason(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "reason"))

    @reason.setter
    def reason(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ae5a37ea905e40d0da49e584bb0d6afe2204d8bed426d1bd84d2e92cfa04190)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "reason", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1dfd6af706f3d06658198339fa3a4c55ad028a450984b3263329647c6824861)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__57e265550dfcd59097233eeebac9c8625883e280d98eaf7d72ac7803ec29c3e8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "action": "action",
        "name": "name",
        "description": "description",
        "filter_criteria": "filterCriteria",
        "reason": "reason",
        "region": "region",
        "tags": "tags",
    },
)
class Inspector2FilterConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        action: builtins.str,
        name: builtins.str,
        description: typing.Optional[builtins.str] = None,
        filter_criteria: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteria", typing.Dict[builtins.str, typing.Any]]]]] = None,
        reason: typing.Optional[builtins.str] = None,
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
        :param action: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#action Inspector2Filter#action}.
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#name Inspector2Filter#name}.
        :param description: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#description Inspector2Filter#description}.
        :param filter_criteria: filter_criteria block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#filter_criteria Inspector2Filter#filter_criteria}
        :param reason: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#reason Inspector2Filter#reason}.
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#region Inspector2Filter#region}
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#tags Inspector2Filter#tags}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ab811c05a1036395ebd2e5a2839be13515db501266568bc42df591650af97f75)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument action", value=action, expected_type=type_hints["action"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument description", value=description, expected_type=type_hints["description"])
            check_type(argname="argument filter_criteria", value=filter_criteria, expected_type=type_hints["filter_criteria"])
            check_type(argname="argument reason", value=reason, expected_type=type_hints["reason"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "action": action,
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
        if description is not None:
            self._values["description"] = description
        if filter_criteria is not None:
            self._values["filter_criteria"] = filter_criteria
        if reason is not None:
            self._values["reason"] = reason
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
    def action(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#action Inspector2Filter#action}.'''
        result = self._values.get("action")
        assert result is not None, "Required property 'action' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def name(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#name Inspector2Filter#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def description(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#description Inspector2Filter#description}.'''
        result = self._values.get("description")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def filter_criteria(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteria"]]]:
        '''filter_criteria block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#filter_criteria Inspector2Filter#filter_criteria}
        '''
        result = self._values.get("filter_criteria")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteria"]]], result)

    @builtins.property
    def reason(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#reason Inspector2Filter#reason}.'''
        result = self._values.get("reason")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#region Inspector2Filter#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#tags Inspector2Filter#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteria",
    jsii_struct_bases=[],
    name_mapping={
        "aws_account_id": "awsAccountId",
        "code_repository_project_name": "codeRepositoryProjectName",
        "code_repository_provider_type": "codeRepositoryProviderType",
        "code_vulnerability_detector_name": "codeVulnerabilityDetectorName",
        "code_vulnerability_detector_tags": "codeVulnerabilityDetectorTags",
        "code_vulnerability_file_path": "codeVulnerabilityFilePath",
        "component_id": "componentId",
        "component_type": "componentType",
        "ec2_instance_image_id": "ec2InstanceImageId",
        "ec2_instance_subnet_id": "ec2InstanceSubnetId",
        "ec2_instance_vpc_id": "ec2InstanceVpcId",
        "ecr_image_architecture": "ecrImageArchitecture",
        "ecr_image_hash": "ecrImageHash",
        "ecr_image_in_use_count": "ecrImageInUseCount",
        "ecr_image_last_in_use_at": "ecrImageLastInUseAt",
        "ecr_image_pushed_at": "ecrImagePushedAt",
        "ecr_image_registry": "ecrImageRegistry",
        "ecr_image_repository_name": "ecrImageRepositoryName",
        "ecr_image_tags": "ecrImageTags",
        "epss_score": "epssScore",
        "exploit_available": "exploitAvailable",
        "finding_arn": "findingArn",
        "finding_status": "findingStatus",
        "finding_type": "findingType",
        "first_observed_at": "firstObservedAt",
        "fix_available": "fixAvailable",
        "inspector_score": "inspectorScore",
        "lambda_function_execution_role_arn": "lambdaFunctionExecutionRoleArn",
        "lambda_function_last_modified_at": "lambdaFunctionLastModifiedAt",
        "lambda_function_layers": "lambdaFunctionLayers",
        "lambda_function_name": "lambdaFunctionName",
        "lambda_function_runtime": "lambdaFunctionRuntime",
        "last_observed_at": "lastObservedAt",
        "network_protocol": "networkProtocol",
        "port_range": "portRange",
        "related_vulnerabilities": "relatedVulnerabilities",
        "resource_id": "resourceId",
        "resource_tags": "resourceTags",
        "resource_type": "resourceType",
        "severity": "severity",
        "title": "title",
        "updated_at": "updatedAt",
        "vendor_severity": "vendorSeverity",
        "vulnerability_id": "vulnerabilityId",
        "vulnerability_source": "vulnerabilitySource",
        "vulnerable_packages": "vulnerablePackages",
    },
)
class Inspector2FilterFilterCriteria:
    def __init__(
        self,
        *,
        aws_account_id: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaAwsAccountId", typing.Dict[builtins.str, typing.Any]]]]] = None,
        code_repository_project_name: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeRepositoryProjectName", typing.Dict[builtins.str, typing.Any]]]]] = None,
        code_repository_provider_type: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeRepositoryProviderType", typing.Dict[builtins.str, typing.Any]]]]] = None,
        code_vulnerability_detector_name: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName", typing.Dict[builtins.str, typing.Any]]]]] = None,
        code_vulnerability_detector_tags: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags", typing.Dict[builtins.str, typing.Any]]]]] = None,
        code_vulnerability_file_path: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath", typing.Dict[builtins.str, typing.Any]]]]] = None,
        component_id: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaComponentId", typing.Dict[builtins.str, typing.Any]]]]] = None,
        component_type: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaComponentType", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ec2_instance_image_id: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEc2InstanceImageId", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ec2_instance_subnet_id: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEc2InstanceSubnetId", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ec2_instance_vpc_id: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEc2InstanceVpcId", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_architecture: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageArchitecture", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_hash: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageHash", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_in_use_count: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageInUseCount", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_last_in_use_at: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageLastInUseAt", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_pushed_at: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImagePushedAt", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_registry: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageRegistry", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_repository_name: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageRepositoryName", typing.Dict[builtins.str, typing.Any]]]]] = None,
        ecr_image_tags: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageTags", typing.Dict[builtins.str, typing.Any]]]]] = None,
        epss_score: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEpssScore", typing.Dict[builtins.str, typing.Any]]]]] = None,
        exploit_available: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaExploitAvailable", typing.Dict[builtins.str, typing.Any]]]]] = None,
        finding_arn: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFindingArn", typing.Dict[builtins.str, typing.Any]]]]] = None,
        finding_status: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFindingStatus", typing.Dict[builtins.str, typing.Any]]]]] = None,
        finding_type: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFindingType", typing.Dict[builtins.str, typing.Any]]]]] = None,
        first_observed_at: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFirstObservedAt", typing.Dict[builtins.str, typing.Any]]]]] = None,
        fix_available: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFixAvailable", typing.Dict[builtins.str, typing.Any]]]]] = None,
        inspector_score: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaInspectorScore", typing.Dict[builtins.str, typing.Any]]]]] = None,
        lambda_function_execution_role_arn: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn", typing.Dict[builtins.str, typing.Any]]]]] = None,
        lambda_function_last_modified_at: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt", typing.Dict[builtins.str, typing.Any]]]]] = None,
        lambda_function_layers: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionLayers", typing.Dict[builtins.str, typing.Any]]]]] = None,
        lambda_function_name: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionName", typing.Dict[builtins.str, typing.Any]]]]] = None,
        lambda_function_runtime: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionRuntime", typing.Dict[builtins.str, typing.Any]]]]] = None,
        last_observed_at: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLastObservedAt", typing.Dict[builtins.str, typing.Any]]]]] = None,
        network_protocol: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaNetworkProtocol", typing.Dict[builtins.str, typing.Any]]]]] = None,
        port_range: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaPortRange", typing.Dict[builtins.str, typing.Any]]]]] = None,
        related_vulnerabilities: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaRelatedVulnerabilities", typing.Dict[builtins.str, typing.Any]]]]] = None,
        resource_id: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaResourceId", typing.Dict[builtins.str, typing.Any]]]]] = None,
        resource_tags: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaResourceTags", typing.Dict[builtins.str, typing.Any]]]]] = None,
        resource_type: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaResourceType", typing.Dict[builtins.str, typing.Any]]]]] = None,
        severity: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaSeverity", typing.Dict[builtins.str, typing.Any]]]]] = None,
        title: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaTitle", typing.Dict[builtins.str, typing.Any]]]]] = None,
        updated_at: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaUpdatedAt", typing.Dict[builtins.str, typing.Any]]]]] = None,
        vendor_severity: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVendorSeverity", typing.Dict[builtins.str, typing.Any]]]]] = None,
        vulnerability_id: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerabilityId", typing.Dict[builtins.str, typing.Any]]]]] = None,
        vulnerability_source: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerabilitySource", typing.Dict[builtins.str, typing.Any]]]]] = None,
        vulnerable_packages: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackages", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param aws_account_id: aws_account_id block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#aws_account_id Inspector2Filter#aws_account_id}
        :param code_repository_project_name: code_repository_project_name block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_repository_project_name Inspector2Filter#code_repository_project_name}
        :param code_repository_provider_type: code_repository_provider_type block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_repository_provider_type Inspector2Filter#code_repository_provider_type}
        :param code_vulnerability_detector_name: code_vulnerability_detector_name block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_vulnerability_detector_name Inspector2Filter#code_vulnerability_detector_name}
        :param code_vulnerability_detector_tags: code_vulnerability_detector_tags block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_vulnerability_detector_tags Inspector2Filter#code_vulnerability_detector_tags}
        :param code_vulnerability_file_path: code_vulnerability_file_path block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_vulnerability_file_path Inspector2Filter#code_vulnerability_file_path}
        :param component_id: component_id block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#component_id Inspector2Filter#component_id}
        :param component_type: component_type block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#component_type Inspector2Filter#component_type}
        :param ec2_instance_image_id: ec2_instance_image_id block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ec2_instance_image_id Inspector2Filter#ec2_instance_image_id}
        :param ec2_instance_subnet_id: ec2_instance_subnet_id block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ec2_instance_subnet_id Inspector2Filter#ec2_instance_subnet_id}
        :param ec2_instance_vpc_id: ec2_instance_vpc_id block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ec2_instance_vpc_id Inspector2Filter#ec2_instance_vpc_id}
        :param ecr_image_architecture: ecr_image_architecture block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_architecture Inspector2Filter#ecr_image_architecture}
        :param ecr_image_hash: ecr_image_hash block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_hash Inspector2Filter#ecr_image_hash}
        :param ecr_image_in_use_count: ecr_image_in_use_count block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_in_use_count Inspector2Filter#ecr_image_in_use_count}
        :param ecr_image_last_in_use_at: ecr_image_last_in_use_at block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_last_in_use_at Inspector2Filter#ecr_image_last_in_use_at}
        :param ecr_image_pushed_at: ecr_image_pushed_at block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_pushed_at Inspector2Filter#ecr_image_pushed_at}
        :param ecr_image_registry: ecr_image_registry block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_registry Inspector2Filter#ecr_image_registry}
        :param ecr_image_repository_name: ecr_image_repository_name block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_repository_name Inspector2Filter#ecr_image_repository_name}
        :param ecr_image_tags: ecr_image_tags block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_tags Inspector2Filter#ecr_image_tags}
        :param epss_score: epss_score block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#epss_score Inspector2Filter#epss_score}
        :param exploit_available: exploit_available block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#exploit_available Inspector2Filter#exploit_available}
        :param finding_arn: finding_arn block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#finding_arn Inspector2Filter#finding_arn}
        :param finding_status: finding_status block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#finding_status Inspector2Filter#finding_status}
        :param finding_type: finding_type block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#finding_type Inspector2Filter#finding_type}
        :param first_observed_at: first_observed_at block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#first_observed_at Inspector2Filter#first_observed_at}
        :param fix_available: fix_available block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#fix_available Inspector2Filter#fix_available}
        :param inspector_score: inspector_score block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#inspector_score Inspector2Filter#inspector_score}
        :param lambda_function_execution_role_arn: lambda_function_execution_role_arn block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_execution_role_arn Inspector2Filter#lambda_function_execution_role_arn}
        :param lambda_function_last_modified_at: lambda_function_last_modified_at block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_last_modified_at Inspector2Filter#lambda_function_last_modified_at}
        :param lambda_function_layers: lambda_function_layers block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_layers Inspector2Filter#lambda_function_layers}
        :param lambda_function_name: lambda_function_name block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_name Inspector2Filter#lambda_function_name}
        :param lambda_function_runtime: lambda_function_runtime block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_runtime Inspector2Filter#lambda_function_runtime}
        :param last_observed_at: last_observed_at block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#last_observed_at Inspector2Filter#last_observed_at}
        :param network_protocol: network_protocol block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#network_protocol Inspector2Filter#network_protocol}
        :param port_range: port_range block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#port_range Inspector2Filter#port_range}
        :param related_vulnerabilities: related_vulnerabilities block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#related_vulnerabilities Inspector2Filter#related_vulnerabilities}
        :param resource_id: resource_id block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#resource_id Inspector2Filter#resource_id}
        :param resource_tags: resource_tags block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#resource_tags Inspector2Filter#resource_tags}
        :param resource_type: resource_type block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#resource_type Inspector2Filter#resource_type}
        :param severity: severity block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#severity Inspector2Filter#severity}
        :param title: title block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#title Inspector2Filter#title}
        :param updated_at: updated_at block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#updated_at Inspector2Filter#updated_at}
        :param vendor_severity: vendor_severity block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vendor_severity Inspector2Filter#vendor_severity}
        :param vulnerability_id: vulnerability_id block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vulnerability_id Inspector2Filter#vulnerability_id}
        :param vulnerability_source: vulnerability_source block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vulnerability_source Inspector2Filter#vulnerability_source}
        :param vulnerable_packages: vulnerable_packages block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vulnerable_packages Inspector2Filter#vulnerable_packages}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2bfa673d45ae198ec3a2144ca11c33cb158af7239d7322ca26678223d041c7f3)
            check_type(argname="argument aws_account_id", value=aws_account_id, expected_type=type_hints["aws_account_id"])
            check_type(argname="argument code_repository_project_name", value=code_repository_project_name, expected_type=type_hints["code_repository_project_name"])
            check_type(argname="argument code_repository_provider_type", value=code_repository_provider_type, expected_type=type_hints["code_repository_provider_type"])
            check_type(argname="argument code_vulnerability_detector_name", value=code_vulnerability_detector_name, expected_type=type_hints["code_vulnerability_detector_name"])
            check_type(argname="argument code_vulnerability_detector_tags", value=code_vulnerability_detector_tags, expected_type=type_hints["code_vulnerability_detector_tags"])
            check_type(argname="argument code_vulnerability_file_path", value=code_vulnerability_file_path, expected_type=type_hints["code_vulnerability_file_path"])
            check_type(argname="argument component_id", value=component_id, expected_type=type_hints["component_id"])
            check_type(argname="argument component_type", value=component_type, expected_type=type_hints["component_type"])
            check_type(argname="argument ec2_instance_image_id", value=ec2_instance_image_id, expected_type=type_hints["ec2_instance_image_id"])
            check_type(argname="argument ec2_instance_subnet_id", value=ec2_instance_subnet_id, expected_type=type_hints["ec2_instance_subnet_id"])
            check_type(argname="argument ec2_instance_vpc_id", value=ec2_instance_vpc_id, expected_type=type_hints["ec2_instance_vpc_id"])
            check_type(argname="argument ecr_image_architecture", value=ecr_image_architecture, expected_type=type_hints["ecr_image_architecture"])
            check_type(argname="argument ecr_image_hash", value=ecr_image_hash, expected_type=type_hints["ecr_image_hash"])
            check_type(argname="argument ecr_image_in_use_count", value=ecr_image_in_use_count, expected_type=type_hints["ecr_image_in_use_count"])
            check_type(argname="argument ecr_image_last_in_use_at", value=ecr_image_last_in_use_at, expected_type=type_hints["ecr_image_last_in_use_at"])
            check_type(argname="argument ecr_image_pushed_at", value=ecr_image_pushed_at, expected_type=type_hints["ecr_image_pushed_at"])
            check_type(argname="argument ecr_image_registry", value=ecr_image_registry, expected_type=type_hints["ecr_image_registry"])
            check_type(argname="argument ecr_image_repository_name", value=ecr_image_repository_name, expected_type=type_hints["ecr_image_repository_name"])
            check_type(argname="argument ecr_image_tags", value=ecr_image_tags, expected_type=type_hints["ecr_image_tags"])
            check_type(argname="argument epss_score", value=epss_score, expected_type=type_hints["epss_score"])
            check_type(argname="argument exploit_available", value=exploit_available, expected_type=type_hints["exploit_available"])
            check_type(argname="argument finding_arn", value=finding_arn, expected_type=type_hints["finding_arn"])
            check_type(argname="argument finding_status", value=finding_status, expected_type=type_hints["finding_status"])
            check_type(argname="argument finding_type", value=finding_type, expected_type=type_hints["finding_type"])
            check_type(argname="argument first_observed_at", value=first_observed_at, expected_type=type_hints["first_observed_at"])
            check_type(argname="argument fix_available", value=fix_available, expected_type=type_hints["fix_available"])
            check_type(argname="argument inspector_score", value=inspector_score, expected_type=type_hints["inspector_score"])
            check_type(argname="argument lambda_function_execution_role_arn", value=lambda_function_execution_role_arn, expected_type=type_hints["lambda_function_execution_role_arn"])
            check_type(argname="argument lambda_function_last_modified_at", value=lambda_function_last_modified_at, expected_type=type_hints["lambda_function_last_modified_at"])
            check_type(argname="argument lambda_function_layers", value=lambda_function_layers, expected_type=type_hints["lambda_function_layers"])
            check_type(argname="argument lambda_function_name", value=lambda_function_name, expected_type=type_hints["lambda_function_name"])
            check_type(argname="argument lambda_function_runtime", value=lambda_function_runtime, expected_type=type_hints["lambda_function_runtime"])
            check_type(argname="argument last_observed_at", value=last_observed_at, expected_type=type_hints["last_observed_at"])
            check_type(argname="argument network_protocol", value=network_protocol, expected_type=type_hints["network_protocol"])
            check_type(argname="argument port_range", value=port_range, expected_type=type_hints["port_range"])
            check_type(argname="argument related_vulnerabilities", value=related_vulnerabilities, expected_type=type_hints["related_vulnerabilities"])
            check_type(argname="argument resource_id", value=resource_id, expected_type=type_hints["resource_id"])
            check_type(argname="argument resource_tags", value=resource_tags, expected_type=type_hints["resource_tags"])
            check_type(argname="argument resource_type", value=resource_type, expected_type=type_hints["resource_type"])
            check_type(argname="argument severity", value=severity, expected_type=type_hints["severity"])
            check_type(argname="argument title", value=title, expected_type=type_hints["title"])
            check_type(argname="argument updated_at", value=updated_at, expected_type=type_hints["updated_at"])
            check_type(argname="argument vendor_severity", value=vendor_severity, expected_type=type_hints["vendor_severity"])
            check_type(argname="argument vulnerability_id", value=vulnerability_id, expected_type=type_hints["vulnerability_id"])
            check_type(argname="argument vulnerability_source", value=vulnerability_source, expected_type=type_hints["vulnerability_source"])
            check_type(argname="argument vulnerable_packages", value=vulnerable_packages, expected_type=type_hints["vulnerable_packages"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if aws_account_id is not None:
            self._values["aws_account_id"] = aws_account_id
        if code_repository_project_name is not None:
            self._values["code_repository_project_name"] = code_repository_project_name
        if code_repository_provider_type is not None:
            self._values["code_repository_provider_type"] = code_repository_provider_type
        if code_vulnerability_detector_name is not None:
            self._values["code_vulnerability_detector_name"] = code_vulnerability_detector_name
        if code_vulnerability_detector_tags is not None:
            self._values["code_vulnerability_detector_tags"] = code_vulnerability_detector_tags
        if code_vulnerability_file_path is not None:
            self._values["code_vulnerability_file_path"] = code_vulnerability_file_path
        if component_id is not None:
            self._values["component_id"] = component_id
        if component_type is not None:
            self._values["component_type"] = component_type
        if ec2_instance_image_id is not None:
            self._values["ec2_instance_image_id"] = ec2_instance_image_id
        if ec2_instance_subnet_id is not None:
            self._values["ec2_instance_subnet_id"] = ec2_instance_subnet_id
        if ec2_instance_vpc_id is not None:
            self._values["ec2_instance_vpc_id"] = ec2_instance_vpc_id
        if ecr_image_architecture is not None:
            self._values["ecr_image_architecture"] = ecr_image_architecture
        if ecr_image_hash is not None:
            self._values["ecr_image_hash"] = ecr_image_hash
        if ecr_image_in_use_count is not None:
            self._values["ecr_image_in_use_count"] = ecr_image_in_use_count
        if ecr_image_last_in_use_at is not None:
            self._values["ecr_image_last_in_use_at"] = ecr_image_last_in_use_at
        if ecr_image_pushed_at is not None:
            self._values["ecr_image_pushed_at"] = ecr_image_pushed_at
        if ecr_image_registry is not None:
            self._values["ecr_image_registry"] = ecr_image_registry
        if ecr_image_repository_name is not None:
            self._values["ecr_image_repository_name"] = ecr_image_repository_name
        if ecr_image_tags is not None:
            self._values["ecr_image_tags"] = ecr_image_tags
        if epss_score is not None:
            self._values["epss_score"] = epss_score
        if exploit_available is not None:
            self._values["exploit_available"] = exploit_available
        if finding_arn is not None:
            self._values["finding_arn"] = finding_arn
        if finding_status is not None:
            self._values["finding_status"] = finding_status
        if finding_type is not None:
            self._values["finding_type"] = finding_type
        if first_observed_at is not None:
            self._values["first_observed_at"] = first_observed_at
        if fix_available is not None:
            self._values["fix_available"] = fix_available
        if inspector_score is not None:
            self._values["inspector_score"] = inspector_score
        if lambda_function_execution_role_arn is not None:
            self._values["lambda_function_execution_role_arn"] = lambda_function_execution_role_arn
        if lambda_function_last_modified_at is not None:
            self._values["lambda_function_last_modified_at"] = lambda_function_last_modified_at
        if lambda_function_layers is not None:
            self._values["lambda_function_layers"] = lambda_function_layers
        if lambda_function_name is not None:
            self._values["lambda_function_name"] = lambda_function_name
        if lambda_function_runtime is not None:
            self._values["lambda_function_runtime"] = lambda_function_runtime
        if last_observed_at is not None:
            self._values["last_observed_at"] = last_observed_at
        if network_protocol is not None:
            self._values["network_protocol"] = network_protocol
        if port_range is not None:
            self._values["port_range"] = port_range
        if related_vulnerabilities is not None:
            self._values["related_vulnerabilities"] = related_vulnerabilities
        if resource_id is not None:
            self._values["resource_id"] = resource_id
        if resource_tags is not None:
            self._values["resource_tags"] = resource_tags
        if resource_type is not None:
            self._values["resource_type"] = resource_type
        if severity is not None:
            self._values["severity"] = severity
        if title is not None:
            self._values["title"] = title
        if updated_at is not None:
            self._values["updated_at"] = updated_at
        if vendor_severity is not None:
            self._values["vendor_severity"] = vendor_severity
        if vulnerability_id is not None:
            self._values["vulnerability_id"] = vulnerability_id
        if vulnerability_source is not None:
            self._values["vulnerability_source"] = vulnerability_source
        if vulnerable_packages is not None:
            self._values["vulnerable_packages"] = vulnerable_packages

    @builtins.property
    def aws_account_id(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaAwsAccountId"]]]:
        '''aws_account_id block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#aws_account_id Inspector2Filter#aws_account_id}
        '''
        result = self._values.get("aws_account_id")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaAwsAccountId"]]], result)

    @builtins.property
    def code_repository_project_name(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProjectName"]]]:
        '''code_repository_project_name block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_repository_project_name Inspector2Filter#code_repository_project_name}
        '''
        result = self._values.get("code_repository_project_name")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProjectName"]]], result)

    @builtins.property
    def code_repository_provider_type(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProviderType"]]]:
        '''code_repository_provider_type block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_repository_provider_type Inspector2Filter#code_repository_provider_type}
        '''
        result = self._values.get("code_repository_provider_type")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProviderType"]]], result)

    @builtins.property
    def code_vulnerability_detector_name(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName"]]]:
        '''code_vulnerability_detector_name block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_vulnerability_detector_name Inspector2Filter#code_vulnerability_detector_name}
        '''
        result = self._values.get("code_vulnerability_detector_name")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName"]]], result)

    @builtins.property
    def code_vulnerability_detector_tags(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags"]]]:
        '''code_vulnerability_detector_tags block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_vulnerability_detector_tags Inspector2Filter#code_vulnerability_detector_tags}
        '''
        result = self._values.get("code_vulnerability_detector_tags")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags"]]], result)

    @builtins.property
    def code_vulnerability_file_path(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath"]]]:
        '''code_vulnerability_file_path block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#code_vulnerability_file_path Inspector2Filter#code_vulnerability_file_path}
        '''
        result = self._values.get("code_vulnerability_file_path")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath"]]], result)

    @builtins.property
    def component_id(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentId"]]]:
        '''component_id block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#component_id Inspector2Filter#component_id}
        '''
        result = self._values.get("component_id")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentId"]]], result)

    @builtins.property
    def component_type(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentType"]]]:
        '''component_type block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#component_type Inspector2Filter#component_type}
        '''
        result = self._values.get("component_type")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentType"]]], result)

    @builtins.property
    def ec2_instance_image_id(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceImageId"]]]:
        '''ec2_instance_image_id block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ec2_instance_image_id Inspector2Filter#ec2_instance_image_id}
        '''
        result = self._values.get("ec2_instance_image_id")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceImageId"]]], result)

    @builtins.property
    def ec2_instance_subnet_id(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceSubnetId"]]]:
        '''ec2_instance_subnet_id block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ec2_instance_subnet_id Inspector2Filter#ec2_instance_subnet_id}
        '''
        result = self._values.get("ec2_instance_subnet_id")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceSubnetId"]]], result)

    @builtins.property
    def ec2_instance_vpc_id(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceVpcId"]]]:
        '''ec2_instance_vpc_id block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ec2_instance_vpc_id Inspector2Filter#ec2_instance_vpc_id}
        '''
        result = self._values.get("ec2_instance_vpc_id")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceVpcId"]]], result)

    @builtins.property
    def ecr_image_architecture(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageArchitecture"]]]:
        '''ecr_image_architecture block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_architecture Inspector2Filter#ecr_image_architecture}
        '''
        result = self._values.get("ecr_image_architecture")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageArchitecture"]]], result)

    @builtins.property
    def ecr_image_hash(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageHash"]]]:
        '''ecr_image_hash block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_hash Inspector2Filter#ecr_image_hash}
        '''
        result = self._values.get("ecr_image_hash")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageHash"]]], result)

    @builtins.property
    def ecr_image_in_use_count(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageInUseCount"]]]:
        '''ecr_image_in_use_count block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_in_use_count Inspector2Filter#ecr_image_in_use_count}
        '''
        result = self._values.get("ecr_image_in_use_count")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageInUseCount"]]], result)

    @builtins.property
    def ecr_image_last_in_use_at(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageLastInUseAt"]]]:
        '''ecr_image_last_in_use_at block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_last_in_use_at Inspector2Filter#ecr_image_last_in_use_at}
        '''
        result = self._values.get("ecr_image_last_in_use_at")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageLastInUseAt"]]], result)

    @builtins.property
    def ecr_image_pushed_at(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImagePushedAt"]]]:
        '''ecr_image_pushed_at block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_pushed_at Inspector2Filter#ecr_image_pushed_at}
        '''
        result = self._values.get("ecr_image_pushed_at")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImagePushedAt"]]], result)

    @builtins.property
    def ecr_image_registry(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRegistry"]]]:
        '''ecr_image_registry block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_registry Inspector2Filter#ecr_image_registry}
        '''
        result = self._values.get("ecr_image_registry")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRegistry"]]], result)

    @builtins.property
    def ecr_image_repository_name(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRepositoryName"]]]:
        '''ecr_image_repository_name block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_repository_name Inspector2Filter#ecr_image_repository_name}
        '''
        result = self._values.get("ecr_image_repository_name")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRepositoryName"]]], result)

    @builtins.property
    def ecr_image_tags(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageTags"]]]:
        '''ecr_image_tags block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#ecr_image_tags Inspector2Filter#ecr_image_tags}
        '''
        result = self._values.get("ecr_image_tags")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageTags"]]], result)

    @builtins.property
    def epss_score(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEpssScore"]]]:
        '''epss_score block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#epss_score Inspector2Filter#epss_score}
        '''
        result = self._values.get("epss_score")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEpssScore"]]], result)

    @builtins.property
    def exploit_available(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaExploitAvailable"]]]:
        '''exploit_available block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#exploit_available Inspector2Filter#exploit_available}
        '''
        result = self._values.get("exploit_available")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaExploitAvailable"]]], result)

    @builtins.property
    def finding_arn(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingArn"]]]:
        '''finding_arn block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#finding_arn Inspector2Filter#finding_arn}
        '''
        result = self._values.get("finding_arn")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingArn"]]], result)

    @builtins.property
    def finding_status(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingStatus"]]]:
        '''finding_status block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#finding_status Inspector2Filter#finding_status}
        '''
        result = self._values.get("finding_status")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingStatus"]]], result)

    @builtins.property
    def finding_type(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingType"]]]:
        '''finding_type block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#finding_type Inspector2Filter#finding_type}
        '''
        result = self._values.get("finding_type")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingType"]]], result)

    @builtins.property
    def first_observed_at(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFirstObservedAt"]]]:
        '''first_observed_at block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#first_observed_at Inspector2Filter#first_observed_at}
        '''
        result = self._values.get("first_observed_at")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFirstObservedAt"]]], result)

    @builtins.property
    def fix_available(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFixAvailable"]]]:
        '''fix_available block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#fix_available Inspector2Filter#fix_available}
        '''
        result = self._values.get("fix_available")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFixAvailable"]]], result)

    @builtins.property
    def inspector_score(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaInspectorScore"]]]:
        '''inspector_score block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#inspector_score Inspector2Filter#inspector_score}
        '''
        result = self._values.get("inspector_score")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaInspectorScore"]]], result)

    @builtins.property
    def lambda_function_execution_role_arn(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn"]]]:
        '''lambda_function_execution_role_arn block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_execution_role_arn Inspector2Filter#lambda_function_execution_role_arn}
        '''
        result = self._values.get("lambda_function_execution_role_arn")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn"]]], result)

    @builtins.property
    def lambda_function_last_modified_at(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt"]]]:
        '''lambda_function_last_modified_at block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_last_modified_at Inspector2Filter#lambda_function_last_modified_at}
        '''
        result = self._values.get("lambda_function_last_modified_at")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt"]]], result)

    @builtins.property
    def lambda_function_layers(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLayers"]]]:
        '''lambda_function_layers block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_layers Inspector2Filter#lambda_function_layers}
        '''
        result = self._values.get("lambda_function_layers")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLayers"]]], result)

    @builtins.property
    def lambda_function_name(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionName"]]]:
        '''lambda_function_name block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_name Inspector2Filter#lambda_function_name}
        '''
        result = self._values.get("lambda_function_name")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionName"]]], result)

    @builtins.property
    def lambda_function_runtime(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionRuntime"]]]:
        '''lambda_function_runtime block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lambda_function_runtime Inspector2Filter#lambda_function_runtime}
        '''
        result = self._values.get("lambda_function_runtime")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionRuntime"]]], result)

    @builtins.property
    def last_observed_at(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLastObservedAt"]]]:
        '''last_observed_at block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#last_observed_at Inspector2Filter#last_observed_at}
        '''
        result = self._values.get("last_observed_at")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLastObservedAt"]]], result)

    @builtins.property
    def network_protocol(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaNetworkProtocol"]]]:
        '''network_protocol block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#network_protocol Inspector2Filter#network_protocol}
        '''
        result = self._values.get("network_protocol")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaNetworkProtocol"]]], result)

    @builtins.property
    def port_range(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaPortRange"]]]:
        '''port_range block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#port_range Inspector2Filter#port_range}
        '''
        result = self._values.get("port_range")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaPortRange"]]], result)

    @builtins.property
    def related_vulnerabilities(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaRelatedVulnerabilities"]]]:
        '''related_vulnerabilities block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#related_vulnerabilities Inspector2Filter#related_vulnerabilities}
        '''
        result = self._values.get("related_vulnerabilities")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaRelatedVulnerabilities"]]], result)

    @builtins.property
    def resource_id(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceId"]]]:
        '''resource_id block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#resource_id Inspector2Filter#resource_id}
        '''
        result = self._values.get("resource_id")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceId"]]], result)

    @builtins.property
    def resource_tags(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceTags"]]]:
        '''resource_tags block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#resource_tags Inspector2Filter#resource_tags}
        '''
        result = self._values.get("resource_tags")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceTags"]]], result)

    @builtins.property
    def resource_type(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceType"]]]:
        '''resource_type block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#resource_type Inspector2Filter#resource_type}
        '''
        result = self._values.get("resource_type")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceType"]]], result)

    @builtins.property
    def severity(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaSeverity"]]]:
        '''severity block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#severity Inspector2Filter#severity}
        '''
        result = self._values.get("severity")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaSeverity"]]], result)

    @builtins.property
    def title(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaTitle"]]]:
        '''title block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#title Inspector2Filter#title}
        '''
        result = self._values.get("title")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaTitle"]]], result)

    @builtins.property
    def updated_at(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaUpdatedAt"]]]:
        '''updated_at block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#updated_at Inspector2Filter#updated_at}
        '''
        result = self._values.get("updated_at")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaUpdatedAt"]]], result)

    @builtins.property
    def vendor_severity(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVendorSeverity"]]]:
        '''vendor_severity block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vendor_severity Inspector2Filter#vendor_severity}
        '''
        result = self._values.get("vendor_severity")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVendorSeverity"]]], result)

    @builtins.property
    def vulnerability_id(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilityId"]]]:
        '''vulnerability_id block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vulnerability_id Inspector2Filter#vulnerability_id}
        '''
        result = self._values.get("vulnerability_id")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilityId"]]], result)

    @builtins.property
    def vulnerability_source(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilitySource"]]]:
        '''vulnerability_source block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vulnerability_source Inspector2Filter#vulnerability_source}
        '''
        result = self._values.get("vulnerability_source")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilitySource"]]], result)

    @builtins.property
    def vulnerable_packages(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackages"]]]:
        '''vulnerable_packages block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#vulnerable_packages Inspector2Filter#vulnerable_packages}
        '''
        result = self._values.get("vulnerable_packages")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackages"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteria(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaAwsAccountId",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaAwsAccountId:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f1a58d0f11cba7788dd4b70bb3cf1920ae33ab36c2d4235a05939b288e2410e7)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaAwsAccountId(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaCodeRepositoryProjectName",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaCodeRepositoryProjectName:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__61f5e115a5968dc2e8a71e019c2ba42f71d76abb5f0a12a3b53216571319306b)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaCodeRepositoryProjectName(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaCodeRepositoryProviderType",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaCodeRepositoryProviderType:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7c435dc42ee09165446ceeb35a10d5b8f8fadc2572eed7ec74f14db07dfef3b4)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaCodeRepositoryProviderType(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b3dcc4e79b4e3d24e64884e5917cb68e341243788da92e61e70c8298814e9708)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2b4608cbcd92560df7a2e959bdc82136e96add8624ad7c5a11a90c571cc76a55)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__323a41e5075f05788fc50544e10d1a857078933c78d14e6a0480a1d05a68e83c)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaComponentId",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaComponentId:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__165150dc68b63a0442ea66da5b5da3912b920389b236ab966e3de73d886e2fe9)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaComponentId(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaComponentType",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaComponentType:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5cedef9a1a8d18e6650c97534ee16640020177b380ff14b7ec536f6b23e8e6b0)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaComponentType(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEc2InstanceImageId",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEc2InstanceImageId:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__54bc1dddea41d0e2ac5400c8aa049ab636dc8317059bcd5a0cb5d9448d98465e)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEc2InstanceImageId(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEc2InstanceSubnetId",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEc2InstanceSubnetId:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__616c13f1c6a5331b6849e0a8e37e32e9183fae2f8073ca1bdfe526d1377b9ab7)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEc2InstanceSubnetId(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEc2InstanceVpcId",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEc2InstanceVpcId:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bd80031d0d478bf95987bf5141c762575b1e98e8f3d8f562591b230a986b641f)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEc2InstanceVpcId(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImageArchitecture",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEcrImageArchitecture:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__abdcb0839fe4a0298b0f426d0a3244a337f86838c35481f5c1519e08056784b3)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImageArchitecture(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImageHash",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEcrImageHash:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1bc0558df783da7b5184bd1439ba8b70d37e87a147a86d46f42cd00c4dc6f507)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImageHash(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImageInUseCount",
    jsii_struct_bases=[],
    name_mapping={
        "lower_inclusive": "lowerInclusive",
        "upper_inclusive": "upperInclusive",
    },
)
class Inspector2FilterFilterCriteriaEcrImageInUseCount:
    def __init__(
        self,
        *,
        lower_inclusive: jsii.Number,
        upper_inclusive: jsii.Number,
    ) -> None:
        '''
        :param lower_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.
        :param upper_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__92257665a62fe46a8d43f9c95c517d4a30803a4be6087c740354cab5d4568425)
            check_type(argname="argument lower_inclusive", value=lower_inclusive, expected_type=type_hints["lower_inclusive"])
            check_type(argname="argument upper_inclusive", value=upper_inclusive, expected_type=type_hints["upper_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "lower_inclusive": lower_inclusive,
            "upper_inclusive": upper_inclusive,
        }

    @builtins.property
    def lower_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.'''
        result = self._values.get("lower_inclusive")
        assert result is not None, "Required property 'lower_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def upper_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.'''
        result = self._values.get("upper_inclusive")
        assert result is not None, "Required property 'upper_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImageInUseCount(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImageLastInUseAt",
    jsii_struct_bases=[],
    name_mapping={
        "end_inclusive": "endInclusive",
        "start_inclusive": "startInclusive",
    },
)
class Inspector2FilterFilterCriteriaEcrImageLastInUseAt:
    def __init__(
        self,
        *,
        end_inclusive: typing.Optional[builtins.str] = None,
        start_inclusive: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param end_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.
        :param start_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a37dc5423bac6c1092f2628bfbb49a36574e83eea349ea398f10fe55f85747e2)
            check_type(argname="argument end_inclusive", value=end_inclusive, expected_type=type_hints["end_inclusive"])
            check_type(argname="argument start_inclusive", value=start_inclusive, expected_type=type_hints["start_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if end_inclusive is not None:
            self._values["end_inclusive"] = end_inclusive
        if start_inclusive is not None:
            self._values["start_inclusive"] = start_inclusive

    @builtins.property
    def end_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.'''
        result = self._values.get("end_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def start_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.'''
        result = self._values.get("start_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImageLastInUseAt(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImagePushedAt",
    jsii_struct_bases=[],
    name_mapping={
        "end_inclusive": "endInclusive",
        "start_inclusive": "startInclusive",
    },
)
class Inspector2FilterFilterCriteriaEcrImagePushedAt:
    def __init__(
        self,
        *,
        end_inclusive: typing.Optional[builtins.str] = None,
        start_inclusive: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param end_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.
        :param start_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e824e29b87d1bf935561a5f1438e5c338e4f4223a44e8a8e24de77a0304bf032)
            check_type(argname="argument end_inclusive", value=end_inclusive, expected_type=type_hints["end_inclusive"])
            check_type(argname="argument start_inclusive", value=start_inclusive, expected_type=type_hints["start_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if end_inclusive is not None:
            self._values["end_inclusive"] = end_inclusive
        if start_inclusive is not None:
            self._values["start_inclusive"] = start_inclusive

    @builtins.property
    def end_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.'''
        result = self._values.get("end_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def start_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.'''
        result = self._values.get("start_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImagePushedAt(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImageRegistry",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEcrImageRegistry:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__39d578859960855097d9403a4701e176e343148cf4130cedbcb8340100c7fd1a)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImageRegistry(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImageRepositoryName",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEcrImageRepositoryName:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02213f4c05ff90637d9d6199cd8249e2aac0639306a1acaec7a98b7f4eaab032)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImageRepositoryName(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEcrImageTags",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaEcrImageTags:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9ffa07a7214b994a3b2b9dfd29091c1a42bbbbd8dfc01349a8bd7e4a1ad90420)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEcrImageTags(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEpssScore",
    jsii_struct_bases=[],
    name_mapping={
        "lower_inclusive": "lowerInclusive",
        "upper_inclusive": "upperInclusive",
    },
)
class Inspector2FilterFilterCriteriaEpssScore:
    def __init__(
        self,
        *,
        lower_inclusive: jsii.Number,
        upper_inclusive: jsii.Number,
    ) -> None:
        '''
        :param lower_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.
        :param upper_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e89e6c09594fbc6d5614e1fc76182a2d1db5953d3e2a0e0ce62fdd81a66db9ec)
            check_type(argname="argument lower_inclusive", value=lower_inclusive, expected_type=type_hints["lower_inclusive"])
            check_type(argname="argument upper_inclusive", value=upper_inclusive, expected_type=type_hints["upper_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "lower_inclusive": lower_inclusive,
            "upper_inclusive": upper_inclusive,
        }

    @builtins.property
    def lower_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.'''
        result = self._values.get("lower_inclusive")
        assert result is not None, "Required property 'lower_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def upper_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.'''
        result = self._values.get("upper_inclusive")
        assert result is not None, "Required property 'upper_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaEpssScore(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaEpssScoreList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEpssScoreList",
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
            type_hints = cached_type_hints(_typecheckingstub__df278edd4fe078d40b45726a6732d1146b2f9e59b5fb9edc884a743159f52476)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaEpssScoreOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__787ff2cb0f6cdf0142e6747ef0bf97e77591ee25a381a4993d4e7c567d8ba6da)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaEpssScoreOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEpssScore"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEpssScore"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEpssScore"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__09cc478250e55b670a74bb5f0fdbdb5e3c2c47c8103a0e53b444f67b8bb19331)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaEpssScoreOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaEpssScoreOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__8d1f6d1c6c6553795f705b534d3b5e77ca9a9a3919ca3e2cc0a35a213a28a477)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="lowerInclusiveInput")
    def lower_inclusive_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "lowerInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="upperInclusiveInput")
    def upper_inclusive_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "upperInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="lowerInclusive")
    def lower_inclusive(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "lowerInclusive"))

    @lower_inclusive.setter
    def lower_inclusive(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d3e98fd641a731e0deb3ae29c577c793de7c0b2c81a020568fb6059c80a6bc9b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "lowerInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="upperInclusive")
    def upper_inclusive(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "upperInclusive"))

    @upper_inclusive.setter
    def upper_inclusive(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c5d1ce9174ae4ca932315f82a6c5f359535ab5ddbe96e15721bf8542263991df)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "upperInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaEpssScore"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaEpssScore"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaEpssScore"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__97f65029ab39b2e65a8cf3a6da3d25229ed26fdffa0daf128aba0ded4c143cb7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaExploitAvailable",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaExploitAvailable:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__52818ac5c0eae7dc4fbb6b9429fc25533322fbce6257a9d1b52c76af3006cec3)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaExploitAvailable(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaFindingArn",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaFindingArn:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7ef13f567cf4ff2b53da6c8c5d45c8c636bd8f89cdb0969a41b28aea342e492e)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaFindingArn(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaFindingStatus",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaFindingStatus:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d4919eb372de016c8498dde9a0e77e4f0f403157679c6ffb5a8ac48d9b5055bd)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaFindingStatus(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaFindingType",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaFindingType:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__56163322df1039e4ea8cd7fd0c833f31e1ef2c578868073f8029cb5faa277f94)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaFindingType(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaFirstObservedAt",
    jsii_struct_bases=[],
    name_mapping={
        "end_inclusive": "endInclusive",
        "start_inclusive": "startInclusive",
    },
)
class Inspector2FilterFilterCriteriaFirstObservedAt:
    def __init__(
        self,
        *,
        end_inclusive: typing.Optional[builtins.str] = None,
        start_inclusive: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param end_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.
        :param start_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__315b1afe31cb63e98705dd6cf06c774103381e8702642d6f07977665534bd8b0)
            check_type(argname="argument end_inclusive", value=end_inclusive, expected_type=type_hints["end_inclusive"])
            check_type(argname="argument start_inclusive", value=start_inclusive, expected_type=type_hints["start_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if end_inclusive is not None:
            self._values["end_inclusive"] = end_inclusive
        if start_inclusive is not None:
            self._values["start_inclusive"] = start_inclusive

    @builtins.property
    def end_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.'''
        result = self._values.get("end_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def start_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.'''
        result = self._values.get("start_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaFirstObservedAt(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaFixAvailable",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaFixAvailable:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f06b536c66eb67c3aa5dbc2317b5e0e00714e1a27575f99822aa7bd31f5e159a)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaFixAvailable(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaInspectorScore",
    jsii_struct_bases=[],
    name_mapping={
        "lower_inclusive": "lowerInclusive",
        "upper_inclusive": "upperInclusive",
    },
)
class Inspector2FilterFilterCriteriaInspectorScore:
    def __init__(
        self,
        *,
        lower_inclusive: jsii.Number,
        upper_inclusive: jsii.Number,
    ) -> None:
        '''
        :param lower_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.
        :param upper_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__41abce6ab6b69538999f98f30fc928e88d143b0b133f5d2b2431ac6547e26522)
            check_type(argname="argument lower_inclusive", value=lower_inclusive, expected_type=type_hints["lower_inclusive"])
            check_type(argname="argument upper_inclusive", value=upper_inclusive, expected_type=type_hints["upper_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "lower_inclusive": lower_inclusive,
            "upper_inclusive": upper_inclusive,
        }

    @builtins.property
    def lower_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.'''
        result = self._values.get("lower_inclusive")
        assert result is not None, "Required property 'lower_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def upper_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.'''
        result = self._values.get("upper_inclusive")
        assert result is not None, "Required property 'upper_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaInspectorScore(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cd1453e9868a52c68da17972469864f5367abd28830c9542c5016affd0dedc64)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt",
    jsii_struct_bases=[],
    name_mapping={
        "end_inclusive": "endInclusive",
        "start_inclusive": "startInclusive",
    },
)
class Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt:
    def __init__(
        self,
        *,
        end_inclusive: typing.Optional[builtins.str] = None,
        start_inclusive: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param end_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.
        :param start_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6122d6f1f4d501973a022a7df339b84642896b8e9b1e6987cfe5dd4ff18b5729)
            check_type(argname="argument end_inclusive", value=end_inclusive, expected_type=type_hints["end_inclusive"])
            check_type(argname="argument start_inclusive", value=start_inclusive, expected_type=type_hints["start_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if end_inclusive is not None:
            self._values["end_inclusive"] = end_inclusive
        if start_inclusive is not None:
            self._values["start_inclusive"] = start_inclusive

    @builtins.property
    def end_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.'''
        result = self._values.get("end_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def start_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.'''
        result = self._values.get("start_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaLambdaFunctionLayers",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaLambdaFunctionLayers:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd67f4c491b7d3184e6851fab6ccf7687fec76c94e66d2fbbf58b310ae88fac7)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaLambdaFunctionLayers(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaLambdaFunctionName",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaLambdaFunctionName:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8dff295186f24130dbd7a2748eaf64e0f4e9d0f2bab495c218c2bfc56738605d)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaLambdaFunctionName(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaLambdaFunctionRuntime",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaLambdaFunctionRuntime:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__341848b8e9470595697f94b7820cc086019ea84a2cc347ccb0fa7839f9fd40ad)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaLambdaFunctionRuntime(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaLastObservedAt",
    jsii_struct_bases=[],
    name_mapping={
        "end_inclusive": "endInclusive",
        "start_inclusive": "startInclusive",
    },
)
class Inspector2FilterFilterCriteriaLastObservedAt:
    def __init__(
        self,
        *,
        end_inclusive: typing.Optional[builtins.str] = None,
        start_inclusive: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param end_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.
        :param start_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__531caa34e9ba06999c9b2f2bd1c7f5c609e18a52d223b78e62dc73145dea67a5)
            check_type(argname="argument end_inclusive", value=end_inclusive, expected_type=type_hints["end_inclusive"])
            check_type(argname="argument start_inclusive", value=start_inclusive, expected_type=type_hints["start_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if end_inclusive is not None:
            self._values["end_inclusive"] = end_inclusive
        if start_inclusive is not None:
            self._values["start_inclusive"] = start_inclusive

    @builtins.property
    def end_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.'''
        result = self._values.get("end_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def start_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.'''
        result = self._values.get("start_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaLastObservedAt(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaList",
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
            type_hints = cached_type_hints(_typecheckingstub__6231118a955015378e93bd1f39887f2ca7142ca547b27bc2a21988bb56dd920f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c275b0852aabc2271b70e66f3403f76dcf4ed0228a3ea7b664004b63f5076284)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteria"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteria"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteria"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__024e329d82e0ecca363269bd1edffa7f04d5ca7801083deaaf33d65e7a728782)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaNetworkProtocol",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaNetworkProtocol:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ac64c8f5197a9210e32c6007cebd16e55a4c847aea39a04a624d102196c3c508)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaNetworkProtocol(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__e9633606ef2c794aab44f1853ea5b8ce558048c3b54e42f9aac41ac85e53e54b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAwsAccountId")
    def put_aws_account_id(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaAwsAccountId", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f361bc88a9af8fa370395140788bbf84396c34207bcfaf79a649713cbfcddbd5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAwsAccountId", [value]))

    @jsii.member(jsii_name="putCodeRepositoryProjectName")
    def put_code_repository_project_name(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeRepositoryProjectName", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2ae11dbaa5ca5aeca71e34364f9aa033c16d8042be17c69ca8cd3401a97668f6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCodeRepositoryProjectName", [value]))

    @jsii.member(jsii_name="putCodeRepositoryProviderType")
    def put_code_repository_provider_type(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeRepositoryProviderType", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3f30ee1b4624bab262892448b1570b735a668f6096f02c017899dd5001c99e8a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCodeRepositoryProviderType", [value]))

    @jsii.member(jsii_name="putCodeVulnerabilityDetectorName")
    def put_code_vulnerability_detector_name(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__85a80fb2f2b56ec508f0a90b1291820fa36b1ca078c9af6f7c8465ac12cd6b87)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCodeVulnerabilityDetectorName", [value]))

    @jsii.member(jsii_name="putCodeVulnerabilityDetectorTags")
    def put_code_vulnerability_detector_tags(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cd3350310e8d8883b1aefbdc8ef2809700f3b5456b9d36808bdd9a9227b76254)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCodeVulnerabilityDetectorTags", [value]))

    @jsii.member(jsii_name="putCodeVulnerabilityFilePath")
    def put_code_vulnerability_file_path(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d9fec74406d724230ce17b05efade371fe181b3b855f5d0adcba97b59650e97f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCodeVulnerabilityFilePath", [value]))

    @jsii.member(jsii_name="putComponentId")
    def put_component_id(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaComponentId", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d2320026801d7eab997a22365075c03b9f8f8588f8157f0e1af6a49fbf56b9a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putComponentId", [value]))

    @jsii.member(jsii_name="putComponentType")
    def put_component_type(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaComponentType", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17e469e35723476e32053da1e39ab9e0349a5824addbd406bd53b21a347c0535)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putComponentType", [value]))

    @jsii.member(jsii_name="putEc2InstanceImageId")
    def put_ec2_instance_image_id(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEc2InstanceImageId", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aa6571943929c24f071d51249daf0da8dc542b5d56d7248e5d47c783150a93d4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEc2InstanceImageId", [value]))

    @jsii.member(jsii_name="putEc2InstanceSubnetId")
    def put_ec2_instance_subnet_id(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEc2InstanceSubnetId", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__227f75a3d1c70fbb9c37f9ab8f8103bb238ba14aa6d224d2ea14b198b783c65e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEc2InstanceSubnetId", [value]))

    @jsii.member(jsii_name="putEc2InstanceVpcId")
    def put_ec2_instance_vpc_id(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEc2InstanceVpcId", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ff1c4be6f49e14d967c1277265909d45cf4b95541660aa9eed998c6410532c29)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEc2InstanceVpcId", [value]))

    @jsii.member(jsii_name="putEcrImageArchitecture")
    def put_ecr_image_architecture(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageArchitecture", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fed0d44b486c45d472f60c212be8638e5d67de7a08be9f1feca7ba76bcb8fc3e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImageArchitecture", [value]))

    @jsii.member(jsii_name="putEcrImageHash")
    def put_ecr_image_hash(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageHash", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1c3d8680635b72a4f4d07fc76dd0bae7380dceea23517a6fcc6d379cb3bce1a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImageHash", [value]))

    @jsii.member(jsii_name="putEcrImageInUseCount")
    def put_ecr_image_in_use_count(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageInUseCount", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fda90d4202f8af49e1e4e114154ad005f9875e75320b113f04187474b6bc8371)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImageInUseCount", [value]))

    @jsii.member(jsii_name="putEcrImageLastInUseAt")
    def put_ecr_image_last_in_use_at(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageLastInUseAt", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fe192fc4d8303941ddd4a9e08606b96e4dd7fb0f7ba27f1ce554a43c925fd7fa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImageLastInUseAt", [value]))

    @jsii.member(jsii_name="putEcrImagePushedAt")
    def put_ecr_image_pushed_at(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImagePushedAt", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4608293959257b743e92cbbb0876aed2a192c05d395c8435ad5de28f4f5ca882)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImagePushedAt", [value]))

    @jsii.member(jsii_name="putEcrImageRegistry")
    def put_ecr_image_registry(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageRegistry", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b70e13db8a557e581095a68fd0f314859aa78e1d877f0c5f5cc0e0ce7c1f7853)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImageRegistry", [value]))

    @jsii.member(jsii_name="putEcrImageRepositoryName")
    def put_ecr_image_repository_name(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageRepositoryName", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9eacba15c795ce54b1bd262ecb63fccbb17ac604f3081a87288c875e6fb78eca)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImageRepositoryName", [value]))

    @jsii.member(jsii_name="putEcrImageTags")
    def put_ecr_image_tags(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEcrImageTags", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__780abd011a8a562552f6b951d4e510b165a79dbc0281bbe2a687a9396e592922)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEcrImageTags", [value]))

    @jsii.member(jsii_name="putEpssScore")
    def put_epss_score(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaEpssScore", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aea1301b3ed2b2c685cfcc17fd8d33652eba758a18e15e55e6f3d1352873336c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEpssScore", [value]))

    @jsii.member(jsii_name="putExploitAvailable")
    def put_exploit_available(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaExploitAvailable", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__23e011bf648908cbbeb7f0c8cd269fbaf6551303a7f438d826df11b5498e931a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putExploitAvailable", [value]))

    @jsii.member(jsii_name="putFindingArn")
    def put_finding_arn(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFindingArn", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__155b0ca3a5b66578983d3c54b9cfa827c5a3c1cbc4331727100c75fc58a4797d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFindingArn", [value]))

    @jsii.member(jsii_name="putFindingStatus")
    def put_finding_status(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFindingStatus", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3e9292beef40b13b28c85bc6d5f62f0e967883eeff60a16eca8ae26723ef9358)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFindingStatus", [value]))

    @jsii.member(jsii_name="putFindingType")
    def put_finding_type(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFindingType", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c08e90fa0520d638775312c8a1c8327d92f1054c853b2e35f45847749ad16a5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFindingType", [value]))

    @jsii.member(jsii_name="putFirstObservedAt")
    def put_first_observed_at(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFirstObservedAt", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f0d98c7c26370a873d9aab69c37a11f8ffcd26291fb75dd0f07d95e42f1b4b51)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFirstObservedAt", [value]))

    @jsii.member(jsii_name="putFixAvailable")
    def put_fix_available(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaFixAvailable", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a015102921d7312541f5bec81cdfcc0293d91fe6f939517eacc7781df91ba9e2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFixAvailable", [value]))

    @jsii.member(jsii_name="putInspectorScore")
    def put_inspector_score(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaInspectorScore", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a6654c9edda39ac9150b1120ddc5b5b5d0d4d28bd062cbad43708e761b2116de)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putInspectorScore", [value]))

    @jsii.member(jsii_name="putLambdaFunctionExecutionRoleArn")
    def put_lambda_function_execution_role_arn(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9f25cbb3000e17d2056d69a26e0843a43b19bea0d4a7fd072a92217b7ccd203a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLambdaFunctionExecutionRoleArn", [value]))

    @jsii.member(jsii_name="putLambdaFunctionLastModifiedAt")
    def put_lambda_function_last_modified_at(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a7172920b8578b4940a42b13f719e746f8b435297e504577ddcff6e3c3b5ef55)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLambdaFunctionLastModifiedAt", [value]))

    @jsii.member(jsii_name="putLambdaFunctionLayers")
    def put_lambda_function_layers(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionLayers", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__951a64cc39243f33f07d4a175ef583cc35121e066883e9133262dfc36a57378d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLambdaFunctionLayers", [value]))

    @jsii.member(jsii_name="putLambdaFunctionName")
    def put_lambda_function_name(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionName", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b68dc92aaa6ac9c620ff36c81e52b5997e55c020a7cb1b77904e9e1cff73bbe4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLambdaFunctionName", [value]))

    @jsii.member(jsii_name="putLambdaFunctionRuntime")
    def put_lambda_function_runtime(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLambdaFunctionRuntime", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4b01ee2d7c80502194ca83cee09249c651151a21965df11c4b2254c7075cdfd6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLambdaFunctionRuntime", [value]))

    @jsii.member(jsii_name="putLastObservedAt")
    def put_last_observed_at(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaLastObservedAt", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dd74dbc4866a18407a44004660b1594bba9a621df535ea410e722e3077ad6951)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putLastObservedAt", [value]))

    @jsii.member(jsii_name="putNetworkProtocol")
    def put_network_protocol(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaNetworkProtocol", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3dd7a2c7e6a6f3aa11c8083f21243171fa1632d7ccd2fd3b5cb0e519298495ff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putNetworkProtocol", [value]))

    @jsii.member(jsii_name="putPortRange")
    def put_port_range(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaPortRange", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8972812153b0deb98be2b45536694d5f23780233f2e7ad61dda588fb88db2d45)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPortRange", [value]))

    @jsii.member(jsii_name="putRelatedVulnerabilities")
    def put_related_vulnerabilities(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaRelatedVulnerabilities", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__afbceaae184ade891f0193d9988807bb834a3c0220912b59c9fd7953c4a4f814)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRelatedVulnerabilities", [value]))

    @jsii.member(jsii_name="putResourceId")
    def put_resource_id(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaResourceId", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6c05b65e36876010e82dff52677e5a4e98ae851e2fdd9dcde4abc20452ea353d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putResourceId", [value]))

    @jsii.member(jsii_name="putResourceTags")
    def put_resource_tags(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaResourceTags", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d7b6b5934a29167404415a5df313c64b0a3176fbcf0110c18f3b3aa8c090ffd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putResourceTags", [value]))

    @jsii.member(jsii_name="putResourceType")
    def put_resource_type(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaResourceType", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2ea74865e0408ad41ad812e1977e405906b68b806bdaa9af261a9611ec2e731e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putResourceType", [value]))

    @jsii.member(jsii_name="putSeverity")
    def put_severity(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaSeverity", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__31d600ab8ccb4f2b191b4b622c80bca597035e6a5340856204250d0f1c4d6db7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSeverity", [value]))

    @jsii.member(jsii_name="putTitle")
    def put_title(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaTitle", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0302b2e027a4feedca4e5f569e478cba0c438dd165f6c07811517b039bb3504e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTitle", [value]))

    @jsii.member(jsii_name="putUpdatedAt")
    def put_updated_at(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaUpdatedAt", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e2f48e4781b886681335db0e78f5da4eeaa2370bd9f67521479ef410f496e361)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putUpdatedAt", [value]))

    @jsii.member(jsii_name="putVendorSeverity")
    def put_vendor_severity(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVendorSeverity", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__99ee959b4abd902b09499817887d97588cbb841f7ec83e5dce872724346efeb3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVendorSeverity", [value]))

    @jsii.member(jsii_name="putVulnerabilityId")
    def put_vulnerability_id(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerabilityId", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b9bab354aeb414155210b441f3f8acea0ef4217484282e7a1211f58504b726c4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVulnerabilityId", [value]))

    @jsii.member(jsii_name="putVulnerabilitySource")
    def put_vulnerability_source(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerabilitySource", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__094a6899e9d5c45ae94b26f4227573f6f15137af77c02a4f5da95fcdb195704b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVulnerabilitySource", [value]))

    @jsii.member(jsii_name="putVulnerablePackages")
    def put_vulnerable_packages(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackages", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8038b9ba7da38e7ddde4dafcdb831f23a4d1dba9cd29c7976339b53376e33578)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVulnerablePackages", [value]))

    @jsii.member(jsii_name="resetAwsAccountId")
    def reset_aws_account_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAwsAccountId", []))

    @jsii.member(jsii_name="resetCodeRepositoryProjectName")
    def reset_code_repository_project_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCodeRepositoryProjectName", []))

    @jsii.member(jsii_name="resetCodeRepositoryProviderType")
    def reset_code_repository_provider_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCodeRepositoryProviderType", []))

    @jsii.member(jsii_name="resetCodeVulnerabilityDetectorName")
    def reset_code_vulnerability_detector_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCodeVulnerabilityDetectorName", []))

    @jsii.member(jsii_name="resetCodeVulnerabilityDetectorTags")
    def reset_code_vulnerability_detector_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCodeVulnerabilityDetectorTags", []))

    @jsii.member(jsii_name="resetCodeVulnerabilityFilePath")
    def reset_code_vulnerability_file_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCodeVulnerabilityFilePath", []))

    @jsii.member(jsii_name="resetComponentId")
    def reset_component_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetComponentId", []))

    @jsii.member(jsii_name="resetComponentType")
    def reset_component_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetComponentType", []))

    @jsii.member(jsii_name="resetEc2InstanceImageId")
    def reset_ec2_instance_image_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEc2InstanceImageId", []))

    @jsii.member(jsii_name="resetEc2InstanceSubnetId")
    def reset_ec2_instance_subnet_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEc2InstanceSubnetId", []))

    @jsii.member(jsii_name="resetEc2InstanceVpcId")
    def reset_ec2_instance_vpc_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEc2InstanceVpcId", []))

    @jsii.member(jsii_name="resetEcrImageArchitecture")
    def reset_ecr_image_architecture(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImageArchitecture", []))

    @jsii.member(jsii_name="resetEcrImageHash")
    def reset_ecr_image_hash(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImageHash", []))

    @jsii.member(jsii_name="resetEcrImageInUseCount")
    def reset_ecr_image_in_use_count(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImageInUseCount", []))

    @jsii.member(jsii_name="resetEcrImageLastInUseAt")
    def reset_ecr_image_last_in_use_at(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImageLastInUseAt", []))

    @jsii.member(jsii_name="resetEcrImagePushedAt")
    def reset_ecr_image_pushed_at(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImagePushedAt", []))

    @jsii.member(jsii_name="resetEcrImageRegistry")
    def reset_ecr_image_registry(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImageRegistry", []))

    @jsii.member(jsii_name="resetEcrImageRepositoryName")
    def reset_ecr_image_repository_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImageRepositoryName", []))

    @jsii.member(jsii_name="resetEcrImageTags")
    def reset_ecr_image_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEcrImageTags", []))

    @jsii.member(jsii_name="resetEpssScore")
    def reset_epss_score(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEpssScore", []))

    @jsii.member(jsii_name="resetExploitAvailable")
    def reset_exploit_available(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetExploitAvailable", []))

    @jsii.member(jsii_name="resetFindingArn")
    def reset_finding_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFindingArn", []))

    @jsii.member(jsii_name="resetFindingStatus")
    def reset_finding_status(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFindingStatus", []))

    @jsii.member(jsii_name="resetFindingType")
    def reset_finding_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFindingType", []))

    @jsii.member(jsii_name="resetFirstObservedAt")
    def reset_first_observed_at(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFirstObservedAt", []))

    @jsii.member(jsii_name="resetFixAvailable")
    def reset_fix_available(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFixAvailable", []))

    @jsii.member(jsii_name="resetInspectorScore")
    def reset_inspector_score(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetInspectorScore", []))

    @jsii.member(jsii_name="resetLambdaFunctionExecutionRoleArn")
    def reset_lambda_function_execution_role_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLambdaFunctionExecutionRoleArn", []))

    @jsii.member(jsii_name="resetLambdaFunctionLastModifiedAt")
    def reset_lambda_function_last_modified_at(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLambdaFunctionLastModifiedAt", []))

    @jsii.member(jsii_name="resetLambdaFunctionLayers")
    def reset_lambda_function_layers(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLambdaFunctionLayers", []))

    @jsii.member(jsii_name="resetLambdaFunctionName")
    def reset_lambda_function_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLambdaFunctionName", []))

    @jsii.member(jsii_name="resetLambdaFunctionRuntime")
    def reset_lambda_function_runtime(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLambdaFunctionRuntime", []))

    @jsii.member(jsii_name="resetLastObservedAt")
    def reset_last_observed_at(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetLastObservedAt", []))

    @jsii.member(jsii_name="resetNetworkProtocol")
    def reset_network_protocol(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNetworkProtocol", []))

    @jsii.member(jsii_name="resetPortRange")
    def reset_port_range(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPortRange", []))

    @jsii.member(jsii_name="resetRelatedVulnerabilities")
    def reset_related_vulnerabilities(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRelatedVulnerabilities", []))

    @jsii.member(jsii_name="resetResourceId")
    def reset_resource_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetResourceId", []))

    @jsii.member(jsii_name="resetResourceTags")
    def reset_resource_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetResourceTags", []))

    @jsii.member(jsii_name="resetResourceType")
    def reset_resource_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetResourceType", []))

    @jsii.member(jsii_name="resetSeverity")
    def reset_severity(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSeverity", []))

    @jsii.member(jsii_name="resetTitle")
    def reset_title(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTitle", []))

    @jsii.member(jsii_name="resetUpdatedAt")
    def reset_updated_at(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUpdatedAt", []))

    @jsii.member(jsii_name="resetVendorSeverity")
    def reset_vendor_severity(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVendorSeverity", []))

    @jsii.member(jsii_name="resetVulnerabilityId")
    def reset_vulnerability_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVulnerabilityId", []))

    @jsii.member(jsii_name="resetVulnerabilitySource")
    def reset_vulnerability_source(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVulnerabilitySource", []))

    @jsii.member(jsii_name="resetVulnerablePackages")
    def reset_vulnerable_packages(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVulnerablePackages", []))

    @builtins.property
    @jsii.member(jsii_name="awsAccountId")
    def aws_account_id(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "awsAccountId"))

    @builtins.property
    @jsii.member(jsii_name="codeRepositoryProjectName")
    def code_repository_project_name(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "codeRepositoryProjectName"))

    @builtins.property
    @jsii.member(jsii_name="codeRepositoryProviderType")
    def code_repository_provider_type(
        self,
    ) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "codeRepositoryProviderType"))

    @builtins.property
    @jsii.member(jsii_name="codeVulnerabilityDetectorName")
    def code_vulnerability_detector_name(
        self,
    ) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "codeVulnerabilityDetectorName"))

    @builtins.property
    @jsii.member(jsii_name="codeVulnerabilityDetectorTags")
    def code_vulnerability_detector_tags(
        self,
    ) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "codeVulnerabilityDetectorTags"))

    @builtins.property
    @jsii.member(jsii_name="codeVulnerabilityFilePath")
    def code_vulnerability_file_path(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "codeVulnerabilityFilePath"))

    @builtins.property
    @jsii.member(jsii_name="componentId")
    def component_id(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "componentId"))

    @builtins.property
    @jsii.member(jsii_name="componentType")
    def component_type(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "componentType"))

    @builtins.property
    @jsii.member(jsii_name="ec2InstanceImageId")
    def ec2_instance_image_id(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ec2InstanceImageId"))

    @builtins.property
    @jsii.member(jsii_name="ec2InstanceSubnetId")
    def ec2_instance_subnet_id(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ec2InstanceSubnetId"))

    @builtins.property
    @jsii.member(jsii_name="ec2InstanceVpcId")
    def ec2_instance_vpc_id(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ec2InstanceVpcId"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageArchitecture")
    def ecr_image_architecture(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ecrImageArchitecture"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageHash")
    def ecr_image_hash(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ecrImageHash"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageInUseCount")
    def ecr_image_in_use_count(self) -> "Inspector2FilterFilterCriteriaEpssScoreList":
        return typing.cast("Inspector2FilterFilterCriteriaEpssScoreList", jsii.get(self, "ecrImageInUseCount"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageLastInUseAt")
    def ecr_image_last_in_use_at(self) -> "Inspector2FilterFilterCriteriaUpdatedAtList":
        return typing.cast("Inspector2FilterFilterCriteriaUpdatedAtList", jsii.get(self, "ecrImageLastInUseAt"))

    @builtins.property
    @jsii.member(jsii_name="ecrImagePushedAt")
    def ecr_image_pushed_at(self) -> "Inspector2FilterFilterCriteriaUpdatedAtList":
        return typing.cast("Inspector2FilterFilterCriteriaUpdatedAtList", jsii.get(self, "ecrImagePushedAt"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageRegistry")
    def ecr_image_registry(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ecrImageRegistry"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageRepositoryName")
    def ecr_image_repository_name(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ecrImageRepositoryName"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageTags")
    def ecr_image_tags(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "ecrImageTags"))

    @builtins.property
    @jsii.member(jsii_name="epssScore")
    def epss_score(self) -> "Inspector2FilterFilterCriteriaEpssScoreList":
        return typing.cast("Inspector2FilterFilterCriteriaEpssScoreList", jsii.get(self, "epssScore"))

    @builtins.property
    @jsii.member(jsii_name="exploitAvailable")
    def exploit_available(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "exploitAvailable"))

    @builtins.property
    @jsii.member(jsii_name="findingArn")
    def finding_arn(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "findingArn"))

    @builtins.property
    @jsii.member(jsii_name="findingStatus")
    def finding_status(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "findingStatus"))

    @builtins.property
    @jsii.member(jsii_name="findingType")
    def finding_type(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "findingType"))

    @builtins.property
    @jsii.member(jsii_name="firstObservedAt")
    def first_observed_at(self) -> "Inspector2FilterFilterCriteriaUpdatedAtList":
        return typing.cast("Inspector2FilterFilterCriteriaUpdatedAtList", jsii.get(self, "firstObservedAt"))

    @builtins.property
    @jsii.member(jsii_name="fixAvailable")
    def fix_available(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "fixAvailable"))

    @builtins.property
    @jsii.member(jsii_name="inspectorScore")
    def inspector_score(self) -> "Inspector2FilterFilterCriteriaEpssScoreList":
        return typing.cast("Inspector2FilterFilterCriteriaEpssScoreList", jsii.get(self, "inspectorScore"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionExecutionRoleArn")
    def lambda_function_execution_role_arn(
        self,
    ) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "lambdaFunctionExecutionRoleArn"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionLastModifiedAt")
    def lambda_function_last_modified_at(
        self,
    ) -> "Inspector2FilterFilterCriteriaUpdatedAtList":
        return typing.cast("Inspector2FilterFilterCriteriaUpdatedAtList", jsii.get(self, "lambdaFunctionLastModifiedAt"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionLayers")
    def lambda_function_layers(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "lambdaFunctionLayers"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionName")
    def lambda_function_name(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "lambdaFunctionName"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionRuntime")
    def lambda_function_runtime(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "lambdaFunctionRuntime"))

    @builtins.property
    @jsii.member(jsii_name="lastObservedAt")
    def last_observed_at(self) -> "Inspector2FilterFilterCriteriaUpdatedAtList":
        return typing.cast("Inspector2FilterFilterCriteriaUpdatedAtList", jsii.get(self, "lastObservedAt"))

    @builtins.property
    @jsii.member(jsii_name="networkProtocol")
    def network_protocol(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "networkProtocol"))

    @builtins.property
    @jsii.member(jsii_name="portRange")
    def port_range(self) -> "Inspector2FilterFilterCriteriaPortRangeList":
        return typing.cast("Inspector2FilterFilterCriteriaPortRangeList", jsii.get(self, "portRange"))

    @builtins.property
    @jsii.member(jsii_name="relatedVulnerabilities")
    def related_vulnerabilities(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "relatedVulnerabilities"))

    @builtins.property
    @jsii.member(jsii_name="resourceId")
    def resource_id(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "resourceId"))

    @builtins.property
    @jsii.member(jsii_name="resourceTags")
    def resource_tags(self) -> "Inspector2FilterFilterCriteriaResourceTagsList":
        return typing.cast("Inspector2FilterFilterCriteriaResourceTagsList", jsii.get(self, "resourceTags"))

    @builtins.property
    @jsii.member(jsii_name="resourceType")
    def resource_type(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "resourceType"))

    @builtins.property
    @jsii.member(jsii_name="severity")
    def severity(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "severity"))

    @builtins.property
    @jsii.member(jsii_name="title")
    def title(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "title"))

    @builtins.property
    @jsii.member(jsii_name="updatedAt")
    def updated_at(self) -> "Inspector2FilterFilterCriteriaUpdatedAtList":
        return typing.cast("Inspector2FilterFilterCriteriaUpdatedAtList", jsii.get(self, "updatedAt"))

    @builtins.property
    @jsii.member(jsii_name="vendorSeverity")
    def vendor_severity(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "vendorSeverity"))

    @builtins.property
    @jsii.member(jsii_name="vulnerabilityId")
    def vulnerability_id(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "vulnerabilityId"))

    @builtins.property
    @jsii.member(jsii_name="vulnerabilitySource")
    def vulnerability_source(self) -> "Inspector2FilterFilterCriteriaTitleList":
        return typing.cast("Inspector2FilterFilterCriteriaTitleList", jsii.get(self, "vulnerabilitySource"))

    @builtins.property
    @jsii.member(jsii_name="vulnerablePackages")
    def vulnerable_packages(
        self,
    ) -> "Inspector2FilterFilterCriteriaVulnerablePackagesList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesList", jsii.get(self, "vulnerablePackages"))

    @builtins.property
    @jsii.member(jsii_name="awsAccountIdInput")
    def aws_account_id_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaAwsAccountId"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaAwsAccountId"]]], jsii.get(self, "awsAccountIdInput"))

    @builtins.property
    @jsii.member(jsii_name="codeRepositoryProjectNameInput")
    def code_repository_project_name_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProjectName"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProjectName"]]], jsii.get(self, "codeRepositoryProjectNameInput"))

    @builtins.property
    @jsii.member(jsii_name="codeRepositoryProviderTypeInput")
    def code_repository_provider_type_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProviderType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeRepositoryProviderType"]]], jsii.get(self, "codeRepositoryProviderTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="codeVulnerabilityDetectorNameInput")
    def code_vulnerability_detector_name_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName"]]], jsii.get(self, "codeVulnerabilityDetectorNameInput"))

    @builtins.property
    @jsii.member(jsii_name="codeVulnerabilityDetectorTagsInput")
    def code_vulnerability_detector_tags_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags"]]], jsii.get(self, "codeVulnerabilityDetectorTagsInput"))

    @builtins.property
    @jsii.member(jsii_name="codeVulnerabilityFilePathInput")
    def code_vulnerability_file_path_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath"]]], jsii.get(self, "codeVulnerabilityFilePathInput"))

    @builtins.property
    @jsii.member(jsii_name="componentIdInput")
    def component_id_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentId"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentId"]]], jsii.get(self, "componentIdInput"))

    @builtins.property
    @jsii.member(jsii_name="componentTypeInput")
    def component_type_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaComponentType"]]], jsii.get(self, "componentTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="ec2InstanceImageIdInput")
    def ec2_instance_image_id_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceImageId"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceImageId"]]], jsii.get(self, "ec2InstanceImageIdInput"))

    @builtins.property
    @jsii.member(jsii_name="ec2InstanceSubnetIdInput")
    def ec2_instance_subnet_id_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceSubnetId"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceSubnetId"]]], jsii.get(self, "ec2InstanceSubnetIdInput"))

    @builtins.property
    @jsii.member(jsii_name="ec2InstanceVpcIdInput")
    def ec2_instance_vpc_id_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceVpcId"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEc2InstanceVpcId"]]], jsii.get(self, "ec2InstanceVpcIdInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageArchitectureInput")
    def ecr_image_architecture_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageArchitecture"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageArchitecture"]]], jsii.get(self, "ecrImageArchitectureInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageHashInput")
    def ecr_image_hash_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageHash"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageHash"]]], jsii.get(self, "ecrImageHashInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageInUseCountInput")
    def ecr_image_in_use_count_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageInUseCount"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageInUseCount"]]], jsii.get(self, "ecrImageInUseCountInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageLastInUseAtInput")
    def ecr_image_last_in_use_at_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageLastInUseAt"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageLastInUseAt"]]], jsii.get(self, "ecrImageLastInUseAtInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImagePushedAtInput")
    def ecr_image_pushed_at_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImagePushedAt"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImagePushedAt"]]], jsii.get(self, "ecrImagePushedAtInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageRegistryInput")
    def ecr_image_registry_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRegistry"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRegistry"]]], jsii.get(self, "ecrImageRegistryInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageRepositoryNameInput")
    def ecr_image_repository_name_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRepositoryName"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageRepositoryName"]]], jsii.get(self, "ecrImageRepositoryNameInput"))

    @builtins.property
    @jsii.member(jsii_name="ecrImageTagsInput")
    def ecr_image_tags_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageTags"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEcrImageTags"]]], jsii.get(self, "ecrImageTagsInput"))

    @builtins.property
    @jsii.member(jsii_name="epssScoreInput")
    def epss_score_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEpssScore"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaEpssScore"]]], jsii.get(self, "epssScoreInput"))

    @builtins.property
    @jsii.member(jsii_name="exploitAvailableInput")
    def exploit_available_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaExploitAvailable"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaExploitAvailable"]]], jsii.get(self, "exploitAvailableInput"))

    @builtins.property
    @jsii.member(jsii_name="findingArnInput")
    def finding_arn_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingArn"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingArn"]]], jsii.get(self, "findingArnInput"))

    @builtins.property
    @jsii.member(jsii_name="findingStatusInput")
    def finding_status_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingStatus"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingStatus"]]], jsii.get(self, "findingStatusInput"))

    @builtins.property
    @jsii.member(jsii_name="findingTypeInput")
    def finding_type_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFindingType"]]], jsii.get(self, "findingTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="firstObservedAtInput")
    def first_observed_at_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFirstObservedAt"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFirstObservedAt"]]], jsii.get(self, "firstObservedAtInput"))

    @builtins.property
    @jsii.member(jsii_name="fixAvailableInput")
    def fix_available_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFixAvailable"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaFixAvailable"]]], jsii.get(self, "fixAvailableInput"))

    @builtins.property
    @jsii.member(jsii_name="inspectorScoreInput")
    def inspector_score_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaInspectorScore"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaInspectorScore"]]], jsii.get(self, "inspectorScoreInput"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionExecutionRoleArnInput")
    def lambda_function_execution_role_arn_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn"]]], jsii.get(self, "lambdaFunctionExecutionRoleArnInput"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionLastModifiedAtInput")
    def lambda_function_last_modified_at_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt"]]], jsii.get(self, "lambdaFunctionLastModifiedAtInput"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionLayersInput")
    def lambda_function_layers_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLayers"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionLayers"]]], jsii.get(self, "lambdaFunctionLayersInput"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionNameInput")
    def lambda_function_name_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionName"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionName"]]], jsii.get(self, "lambdaFunctionNameInput"))

    @builtins.property
    @jsii.member(jsii_name="lambdaFunctionRuntimeInput")
    def lambda_function_runtime_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionRuntime"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLambdaFunctionRuntime"]]], jsii.get(self, "lambdaFunctionRuntimeInput"))

    @builtins.property
    @jsii.member(jsii_name="lastObservedAtInput")
    def last_observed_at_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLastObservedAt"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaLastObservedAt"]]], jsii.get(self, "lastObservedAtInput"))

    @builtins.property
    @jsii.member(jsii_name="networkProtocolInput")
    def network_protocol_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaNetworkProtocol"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaNetworkProtocol"]]], jsii.get(self, "networkProtocolInput"))

    @builtins.property
    @jsii.member(jsii_name="portRangeInput")
    def port_range_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaPortRange"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaPortRange"]]], jsii.get(self, "portRangeInput"))

    @builtins.property
    @jsii.member(jsii_name="relatedVulnerabilitiesInput")
    def related_vulnerabilities_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaRelatedVulnerabilities"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaRelatedVulnerabilities"]]], jsii.get(self, "relatedVulnerabilitiesInput"))

    @builtins.property
    @jsii.member(jsii_name="resourceIdInput")
    def resource_id_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceId"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceId"]]], jsii.get(self, "resourceIdInput"))

    @builtins.property
    @jsii.member(jsii_name="resourceTagsInput")
    def resource_tags_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceTags"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceTags"]]], jsii.get(self, "resourceTagsInput"))

    @builtins.property
    @jsii.member(jsii_name="resourceTypeInput")
    def resource_type_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceType"]]], jsii.get(self, "resourceTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="severityInput")
    def severity_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaSeverity"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaSeverity"]]], jsii.get(self, "severityInput"))

    @builtins.property
    @jsii.member(jsii_name="titleInput")
    def title_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaTitle"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaTitle"]]], jsii.get(self, "titleInput"))

    @builtins.property
    @jsii.member(jsii_name="updatedAtInput")
    def updated_at_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaUpdatedAt"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaUpdatedAt"]]], jsii.get(self, "updatedAtInput"))

    @builtins.property
    @jsii.member(jsii_name="vendorSeverityInput")
    def vendor_severity_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVendorSeverity"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVendorSeverity"]]], jsii.get(self, "vendorSeverityInput"))

    @builtins.property
    @jsii.member(jsii_name="vulnerabilityIdInput")
    def vulnerability_id_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilityId"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilityId"]]], jsii.get(self, "vulnerabilityIdInput"))

    @builtins.property
    @jsii.member(jsii_name="vulnerabilitySourceInput")
    def vulnerability_source_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilitySource"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerabilitySource"]]], jsii.get(self, "vulnerabilitySourceInput"))

    @builtins.property
    @jsii.member(jsii_name="vulnerablePackagesInput")
    def vulnerable_packages_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackages"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackages"]]], jsii.get(self, "vulnerablePackagesInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteria"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteria"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteria"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4d00f1e03d2124aaf96a3f379036fab181f3fe8d7de76ffac5a9461c06221585)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaPortRange",
    jsii_struct_bases=[],
    name_mapping={
        "begin_inclusive": "beginInclusive",
        "end_inclusive": "endInclusive",
    },
)
class Inspector2FilterFilterCriteriaPortRange:
    def __init__(
        self,
        *,
        begin_inclusive: jsii.Number,
        end_inclusive: jsii.Number,
    ) -> None:
        '''
        :param begin_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#begin_inclusive Inspector2Filter#begin_inclusive}.
        :param end_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f81d8b8f364d6df8b9856e76446e731a85137f127477150d88ea0fe81e34be93)
            check_type(argname="argument begin_inclusive", value=begin_inclusive, expected_type=type_hints["begin_inclusive"])
            check_type(argname="argument end_inclusive", value=end_inclusive, expected_type=type_hints["end_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "begin_inclusive": begin_inclusive,
            "end_inclusive": end_inclusive,
        }

    @builtins.property
    def begin_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#begin_inclusive Inspector2Filter#begin_inclusive}.'''
        result = self._values.get("begin_inclusive")
        assert result is not None, "Required property 'begin_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def end_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.'''
        result = self._values.get("end_inclusive")
        assert result is not None, "Required property 'end_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaPortRange(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaPortRangeList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaPortRangeList",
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
            type_hints = cached_type_hints(_typecheckingstub__b905476fc243fb9243ae923f3ec482e75f8e4e87e01c4ddbbaa1558f28f21d10)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaPortRangeOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__85551c952246ec9f82f1736940f9ec3a935ec161f8880763b8c73d53a8300416)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaPortRangeOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaPortRange"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaPortRange"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaPortRange"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dab15c7192fcc08c0f867a9315198d060157a3cdb277422fa9aab8d1f60feb27)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaPortRangeOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaPortRangeOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1de964a3da15e87c4ce029fa576074333ef37565caa68d804123729b1b75e2ad)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="beginInclusiveInput")
    def begin_inclusive_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "beginInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="endInclusiveInput")
    def end_inclusive_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "endInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="beginInclusive")
    def begin_inclusive(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "beginInclusive"))

    @begin_inclusive.setter
    def begin_inclusive(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__598994dd1112fac60c38739ca7964f69f30cbf942ee095542e0a74b4eb7be452)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "beginInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="endInclusive")
    def end_inclusive(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "endInclusive"))

    @end_inclusive.setter
    def end_inclusive(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__924a5963ad67b0d557eaae7b4a3ebaa19844264af16c3de36b4224e7e7dc9aa7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "endInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaPortRange"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaPortRange"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaPortRange"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a215f85302e0fa6f75c39e83e7e85ca03c3dd678afe981bc8f5f9a899f4be028)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaRelatedVulnerabilities",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaRelatedVulnerabilities:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__758b68ec0564417b2ee2ec71120e280c18cb1e6ae77f9d3299353972dd933cb2)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaRelatedVulnerabilities(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaResourceId",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaResourceId:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f738d4b686f2b398e9a080a3d272233e13055a388b065f64c869398d44416c31)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaResourceId(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaResourceTags",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "key": "key", "value": "value"},
)
class Inspector2FilterFilterCriteriaResourceTags:
    def __init__(
        self,
        *,
        comparison: builtins.str,
        key: builtins.str,
        value: builtins.str,
    ) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param key: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#key Inspector2Filter#key}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1124cb6aa72bc51aec21000e5007f7daab16b68c1dafeefbb91b8f21fb02e30e)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument key", value=key, expected_type=type_hints["key"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "key": key,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def key(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#key Inspector2Filter#key}.'''
        result = self._values.get("key")
        assert result is not None, "Required property 'key' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaResourceTags(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaResourceTagsList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaResourceTagsList",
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
            type_hints = cached_type_hints(_typecheckingstub__70e9ea2769bff34fcc6cdca7e73a8f4df14cbe887eccdb74f4ee03843f58e0b7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaResourceTagsOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__416ba811cc787934e37ef535400100075b23d43b25474b01daffe1e923ffc4cc)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaResourceTagsOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceTags"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceTags"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaResourceTags"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aad7d25773c8f4057f8d7debf290cc1a750a08694521dc7607ab1effeeca641e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaResourceTagsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaResourceTagsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__c9404a4006a41e1464d38c2e1eeea840e948d8f532c072f3dc6542b6558a885a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="comparisonInput")
    def comparison_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "comparisonInput"))

    @builtins.property
    @jsii.member(jsii_name="keyInput")
    def key_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "keyInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="comparison")
    def comparison(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "comparison"))

    @comparison.setter
    def comparison(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b167b1f3537482f0f07bd603dacb7bdfd297fc166319c6aad2f57e7b9bdf4dca)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "comparison", value)

    @builtins.property
    @jsii.member(jsii_name="key")
    def key(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "key"))

    @key.setter
    def key(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d480b82646b4e3b1d64c40cdb331c4b611cd318ed9c3529994eebe4ce8dfdffa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "key", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "value"))

    @value.setter
    def value(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0683410ee68394ddde54b87196cba53d0a4409546103f843a76cb8ab7af426ba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaResourceTags"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaResourceTags"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaResourceTags"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8bc56eaf105e809650135252a51e62442698818d8a6ae97a7881e5a1129f8658)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaResourceType",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaResourceType:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__31d4940fc1572d4407c8f85fe91f7af263ac00bcdbce244031d59ac3d5b72223)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaResourceType(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaSeverity",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaSeverity:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aa9ccc103fb9e25982fa5c562ced018ee06cc679fca6afa673d8200ae76865a7)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaSeverity(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaTitle",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaTitle:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5f3a694da1e5c99643e53547ba0e8a5ec52dc70fb3fb358fed035f6ab4987482)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaTitle(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaTitleList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaTitleList",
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
            type_hints = cached_type_hints(_typecheckingstub__6d2f113ec6c112ee0040fdfc6882fdaa55c1fa78286b1a43258dfa92d83d5661)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaTitleOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__16f93f5287985d5495b6fc0547b6ac15ce64c6da00100930cf777923c14734c5)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaTitleOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaTitle"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaTitle"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaTitle"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e3e92f5da664730517532b66deaf2bd828c643c82a4c7305a77e0d5272ebadbc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaTitleOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaTitleOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__28f0ed21b5db76e1e11b3535458b1668d705c5ea4853437a2b7b806a1df43b71)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="comparisonInput")
    def comparison_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "comparisonInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="comparison")
    def comparison(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "comparison"))

    @comparison.setter
    def comparison(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5f734fe01043f50d16624fa4d8633f3236946a8e8b5141c96e62f6a83f7b7da9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "comparison", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "value"))

    @value.setter
    def value(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6091ec17f755e284e4b4b45152b147d703a5e3a80f60f1f7a0c1a8b776e102df)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaTitle"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaTitle"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaTitle"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__811ea2aa059d702165bf64db3b046c3614d54316473a4d6674a6810538073180)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaUpdatedAt",
    jsii_struct_bases=[],
    name_mapping={
        "end_inclusive": "endInclusive",
        "start_inclusive": "startInclusive",
    },
)
class Inspector2FilterFilterCriteriaUpdatedAt:
    def __init__(
        self,
        *,
        end_inclusive: typing.Optional[builtins.str] = None,
        start_inclusive: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param end_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.
        :param start_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__589b14641570121b06a6e0158efc72a2b482f590b1a07967f9435b24bda1c7fd)
            check_type(argname="argument end_inclusive", value=end_inclusive, expected_type=type_hints["end_inclusive"])
            check_type(argname="argument start_inclusive", value=start_inclusive, expected_type=type_hints["start_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if end_inclusive is not None:
            self._values["end_inclusive"] = end_inclusive
        if start_inclusive is not None:
            self._values["start_inclusive"] = start_inclusive

    @builtins.property
    def end_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#end_inclusive Inspector2Filter#end_inclusive}.'''
        result = self._values.get("end_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def start_inclusive(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#start_inclusive Inspector2Filter#start_inclusive}.'''
        result = self._values.get("start_inclusive")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaUpdatedAt(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaUpdatedAtList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaUpdatedAtList",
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
            type_hints = cached_type_hints(_typecheckingstub__37ed73ab97e8b802b9443c51304e606b9ff16bbc35115122e82f82e5df1f1d42)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaUpdatedAtOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fa7f9d091aaf10aa96a5595e02652b368be018e64a845565055c2c958581cf60)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaUpdatedAtOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaUpdatedAt"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaUpdatedAt"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaUpdatedAt"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3add94c4e50469d4350ebcda0c7aa54d5126986c0caaba19eb17e59538d256c7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaUpdatedAtOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaUpdatedAtOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__93beca0a2211fe29f305281553bf85585e42501b8aac982030846680ea25f281)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetEndInclusive")
    def reset_end_inclusive(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEndInclusive", []))

    @jsii.member(jsii_name="resetStartInclusive")
    def reset_start_inclusive(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStartInclusive", []))

    @builtins.property
    @jsii.member(jsii_name="endInclusiveInput")
    def end_inclusive_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "endInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="startInclusiveInput")
    def start_inclusive_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "startInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="endInclusive")
    def end_inclusive(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "endInclusive"))

    @end_inclusive.setter
    def end_inclusive(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f934a56e034485daba98e6715715301843e59d74ec7284dab8aa3ea013f63bc)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "endInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="startInclusive")
    def start_inclusive(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "startInclusive"))

    @start_inclusive.setter
    def start_inclusive(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2034465e295ec364fe3ac8f713303519a239c87373b0cd7471b5e10a2f2bb5d4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "startInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaUpdatedAt"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaUpdatedAt"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaUpdatedAt"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__32138ce4c72c81977a5a9786e1b16a8dd765ce6bef348967b87c99f90b3f8fa6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVendorSeverity",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVendorSeverity:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__53ce1f9451a3fd3e4ef6615cf4fe5e9ea57f764fd5020247722c79a97672e38d)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVendorSeverity(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerabilityId",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerabilityId:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__811dcb4be419b905132db57b5904d428741567939ab814691251505b3b9e7930)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerabilityId(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerabilitySource",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerabilitySource:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5dd5376d90f4c1efb1881d7de8410fd839819ecd375a50debdc633a540e1f91e)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerabilitySource(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackages",
    jsii_struct_bases=[],
    name_mapping={
        "architecture": "architecture",
        "epoch": "epoch",
        "file_path": "filePath",
        "name": "name",
        "release": "release",
        "source_lambda_layer_arn": "sourceLambdaLayerArn",
        "source_layer_hash": "sourceLayerHash",
        "version": "version",
    },
)
class Inspector2FilterFilterCriteriaVulnerablePackages:
    def __init__(
        self,
        *,
        architecture: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture", typing.Dict[builtins.str, typing.Any]]]]] = None,
        epoch: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch", typing.Dict[builtins.str, typing.Any]]]]] = None,
        file_path: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesFilePath", typing.Dict[builtins.str, typing.Any]]]]] = None,
        name: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesName", typing.Dict[builtins.str, typing.Any]]]]] = None,
        release: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesRelease", typing.Dict[builtins.str, typing.Any]]]]] = None,
        source_lambda_layer_arn: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn", typing.Dict[builtins.str, typing.Any]]]]] = None,
        source_layer_hash: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash", typing.Dict[builtins.str, typing.Any]]]]] = None,
        version: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesVersion", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param architecture: architecture block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#architecture Inspector2Filter#architecture}
        :param epoch: epoch block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#epoch Inspector2Filter#epoch}
        :param file_path: file_path block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#file_path Inspector2Filter#file_path}
        :param name: name block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#name Inspector2Filter#name}
        :param release: release block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#release Inspector2Filter#release}
        :param source_lambda_layer_arn: source_lambda_layer_arn block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#source_lambda_layer_arn Inspector2Filter#source_lambda_layer_arn}
        :param source_layer_hash: source_layer_hash block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#source_layer_hash Inspector2Filter#source_layer_hash}
        :param version: version block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#version Inspector2Filter#version}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__472dfe5ebb241bab5257faaacbdb5b159e7c9d520be5a4bf00a9c3f2c6826f6c)
            check_type(argname="argument architecture", value=architecture, expected_type=type_hints["architecture"])
            check_type(argname="argument epoch", value=epoch, expected_type=type_hints["epoch"])
            check_type(argname="argument file_path", value=file_path, expected_type=type_hints["file_path"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument release", value=release, expected_type=type_hints["release"])
            check_type(argname="argument source_lambda_layer_arn", value=source_lambda_layer_arn, expected_type=type_hints["source_lambda_layer_arn"])
            check_type(argname="argument source_layer_hash", value=source_layer_hash, expected_type=type_hints["source_layer_hash"])
            check_type(argname="argument version", value=version, expected_type=type_hints["version"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if architecture is not None:
            self._values["architecture"] = architecture
        if epoch is not None:
            self._values["epoch"] = epoch
        if file_path is not None:
            self._values["file_path"] = file_path
        if name is not None:
            self._values["name"] = name
        if release is not None:
            self._values["release"] = release
        if source_lambda_layer_arn is not None:
            self._values["source_lambda_layer_arn"] = source_lambda_layer_arn
        if source_layer_hash is not None:
            self._values["source_layer_hash"] = source_layer_hash
        if version is not None:
            self._values["version"] = version

    @builtins.property
    def architecture(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture"]]]:
        '''architecture block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#architecture Inspector2Filter#architecture}
        '''
        result = self._values.get("architecture")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture"]]], result)

    @builtins.property
    def epoch(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]]:
        '''epoch block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#epoch Inspector2Filter#epoch}
        '''
        result = self._values.get("epoch")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]], result)

    @builtins.property
    def file_path(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesFilePath"]]]:
        '''file_path block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#file_path Inspector2Filter#file_path}
        '''
        result = self._values.get("file_path")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesFilePath"]]], result)

    @builtins.property
    def name(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesName"]]]:
        '''name block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#name Inspector2Filter#name}
        '''
        result = self._values.get("name")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesName"]]], result)

    @builtins.property
    def release(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesRelease"]]]:
        '''release block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#release Inspector2Filter#release}
        '''
        result = self._values.get("release")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesRelease"]]], result)

    @builtins.property
    def source_lambda_layer_arn(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn"]]]:
        '''source_lambda_layer_arn block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#source_lambda_layer_arn Inspector2Filter#source_lambda_layer_arn}
        '''
        result = self._values.get("source_lambda_layer_arn")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn"]]], result)

    @builtins.property
    def source_layer_hash(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash"]]]:
        '''source_layer_hash block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#source_layer_hash Inspector2Filter#source_layer_hash}
        '''
        result = self._values.get("source_layer_hash")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash"]]], result)

    @builtins.property
    def version(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesVersion"]]]:
        '''version block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#version Inspector2Filter#version}
        '''
        result = self._values.get("version")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesVersion"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackages(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9011c075e6ed1325dab32e9eba6077f862019fbf0ccf0206901582c541fc6c48)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesEpoch",
    jsii_struct_bases=[],
    name_mapping={
        "lower_inclusive": "lowerInclusive",
        "upper_inclusive": "upperInclusive",
    },
)
class Inspector2FilterFilterCriteriaVulnerablePackagesEpoch:
    def __init__(
        self,
        *,
        lower_inclusive: jsii.Number,
        upper_inclusive: jsii.Number,
    ) -> None:
        '''
        :param lower_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.
        :param upper_inclusive: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__801d295ebc2209f801e3a4e6021c9522b151d0eb4480b404f5b04d75b0462cfd)
            check_type(argname="argument lower_inclusive", value=lower_inclusive, expected_type=type_hints["lower_inclusive"])
            check_type(argname="argument upper_inclusive", value=upper_inclusive, expected_type=type_hints["upper_inclusive"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "lower_inclusive": lower_inclusive,
            "upper_inclusive": upper_inclusive,
        }

    @builtins.property
    def lower_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#lower_inclusive Inspector2Filter#lower_inclusive}.'''
        result = self._values.get("lower_inclusive")
        assert result is not None, "Required property 'lower_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    @builtins.property
    def upper_inclusive(self) -> jsii.Number:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#upper_inclusive Inspector2Filter#upper_inclusive}.'''
        result = self._values.get("upper_inclusive")
        assert result is not None, "Required property 'upper_inclusive' is missing"
        return typing.cast(jsii.Number, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesEpoch(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaVulnerablePackagesEpochList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesEpochList",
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
            type_hints = cached_type_hints(_typecheckingstub__6baf325ab0ee4639872d6302a3ee7aea5225303640d5db2cbb2b34608aef6050)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaVulnerablePackagesEpochOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ab3c3f67dd9df4af0e4bc003d1f92c86615557feba03f65e81b1426a564db7e5)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesEpochOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e348f90817cace60cca3bb4fc615f58bfe977f4cd63a144bff0cf5e23b6b7b0b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaVulnerablePackagesEpochOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesEpochOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__39cc29481ad2c777e638a0589c1e03794db9ce9ffe55c3169a9a0bd33ffc03b9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="lowerInclusiveInput")
    def lower_inclusive_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "lowerInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="upperInclusiveInput")
    def upper_inclusive_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "upperInclusiveInput"))

    @builtins.property
    @jsii.member(jsii_name="lowerInclusive")
    def lower_inclusive(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "lowerInclusive"))

    @lower_inclusive.setter
    def lower_inclusive(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d5cddea7b5db17f997d4a3137729033f80f9280e273384c5928513bfb603536c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "lowerInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="upperInclusive")
    def upper_inclusive(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "upperInclusive"))

    @upper_inclusive.setter
    def upper_inclusive(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e825ec89ffb93cf853a5d6be5d19a9e2e64235a9cef3565843d3b263fc436567)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "upperInclusive", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__79446ac353ddbb004a80a63e37bcb64c9407529e3d727c612e6cb92c24895d5d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesFilePath",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerablePackagesFilePath:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f28dc7d8d0a44b9071f9313168886136b965ba35f3d9d2ebd6662b10401f117)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesFilePath(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaVulnerablePackagesList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesList",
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
            type_hints = cached_type_hints(_typecheckingstub__12c6d926e45e02a7005b63a43947d2f1b5384abeaa3c5a7ff3ee657f328dd096)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaVulnerablePackagesOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__42515037d7882e1f7956d4c8d25e4659ad8006a95282f429cc2ebb33ea867624)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackages"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackages"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackages"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__66bfc2d5d4cc63fa0cf12433c66a30007f06f797a0db17a8ed8030fbea4c39f0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesName",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerablePackagesName:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6b8548b9cba4e45e83d20c9d833c8212a89d74d5377bee5efa23674d2d99a657)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesName(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class Inspector2FilterFilterCriteriaVulnerablePackagesNameList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesNameList",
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
            type_hints = cached_type_hints(_typecheckingstub__54d8448ac7ddfcb5fc31c77cc670179ec97bdfa5c66f8ea721f3ea3fa692168e)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__526500d6b547706b0f66f51a72bbc6bb0a67c773abaab06e2fdd8869df96e989)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesName"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesName"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesName"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4151e53698e208202cc2953693eee6ee804beff0680cda2b0629a1f62f1741f6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaVulnerablePackagesNameOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesNameOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__641c928439affb2ece921f99a89b7378d3fc3a53b0496e395a01e6ce60e6b60c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="comparisonInput")
    def comparison_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "comparisonInput"))

    @builtins.property
    @jsii.member(jsii_name="valueInput")
    def value_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "valueInput"))

    @builtins.property
    @jsii.member(jsii_name="comparison")
    def comparison(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "comparison"))

    @comparison.setter
    def comparison(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__dedb04b0b6f93d26dda19646c15efade3b7433ed2a260660bc14a5b553bf6f6b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "comparison", value)

    @builtins.property
    @jsii.member(jsii_name="value")
    def value(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "value"))

    @value.setter
    def value(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f7b39888988202a9eb950bd4061375e0e7176f885039a41c9f38a5a8922a1ab4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "value", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackagesName"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackagesName"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackagesName"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9430da23866ef47db92b87fc17722034f4035c2983c502864e21c636e9056af0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class Inspector2FilterFilterCriteriaVulnerablePackagesOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a78a6508e752366748c6607a58ca47872e46ef0a8fd01562d1be95012205dbc9)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putArchitecture")
    def put_architecture(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__af92189a21c399faf4af54b10b1c4bf6f5b1a7d8f66f174588db27f2f3730bae)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putArchitecture", [value]))

    @jsii.member(jsii_name="putEpoch")
    def put_epoch(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b3c313b38df8f5c488a2d4145532260ac933971ddf396ccb4ea9950e4310e7fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putEpoch", [value]))

    @jsii.member(jsii_name="putFilePath")
    def put_file_path(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesFilePath", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4226bfb6ade93da20ea7da6a33fa15ed186238f06266391c11263d27aa13343e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putFilePath", [value]))

    @jsii.member(jsii_name="putName")
    def put_name(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesName", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__51b0a3c50ab25df2b3cfad682a89debf0f97c1bfbfa1df74f7d429f094910a92)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putName", [value]))

    @jsii.member(jsii_name="putRelease")
    def put_release(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesRelease", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c8962b467eb18c185a9d16eddd991b7049e34cb086e445f459a4149f01c55c09)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putRelease", [value]))

    @jsii.member(jsii_name="putSourceLambdaLayerArn")
    def put_source_lambda_layer_arn(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__233ca663a5b09c8bdbeb3a8ba1eee42f38db321095f14c63ba8a3549f3da9197)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSourceLambdaLayerArn", [value]))

    @jsii.member(jsii_name="putSourceLayerHash")
    def put_source_layer_hash(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__64493e81262abfd52d1e9dc7acab010a9de86105417693b90992abb91d29334a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putSourceLayerHash", [value]))

    @jsii.member(jsii_name="putVersion")
    def put_version(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["Inspector2FilterFilterCriteriaVulnerablePackagesVersion", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ad55893027bcc53cc5a0fce6e29fc3fe6f851263ec8843c88d764ef485bd5003)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putVersion", [value]))

    @jsii.member(jsii_name="resetArchitecture")
    def reset_architecture(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetArchitecture", []))

    @jsii.member(jsii_name="resetEpoch")
    def reset_epoch(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetEpoch", []))

    @jsii.member(jsii_name="resetFilePath")
    def reset_file_path(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetFilePath", []))

    @jsii.member(jsii_name="resetName")
    def reset_name(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetName", []))

    @jsii.member(jsii_name="resetRelease")
    def reset_release(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRelease", []))

    @jsii.member(jsii_name="resetSourceLambdaLayerArn")
    def reset_source_lambda_layer_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSourceLambdaLayerArn", []))

    @jsii.member(jsii_name="resetSourceLayerHash")
    def reset_source_layer_hash(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSourceLayerHash", []))

    @jsii.member(jsii_name="resetVersion")
    def reset_version(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetVersion", []))

    @builtins.property
    @jsii.member(jsii_name="architecture")
    def architecture(
        self,
    ) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameList", jsii.get(self, "architecture"))

    @builtins.property
    @jsii.member(jsii_name="epoch")
    def epoch(self) -> "Inspector2FilterFilterCriteriaVulnerablePackagesEpochList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesEpochList", jsii.get(self, "epoch"))

    @builtins.property
    @jsii.member(jsii_name="filePath")
    def file_path(self) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameList", jsii.get(self, "filePath"))

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameList", jsii.get(self, "name"))

    @builtins.property
    @jsii.member(jsii_name="release")
    def release(self) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameList", jsii.get(self, "release"))

    @builtins.property
    @jsii.member(jsii_name="sourceLambdaLayerArn")
    def source_lambda_layer_arn(
        self,
    ) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameList", jsii.get(self, "sourceLambdaLayerArn"))

    @builtins.property
    @jsii.member(jsii_name="sourceLayerHash")
    def source_layer_hash(
        self,
    ) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameList", jsii.get(self, "sourceLayerHash"))

    @builtins.property
    @jsii.member(jsii_name="version")
    def version(self) -> "Inspector2FilterFilterCriteriaVulnerablePackagesNameList":
        return typing.cast("Inspector2FilterFilterCriteriaVulnerablePackagesNameList", jsii.get(self, "version"))

    @builtins.property
    @jsii.member(jsii_name="architectureInput")
    def architecture_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture"]]], jsii.get(self, "architectureInput"))

    @builtins.property
    @jsii.member(jsii_name="epochInput")
    def epoch_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesEpoch"]]], jsii.get(self, "epochInput"))

    @builtins.property
    @jsii.member(jsii_name="filePathInput")
    def file_path_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesFilePath"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesFilePath"]]], jsii.get(self, "filePathInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesName"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesName"]]], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="releaseInput")
    def release_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesRelease"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesRelease"]]], jsii.get(self, "releaseInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceLambdaLayerArnInput")
    def source_lambda_layer_arn_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn"]]], jsii.get(self, "sourceLambdaLayerArnInput"))

    @builtins.property
    @jsii.member(jsii_name="sourceLayerHashInput")
    def source_layer_hash_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash"]]], jsii.get(self, "sourceLayerHashInput"))

    @builtins.property
    @jsii.member(jsii_name="versionInput")
    def version_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesVersion"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["Inspector2FilterFilterCriteriaVulnerablePackagesVersion"]]], jsii.get(self, "versionInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackages"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackages"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "Inspector2FilterFilterCriteriaVulnerablePackages"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cf410e01f4781000f1e95a9035c804776ef6733362a0b45964f068011cfb5085)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesRelease",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerablePackagesRelease:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5f4fe1a788761e8930b41ce43dadae83057ab15639ad7ee0544e17d5720b9e46)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesRelease(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f439494bbae6ba8d6d07188ef4ea8ed9ea30f9338400b93264b281efa58bc385)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cb238937d23a780e522e6e231e50348af9f3fb5030b58343a691c60f8522c624)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.inspector2Filter.Inspector2FilterFilterCriteriaVulnerablePackagesVersion",
    jsii_struct_bases=[],
    name_mapping={"comparison": "comparison", "value": "value"},
)
class Inspector2FilterFilterCriteriaVulnerablePackagesVersion:
    def __init__(self, *, comparison: builtins.str, value: builtins.str) -> None:
        '''
        :param comparison: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.
        :param value: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2aa216e272b7fc97522ca9ffdc4ef87572dc716a0560c1c168541ddf9062c4f8)
            check_type(argname="argument comparison", value=comparison, expected_type=type_hints["comparison"])
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "comparison": comparison,
            "value": value,
        }

    @builtins.property
    def comparison(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#comparison Inspector2Filter#comparison}.'''
        result = self._values.get("comparison")
        assert result is not None, "Required property 'comparison' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def value(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.75.0/docs/resources/inspector2_filter#value Inspector2Filter#value}.'''
        result = self._values.get("value")
        assert result is not None, "Required property 'value' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "Inspector2FilterFilterCriteriaVulnerablePackagesVersion(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


__all__ = [
    "Inspector2Filter",
    "Inspector2FilterConfig",
    "Inspector2FilterFilterCriteria",
    "Inspector2FilterFilterCriteriaAwsAccountId",
    "Inspector2FilterFilterCriteriaCodeRepositoryProjectName",
    "Inspector2FilterFilterCriteriaCodeRepositoryProviderType",
    "Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName",
    "Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags",
    "Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath",
    "Inspector2FilterFilterCriteriaComponentId",
    "Inspector2FilterFilterCriteriaComponentType",
    "Inspector2FilterFilterCriteriaEc2InstanceImageId",
    "Inspector2FilterFilterCriteriaEc2InstanceSubnetId",
    "Inspector2FilterFilterCriteriaEc2InstanceVpcId",
    "Inspector2FilterFilterCriteriaEcrImageArchitecture",
    "Inspector2FilterFilterCriteriaEcrImageHash",
    "Inspector2FilterFilterCriteriaEcrImageInUseCount",
    "Inspector2FilterFilterCriteriaEcrImageLastInUseAt",
    "Inspector2FilterFilterCriteriaEcrImagePushedAt",
    "Inspector2FilterFilterCriteriaEcrImageRegistry",
    "Inspector2FilterFilterCriteriaEcrImageRepositoryName",
    "Inspector2FilterFilterCriteriaEcrImageTags",
    "Inspector2FilterFilterCriteriaEpssScore",
    "Inspector2FilterFilterCriteriaEpssScoreList",
    "Inspector2FilterFilterCriteriaEpssScoreOutputReference",
    "Inspector2FilterFilterCriteriaExploitAvailable",
    "Inspector2FilterFilterCriteriaFindingArn",
    "Inspector2FilterFilterCriteriaFindingStatus",
    "Inspector2FilterFilterCriteriaFindingType",
    "Inspector2FilterFilterCriteriaFirstObservedAt",
    "Inspector2FilterFilterCriteriaFixAvailable",
    "Inspector2FilterFilterCriteriaInspectorScore",
    "Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn",
    "Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt",
    "Inspector2FilterFilterCriteriaLambdaFunctionLayers",
    "Inspector2FilterFilterCriteriaLambdaFunctionName",
    "Inspector2FilterFilterCriteriaLambdaFunctionRuntime",
    "Inspector2FilterFilterCriteriaLastObservedAt",
    "Inspector2FilterFilterCriteriaList",
    "Inspector2FilterFilterCriteriaNetworkProtocol",
    "Inspector2FilterFilterCriteriaOutputReference",
    "Inspector2FilterFilterCriteriaPortRange",
    "Inspector2FilterFilterCriteriaPortRangeList",
    "Inspector2FilterFilterCriteriaPortRangeOutputReference",
    "Inspector2FilterFilterCriteriaRelatedVulnerabilities",
    "Inspector2FilterFilterCriteriaResourceId",
    "Inspector2FilterFilterCriteriaResourceTags",
    "Inspector2FilterFilterCriteriaResourceTagsList",
    "Inspector2FilterFilterCriteriaResourceTagsOutputReference",
    "Inspector2FilterFilterCriteriaResourceType",
    "Inspector2FilterFilterCriteriaSeverity",
    "Inspector2FilterFilterCriteriaTitle",
    "Inspector2FilterFilterCriteriaTitleList",
    "Inspector2FilterFilterCriteriaTitleOutputReference",
    "Inspector2FilterFilterCriteriaUpdatedAt",
    "Inspector2FilterFilterCriteriaUpdatedAtList",
    "Inspector2FilterFilterCriteriaUpdatedAtOutputReference",
    "Inspector2FilterFilterCriteriaVendorSeverity",
    "Inspector2FilterFilterCriteriaVulnerabilityId",
    "Inspector2FilterFilterCriteriaVulnerabilitySource",
    "Inspector2FilterFilterCriteriaVulnerablePackages",
    "Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture",
    "Inspector2FilterFilterCriteriaVulnerablePackagesEpoch",
    "Inspector2FilterFilterCriteriaVulnerablePackagesEpochList",
    "Inspector2FilterFilterCriteriaVulnerablePackagesEpochOutputReference",
    "Inspector2FilterFilterCriteriaVulnerablePackagesFilePath",
    "Inspector2FilterFilterCriteriaVulnerablePackagesList",
    "Inspector2FilterFilterCriteriaVulnerablePackagesName",
    "Inspector2FilterFilterCriteriaVulnerablePackagesNameList",
    "Inspector2FilterFilterCriteriaVulnerablePackagesNameOutputReference",
    "Inspector2FilterFilterCriteriaVulnerablePackagesOutputReference",
    "Inspector2FilterFilterCriteriaVulnerablePackagesRelease",
    "Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn",
    "Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash",
    "Inspector2FilterFilterCriteriaVulnerablePackagesVersion",
]

publication.publish()

def _typecheckingstub__1157ec13b7cdc55eb5dc0aa7fc7eb836ac9d8fe0f8287487c887bdc343657468(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    action: builtins.str,
    name: builtins.str,
    description: typing.Optional[builtins.str] = None,
    filter_criteria: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteria, typing.Dict[builtins.str, typing.Any]]]]] = None,
    reason: typing.Optional[builtins.str] = None,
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

def _typecheckingstub__07fe2b4867d2e00847eb3a118c38fac68ceb31e18eadee52cb2ec3760191f985(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e3f18be39ccc164093409ebcfb53c1d13fc278d58bf23878668a3bcf584f271(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteria, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1d1c989ced865d9e5592a102a74a69ab667087300cc3672682f2fc063ab7f731(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8e116864ed08fc41b969e88afe4d06122a1626ce2728cbc9ddc256dd46f79cd5(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f6dc1c7a0a16006a6ed842aac09f18e7a4acf1fc0e10c02a808515f6be432ff(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ae5a37ea905e40d0da49e584bb0d6afe2204d8bed426d1bd84d2e92cfa04190(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1dfd6af706f3d06658198339fa3a4c55ad028a450984b3263329647c6824861(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__57e265550dfcd59097233eeebac9c8625883e280d98eaf7d72ac7803ec29c3e8(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab811c05a1036395ebd2e5a2839be13515db501266568bc42df591650af97f75(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    action: builtins.str,
    name: builtins.str,
    description: typing.Optional[builtins.str] = None,
    filter_criteria: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteria, typing.Dict[builtins.str, typing.Any]]]]] = None,
    reason: typing.Optional[builtins.str] = None,
    region: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2bfa673d45ae198ec3a2144ca11c33cb158af7239d7322ca26678223d041c7f3(
    *,
    aws_account_id: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaAwsAccountId, typing.Dict[builtins.str, typing.Any]]]]] = None,
    code_repository_project_name: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeRepositoryProjectName, typing.Dict[builtins.str, typing.Any]]]]] = None,
    code_repository_provider_type: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeRepositoryProviderType, typing.Dict[builtins.str, typing.Any]]]]] = None,
    code_vulnerability_detector_name: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName, typing.Dict[builtins.str, typing.Any]]]]] = None,
    code_vulnerability_detector_tags: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags, typing.Dict[builtins.str, typing.Any]]]]] = None,
    code_vulnerability_file_path: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath, typing.Dict[builtins.str, typing.Any]]]]] = None,
    component_id: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaComponentId, typing.Dict[builtins.str, typing.Any]]]]] = None,
    component_type: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaComponentType, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ec2_instance_image_id: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEc2InstanceImageId, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ec2_instance_subnet_id: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEc2InstanceSubnetId, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ec2_instance_vpc_id: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEc2InstanceVpcId, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_architecture: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageArchitecture, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_hash: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageHash, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_in_use_count: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageInUseCount, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_last_in_use_at: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageLastInUseAt, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_pushed_at: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImagePushedAt, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_registry: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageRegistry, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_repository_name: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageRepositoryName, typing.Dict[builtins.str, typing.Any]]]]] = None,
    ecr_image_tags: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageTags, typing.Dict[builtins.str, typing.Any]]]]] = None,
    epss_score: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEpssScore, typing.Dict[builtins.str, typing.Any]]]]] = None,
    exploit_available: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaExploitAvailable, typing.Dict[builtins.str, typing.Any]]]]] = None,
    finding_arn: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFindingArn, typing.Dict[builtins.str, typing.Any]]]]] = None,
    finding_status: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFindingStatus, typing.Dict[builtins.str, typing.Any]]]]] = None,
    finding_type: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFindingType, typing.Dict[builtins.str, typing.Any]]]]] = None,
    first_observed_at: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFirstObservedAt, typing.Dict[builtins.str, typing.Any]]]]] = None,
    fix_available: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFixAvailable, typing.Dict[builtins.str, typing.Any]]]]] = None,
    inspector_score: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaInspectorScore, typing.Dict[builtins.str, typing.Any]]]]] = None,
    lambda_function_execution_role_arn: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn, typing.Dict[builtins.str, typing.Any]]]]] = None,
    lambda_function_last_modified_at: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt, typing.Dict[builtins.str, typing.Any]]]]] = None,
    lambda_function_layers: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionLayers, typing.Dict[builtins.str, typing.Any]]]]] = None,
    lambda_function_name: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionName, typing.Dict[builtins.str, typing.Any]]]]] = None,
    lambda_function_runtime: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionRuntime, typing.Dict[builtins.str, typing.Any]]]]] = None,
    last_observed_at: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLastObservedAt, typing.Dict[builtins.str, typing.Any]]]]] = None,
    network_protocol: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaNetworkProtocol, typing.Dict[builtins.str, typing.Any]]]]] = None,
    port_range: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaPortRange, typing.Dict[builtins.str, typing.Any]]]]] = None,
    related_vulnerabilities: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaRelatedVulnerabilities, typing.Dict[builtins.str, typing.Any]]]]] = None,
    resource_id: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaResourceId, typing.Dict[builtins.str, typing.Any]]]]] = None,
    resource_tags: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaResourceTags, typing.Dict[builtins.str, typing.Any]]]]] = None,
    resource_type: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaResourceType, typing.Dict[builtins.str, typing.Any]]]]] = None,
    severity: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaSeverity, typing.Dict[builtins.str, typing.Any]]]]] = None,
    title: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaTitle, typing.Dict[builtins.str, typing.Any]]]]] = None,
    updated_at: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaUpdatedAt, typing.Dict[builtins.str, typing.Any]]]]] = None,
    vendor_severity: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVendorSeverity, typing.Dict[builtins.str, typing.Any]]]]] = None,
    vulnerability_id: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerabilityId, typing.Dict[builtins.str, typing.Any]]]]] = None,
    vulnerability_source: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerabilitySource, typing.Dict[builtins.str, typing.Any]]]]] = None,
    vulnerable_packages: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackages, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f1a58d0f11cba7788dd4b70bb3cf1920ae33ab36c2d4235a05939b288e2410e7(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__61f5e115a5968dc2e8a71e019c2ba42f71d76abb5f0a12a3b53216571319306b(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7c435dc42ee09165446ceeb35a10d5b8f8fadc2572eed7ec74f14db07dfef3b4(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b3dcc4e79b4e3d24e64884e5917cb68e341243788da92e61e70c8298814e9708(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2b4608cbcd92560df7a2e959bdc82136e96add8624ad7c5a11a90c571cc76a55(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__323a41e5075f05788fc50544e10d1a857078933c78d14e6a0480a1d05a68e83c(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__165150dc68b63a0442ea66da5b5da3912b920389b236ab966e3de73d886e2fe9(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5cedef9a1a8d18e6650c97534ee16640020177b380ff14b7ec536f6b23e8e6b0(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__54bc1dddea41d0e2ac5400c8aa049ab636dc8317059bcd5a0cb5d9448d98465e(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__616c13f1c6a5331b6849e0a8e37e32e9183fae2f8073ca1bdfe526d1377b9ab7(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bd80031d0d478bf95987bf5141c762575b1e98e8f3d8f562591b230a986b641f(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__abdcb0839fe4a0298b0f426d0a3244a337f86838c35481f5c1519e08056784b3(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1bc0558df783da7b5184bd1439ba8b70d37e87a147a86d46f42cd00c4dc6f507(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__92257665a62fe46a8d43f9c95c517d4a30803a4be6087c740354cab5d4568425(
    *,
    lower_inclusive: jsii.Number,
    upper_inclusive: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a37dc5423bac6c1092f2628bfbb49a36574e83eea349ea398f10fe55f85747e2(
    *,
    end_inclusive: typing.Optional[builtins.str] = None,
    start_inclusive: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e824e29b87d1bf935561a5f1438e5c338e4f4223a44e8a8e24de77a0304bf032(
    *,
    end_inclusive: typing.Optional[builtins.str] = None,
    start_inclusive: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__39d578859960855097d9403a4701e176e343148cf4130cedbcb8340100c7fd1a(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02213f4c05ff90637d9d6199cd8249e2aac0639306a1acaec7a98b7f4eaab032(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9ffa07a7214b994a3b2b9dfd29091c1a42bbbbd8dfc01349a8bd7e4a1ad90420(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e89e6c09594fbc6d5614e1fc76182a2d1db5953d3e2a0e0ce62fdd81a66db9ec(
    *,
    lower_inclusive: jsii.Number,
    upper_inclusive: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__df278edd4fe078d40b45726a6732d1146b2f9e59b5fb9edc884a743159f52476(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__787ff2cb0f6cdf0142e6747ef0bf97e77591ee25a381a4993d4e7c567d8ba6da(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__09cc478250e55b670a74bb5f0fdbdb5e3c2c47c8103a0e53b444f67b8bb19331(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaEpssScore]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8d1f6d1c6c6553795f705b534d3b5e77ca9a9a3919ca3e2cc0a35a213a28a477(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d3e98fd641a731e0deb3ae29c577c793de7c0b2c81a020568fb6059c80a6bc9b(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c5d1ce9174ae4ca932315f82a6c5f359535ab5ddbe96e15721bf8542263991df(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__97f65029ab39b2e65a8cf3a6da3d25229ed26fdffa0daf128aba0ded4c143cb7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaEpssScore]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__52818ac5c0eae7dc4fbb6b9429fc25533322fbce6257a9d1b52c76af3006cec3(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ef13f567cf4ff2b53da6c8c5d45c8c636bd8f89cdb0969a41b28aea342e492e(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d4919eb372de016c8498dde9a0e77e4f0f403157679c6ffb5a8ac48d9b5055bd(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__56163322df1039e4ea8cd7fd0c833f31e1ef2c578868073f8029cb5faa277f94(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__315b1afe31cb63e98705dd6cf06c774103381e8702642d6f07977665534bd8b0(
    *,
    end_inclusive: typing.Optional[builtins.str] = None,
    start_inclusive: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f06b536c66eb67c3aa5dbc2317b5e0e00714e1a27575f99822aa7bd31f5e159a(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__41abce6ab6b69538999f98f30fc928e88d143b0b133f5d2b2431ac6547e26522(
    *,
    lower_inclusive: jsii.Number,
    upper_inclusive: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd1453e9868a52c68da17972469864f5367abd28830c9542c5016affd0dedc64(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6122d6f1f4d501973a022a7df339b84642896b8e9b1e6987cfe5dd4ff18b5729(
    *,
    end_inclusive: typing.Optional[builtins.str] = None,
    start_inclusive: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd67f4c491b7d3184e6851fab6ccf7687fec76c94e66d2fbbf58b310ae88fac7(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8dff295186f24130dbd7a2748eaf64e0f4e9d0f2bab495c218c2bfc56738605d(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__341848b8e9470595697f94b7820cc086019ea84a2cc347ccb0fa7839f9fd40ad(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__531caa34e9ba06999c9b2f2bd1c7f5c609e18a52d223b78e62dc73145dea67a5(
    *,
    end_inclusive: typing.Optional[builtins.str] = None,
    start_inclusive: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6231118a955015378e93bd1f39887f2ca7142ca547b27bc2a21988bb56dd920f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c275b0852aabc2271b70e66f3403f76dcf4ed0228a3ea7b664004b63f5076284(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__024e329d82e0ecca363269bd1edffa7f04d5ca7801083deaaf33d65e7a728782(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteria]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ac64c8f5197a9210e32c6007cebd16e55a4c847aea39a04a624d102196c3c508(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e9633606ef2c794aab44f1853ea5b8ce558048c3b54e42f9aac41ac85e53e54b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f361bc88a9af8fa370395140788bbf84396c34207bcfaf79a649713cbfcddbd5(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaAwsAccountId, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2ae11dbaa5ca5aeca71e34364f9aa033c16d8042be17c69ca8cd3401a97668f6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeRepositoryProjectName, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3f30ee1b4624bab262892448b1570b735a668f6096f02c017899dd5001c99e8a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeRepositoryProviderType, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__85a80fb2f2b56ec508f0a90b1291820fa36b1ca078c9af6f7c8465ac12cd6b87(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorName, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd3350310e8d8883b1aefbdc8ef2809700f3b5456b9d36808bdd9a9227b76254(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeVulnerabilityDetectorTags, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9fec74406d724230ce17b05efade371fe181b3b855f5d0adcba97b59650e97f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaCodeVulnerabilityFilePath, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d2320026801d7eab997a22365075c03b9f8f8588f8157f0e1af6a49fbf56b9a4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaComponentId, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17e469e35723476e32053da1e39ab9e0349a5824addbd406bd53b21a347c0535(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaComponentType, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa6571943929c24f071d51249daf0da8dc542b5d56d7248e5d47c783150a93d4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEc2InstanceImageId, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__227f75a3d1c70fbb9c37f9ab8f8103bb238ba14aa6d224d2ea14b198b783c65e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEc2InstanceSubnetId, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ff1c4be6f49e14d967c1277265909d45cf4b95541660aa9eed998c6410532c29(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEc2InstanceVpcId, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fed0d44b486c45d472f60c212be8638e5d67de7a08be9f1feca7ba76bcb8fc3e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageArchitecture, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c3d8680635b72a4f4d07fc76dd0bae7380dceea23517a6fcc6d379cb3bce1a4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageHash, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fda90d4202f8af49e1e4e114154ad005f9875e75320b113f04187474b6bc8371(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageInUseCount, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fe192fc4d8303941ddd4a9e08606b96e4dd7fb0f7ba27f1ce554a43c925fd7fa(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageLastInUseAt, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4608293959257b743e92cbbb0876aed2a192c05d395c8435ad5de28f4f5ca882(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImagePushedAt, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b70e13db8a557e581095a68fd0f314859aa78e1d877f0c5f5cc0e0ce7c1f7853(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageRegistry, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9eacba15c795ce54b1bd262ecb63fccbb17ac604f3081a87288c875e6fb78eca(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageRepositoryName, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__780abd011a8a562552f6b951d4e510b165a79dbc0281bbe2a687a9396e592922(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEcrImageTags, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aea1301b3ed2b2c685cfcc17fd8d33652eba758a18e15e55e6f3d1352873336c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaEpssScore, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__23e011bf648908cbbeb7f0c8cd269fbaf6551303a7f438d826df11b5498e931a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaExploitAvailable, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__155b0ca3a5b66578983d3c54b9cfa827c5a3c1cbc4331727100c75fc58a4797d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFindingArn, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3e9292beef40b13b28c85bc6d5f62f0e967883eeff60a16eca8ae26723ef9358(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFindingStatus, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c08e90fa0520d638775312c8a1c8327d92f1054c853b2e35f45847749ad16a5(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFindingType, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f0d98c7c26370a873d9aab69c37a11f8ffcd26291fb75dd0f07d95e42f1b4b51(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFirstObservedAt, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a015102921d7312541f5bec81cdfcc0293d91fe6f939517eacc7781df91ba9e2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaFixAvailable, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a6654c9edda39ac9150b1120ddc5b5b5d0d4d28bd062cbad43708e761b2116de(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaInspectorScore, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f25cbb3000e17d2056d69a26e0843a43b19bea0d4a7fd072a92217b7ccd203a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionExecutionRoleArn, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a7172920b8578b4940a42b13f719e746f8b435297e504577ddcff6e3c3b5ef55(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionLastModifiedAt, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__951a64cc39243f33f07d4a175ef583cc35121e066883e9133262dfc36a57378d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionLayers, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b68dc92aaa6ac9c620ff36c81e52b5997e55c020a7cb1b77904e9e1cff73bbe4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionName, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4b01ee2d7c80502194ca83cee09249c651151a21965df11c4b2254c7075cdfd6(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLambdaFunctionRuntime, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dd74dbc4866a18407a44004660b1594bba9a621df535ea410e722e3077ad6951(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaLastObservedAt, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3dd7a2c7e6a6f3aa11c8083f21243171fa1632d7ccd2fd3b5cb0e519298495ff(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaNetworkProtocol, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8972812153b0deb98be2b45536694d5f23780233f2e7ad61dda588fb88db2d45(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaPortRange, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__afbceaae184ade891f0193d9988807bb834a3c0220912b59c9fd7953c4a4f814(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaRelatedVulnerabilities, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6c05b65e36876010e82dff52677e5a4e98ae851e2fdd9dcde4abc20452ea353d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaResourceId, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d7b6b5934a29167404415a5df313c64b0a3176fbcf0110c18f3b3aa8c090ffd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaResourceTags, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2ea74865e0408ad41ad812e1977e405906b68b806bdaa9af261a9611ec2e731e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaResourceType, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__31d600ab8ccb4f2b191b4b622c80bca597035e6a5340856204250d0f1c4d6db7(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaSeverity, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0302b2e027a4feedca4e5f569e478cba0c438dd165f6c07811517b039bb3504e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaTitle, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e2f48e4781b886681335db0e78f5da4eeaa2370bd9f67521479ef410f496e361(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaUpdatedAt, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__99ee959b4abd902b09499817887d97588cbb841f7ec83e5dce872724346efeb3(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVendorSeverity, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b9bab354aeb414155210b441f3f8acea0ef4217484282e7a1211f58504b726c4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerabilityId, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__094a6899e9d5c45ae94b26f4227573f6f15137af77c02a4f5da95fcdb195704b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerabilitySource, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8038b9ba7da38e7ddde4dafcdb831f23a4d1dba9cd29c7976339b53376e33578(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackages, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4d00f1e03d2124aaf96a3f379036fab181f3fe8d7de76ffac5a9461c06221585(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteria]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f81d8b8f364d6df8b9856e76446e731a85137f127477150d88ea0fe81e34be93(
    *,
    begin_inclusive: jsii.Number,
    end_inclusive: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b905476fc243fb9243ae923f3ec482e75f8e4e87e01c4ddbbaa1558f28f21d10(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__85551c952246ec9f82f1736940f9ec3a935ec161f8880763b8c73d53a8300416(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dab15c7192fcc08c0f867a9315198d060157a3cdb277422fa9aab8d1f60feb27(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaPortRange]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1de964a3da15e87c4ce029fa576074333ef37565caa68d804123729b1b75e2ad(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__598994dd1112fac60c38739ca7964f69f30cbf942ee095542e0a74b4eb7be452(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__924a5963ad67b0d557eaae7b4a3ebaa19844264af16c3de36b4224e7e7dc9aa7(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a215f85302e0fa6f75c39e83e7e85ca03c3dd678afe981bc8f5f9a899f4be028(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaPortRange]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__758b68ec0564417b2ee2ec71120e280c18cb1e6ae77f9d3299353972dd933cb2(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f738d4b686f2b398e9a080a3d272233e13055a388b065f64c869398d44416c31(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1124cb6aa72bc51aec21000e5007f7daab16b68c1dafeefbb91b8f21fb02e30e(
    *,
    comparison: builtins.str,
    key: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__70e9ea2769bff34fcc6cdca7e73a8f4df14cbe887eccdb74f4ee03843f58e0b7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__416ba811cc787934e37ef535400100075b23d43b25474b01daffe1e923ffc4cc(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aad7d25773c8f4057f8d7debf290cc1a750a08694521dc7607ab1effeeca641e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaResourceTags]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c9404a4006a41e1464d38c2e1eeea840e948d8f532c072f3dc6542b6558a885a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b167b1f3537482f0f07bd603dacb7bdfd297fc166319c6aad2f57e7b9bdf4dca(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d480b82646b4e3b1d64c40cdb331c4b611cd318ed9c3529994eebe4ce8dfdffa(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0683410ee68394ddde54b87196cba53d0a4409546103f843a76cb8ab7af426ba(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8bc56eaf105e809650135252a51e62442698818d8a6ae97a7881e5a1129f8658(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaResourceTags]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__31d4940fc1572d4407c8f85fe91f7af263ac00bcdbce244031d59ac3d5b72223(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa9ccc103fb9e25982fa5c562ced018ee06cc679fca6afa673d8200ae76865a7(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f3a694da1e5c99643e53547ba0e8a5ec52dc70fb3fb358fed035f6ab4987482(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6d2f113ec6c112ee0040fdfc6882fdaa55c1fa78286b1a43258dfa92d83d5661(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__16f93f5287985d5495b6fc0547b6ac15ce64c6da00100930cf777923c14734c5(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e3e92f5da664730517532b66deaf2bd828c643c82a4c7305a77e0d5272ebadbc(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaTitle]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__28f0ed21b5db76e1e11b3535458b1668d705c5ea4853437a2b7b806a1df43b71(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f734fe01043f50d16624fa4d8633f3236946a8e8b5141c96e62f6a83f7b7da9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6091ec17f755e284e4b4b45152b147d703a5e3a80f60f1f7a0c1a8b776e102df(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__811ea2aa059d702165bf64db3b046c3614d54316473a4d6674a6810538073180(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaTitle]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__589b14641570121b06a6e0158efc72a2b482f590b1a07967f9435b24bda1c7fd(
    *,
    end_inclusive: typing.Optional[builtins.str] = None,
    start_inclusive: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__37ed73ab97e8b802b9443c51304e606b9ff16bbc35115122e82f82e5df1f1d42(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fa7f9d091aaf10aa96a5595e02652b368be018e64a845565055c2c958581cf60(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3add94c4e50469d4350ebcda0c7aa54d5126986c0caaba19eb17e59538d256c7(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaUpdatedAt]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93beca0a2211fe29f305281553bf85585e42501b8aac982030846680ea25f281(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f934a56e034485daba98e6715715301843e59d74ec7284dab8aa3ea013f63bc(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2034465e295ec364fe3ac8f713303519a239c87373b0cd7471b5e10a2f2bb5d4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__32138ce4c72c81977a5a9786e1b16a8dd765ce6bef348967b87c99f90b3f8fa6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaUpdatedAt]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__53ce1f9451a3fd3e4ef6615cf4fe5e9ea57f764fd5020247722c79a97672e38d(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__811dcb4be419b905132db57b5904d428741567939ab814691251505b3b9e7930(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5dd5376d90f4c1efb1881d7de8410fd839819ecd375a50debdc633a540e1f91e(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__472dfe5ebb241bab5257faaacbdb5b159e7c9d520be5a4bf00a9c3f2c6826f6c(
    *,
    architecture: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture, typing.Dict[builtins.str, typing.Any]]]]] = None,
    epoch: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesEpoch, typing.Dict[builtins.str, typing.Any]]]]] = None,
    file_path: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesFilePath, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesName, typing.Dict[builtins.str, typing.Any]]]]] = None,
    release: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesRelease, typing.Dict[builtins.str, typing.Any]]]]] = None,
    source_lambda_layer_arn: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn, typing.Dict[builtins.str, typing.Any]]]]] = None,
    source_layer_hash: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash, typing.Dict[builtins.str, typing.Any]]]]] = None,
    version: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesVersion, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9011c075e6ed1325dab32e9eba6077f862019fbf0ccf0206901582c541fc6c48(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__801d295ebc2209f801e3a4e6021c9522b151d0eb4480b404f5b04d75b0462cfd(
    *,
    lower_inclusive: jsii.Number,
    upper_inclusive: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6baf325ab0ee4639872d6302a3ee7aea5225303640d5db2cbb2b34608aef6050(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ab3c3f67dd9df4af0e4bc003d1f92c86615557feba03f65e81b1426a564db7e5(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e348f90817cace60cca3bb4fc615f58bfe977f4cd63a144bff0cf5e23b6b7b0b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaVulnerablePackagesEpoch]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__39cc29481ad2c777e638a0589c1e03794db9ce9ffe55c3169a9a0bd33ffc03b9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d5cddea7b5db17f997d4a3137729033f80f9280e273384c5928513bfb603536c(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e825ec89ffb93cf853a5d6be5d19a9e2e64235a9cef3565843d3b263fc436567(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__79446ac353ddbb004a80a63e37bcb64c9407529e3d727c612e6cb92c24895d5d(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaVulnerablePackagesEpoch]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f28dc7d8d0a44b9071f9313168886136b965ba35f3d9d2ebd6662b10401f117(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__12c6d926e45e02a7005b63a43947d2f1b5384abeaa3c5a7ff3ee657f328dd096(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__42515037d7882e1f7956d4c8d25e4659ad8006a95282f429cc2ebb33ea867624(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__66bfc2d5d4cc63fa0cf12433c66a30007f06f797a0db17a8ed8030fbea4c39f0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaVulnerablePackages]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6b8548b9cba4e45e83d20c9d833c8212a89d74d5377bee5efa23674d2d99a657(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__54d8448ac7ddfcb5fc31c77cc670179ec97bdfa5c66f8ea721f3ea3fa692168e(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__526500d6b547706b0f66f51a72bbc6bb0a67c773abaab06e2fdd8869df96e989(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4151e53698e208202cc2953693eee6ee804beff0680cda2b0629a1f62f1741f6(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[Inspector2FilterFilterCriteriaVulnerablePackagesName]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__641c928439affb2ece921f99a89b7378d3fc3a53b0496e395a01e6ce60e6b60c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dedb04b0b6f93d26dda19646c15efade3b7433ed2a260660bc14a5b553bf6f6b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f7b39888988202a9eb950bd4061375e0e7176f885039a41c9f38a5a8922a1ab4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9430da23866ef47db92b87fc17722034f4035c2983c502864e21c636e9056af0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaVulnerablePackagesName]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a78a6508e752366748c6607a58ca47872e46ef0a8fd01562d1be95012205dbc9(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__af92189a21c399faf4af54b10b1c4bf6f5b1a7d8f66f174588db27f2f3730bae(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesArchitecture, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b3c313b38df8f5c488a2d4145532260ac933971ddf396ccb4ea9950e4310e7fd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesEpoch, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4226bfb6ade93da20ea7da6a33fa15ed186238f06266391c11263d27aa13343e(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesFilePath, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__51b0a3c50ab25df2b3cfad682a89debf0f97c1bfbfa1df74f7d429f094910a92(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesName, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c8962b467eb18c185a9d16eddd991b7049e34cb086e445f459a4149f01c55c09(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesRelease, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__233ca663a5b09c8bdbeb3a8ba1eee42f38db321095f14c63ba8a3549f3da9197(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesSourceLambdaLayerArn, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__64493e81262abfd52d1e9dc7acab010a9de86105417693b90992abb91d29334a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesSourceLayerHash, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ad55893027bcc53cc5a0fce6e29fc3fe6f851263ec8843c88d764ef485bd5003(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[Inspector2FilterFilterCriteriaVulnerablePackagesVersion, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf410e01f4781000f1e95a9035c804776ef6733362a0b45964f068011cfb5085(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, Inspector2FilterFilterCriteriaVulnerablePackages]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5f4fe1a788761e8930b41ce43dadae83057ab15639ad7ee0544e17d5720b9e46(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f439494bbae6ba8d6d07188ef4ea8ed9ea30f9338400b93264b281efa58bc385(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb238937d23a780e522e6e231e50348af9f3fb5030b58343a691c60f8522c624(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2aa216e272b7fc97522ca9ffdc4ef87572dc716a0560c1c168541ddf9062c4f8(
    *,
    comparison: builtins.str,
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass
