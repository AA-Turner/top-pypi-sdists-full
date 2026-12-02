r'''
# `aws_datazone_policy_grant`

Refer to the Terraform Registry for docs: [`aws_datazone_policy_grant`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant).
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


class DatazonePolicyGrant(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrant",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant aws_datazone_policy_grant}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        domain_identifier: builtins.str,
        entity_identifier: builtins.str,
        entity_type: builtins.str,
        policy_type: builtins.str,
        detail: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetail", typing.Dict[builtins.str, typing.Any]]]]] = None,
        principal: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipal", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant aws_datazone_policy_grant} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param domain_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_identifier DatazonePolicyGrant#domain_identifier}.
        :param entity_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#entity_identifier DatazonePolicyGrant#entity_identifier}.
        :param entity_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#entity_type DatazonePolicyGrant#entity_type}.
        :param policy_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#policy_type DatazonePolicyGrant#policy_type}.
        :param detail: detail block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#detail DatazonePolicyGrant#detail}
        :param principal: principal block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#principal DatazonePolicyGrant#principal}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#region DatazonePolicyGrant#region}
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__67d0ded60f9061de4ca1eb479f617726649e7e7ef34ae3d98d5a1810f2e285eb)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = DatazonePolicyGrantConfig(
            domain_identifier=domain_identifier,
            entity_identifier=entity_identifier,
            entity_type=entity_type,
            policy_type=policy_type,
            detail=detail,
            principal=principal,
            region=region,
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
        '''Generates CDKTN code for importing a DatazonePolicyGrant resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the DatazonePolicyGrant to import.
        :param import_from_id: The id of the existing DatazonePolicyGrant that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the DatazonePolicyGrant to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3bc71d84b420a67e4bbab322f66ae1317324e59f5a15972e9f872a33770e7dbd)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putDetail")
    def put_detail(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetail", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ccb414145f07dda033a16359108ad651042924b547f785449e04d9026624d7a8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDetail", [value]))

    @jsii.member(jsii_name="putPrincipal")
    def put_principal(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipal", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1bfccfb9272696458c3f351c323bd56d5c6fd17ac04f3c7ee7c6fa6d348c971c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPrincipal", [value]))

    @jsii.member(jsii_name="resetDetail")
    def reset_detail(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDetail", []))

    @jsii.member(jsii_name="resetPrincipal")
    def reset_principal(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPrincipal", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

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
    @jsii.member(jsii_name="createdAt")
    def created_at(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createdAt"))

    @builtins.property
    @jsii.member(jsii_name="createdBy")
    def created_by(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "createdBy"))

    @builtins.property
    @jsii.member(jsii_name="detail")
    def detail(self) -> "DatazonePolicyGrantDetailList":
        return typing.cast("DatazonePolicyGrantDetailList", jsii.get(self, "detail"))

    @builtins.property
    @jsii.member(jsii_name="grantId")
    def grant_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "grantId"))

    @builtins.property
    @jsii.member(jsii_name="principal")
    def principal(self) -> "DatazonePolicyGrantPrincipalList":
        return typing.cast("DatazonePolicyGrantPrincipalList", jsii.get(self, "principal"))

    @builtins.property
    @jsii.member(jsii_name="detailInput")
    def detail_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetail"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetail"]]], jsii.get(self, "detailInput"))

    @builtins.property
    @jsii.member(jsii_name="domainIdentifierInput")
    def domain_identifier_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "domainIdentifierInput"))

    @builtins.property
    @jsii.member(jsii_name="entityIdentifierInput")
    def entity_identifier_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "entityIdentifierInput"))

    @builtins.property
    @jsii.member(jsii_name="entityTypeInput")
    def entity_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "entityTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="policyTypeInput")
    def policy_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "policyTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="principalInput")
    def principal_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipal"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipal"]]], jsii.get(self, "principalInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="domainIdentifier")
    def domain_identifier(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "domainIdentifier"))

    @domain_identifier.setter
    def domain_identifier(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b6a376181fae4f6761e93073bc1ff91bcac8378a69c77a4bb3cb17391e319e9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "domainIdentifier", value)

    @builtins.property
    @jsii.member(jsii_name="entityIdentifier")
    def entity_identifier(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "entityIdentifier"))

    @entity_identifier.setter
    def entity_identifier(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__de3c871ed0658f28c25258e2a4e59f08d70d625d07e6c6e7449b8ccbe7830ac6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "entityIdentifier", value)

    @builtins.property
    @jsii.member(jsii_name="entityType")
    def entity_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "entityType"))

    @entity_type.setter
    def entity_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e74dde4e73d0e44a881d9841943579a617bccf81ff02aa47d966624ac56f5ae9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "entityType", value)

    @builtins.property
    @jsii.member(jsii_name="policyType")
    def policy_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "policyType"))

    @policy_type.setter
    def policy_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__11ba85bf21c505616c50fe6e86ec5514b0d36d3eb8d78d6f0a438c157c5408ba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "policyType", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__528dad53f64e7d2cb42d2aa7fe8bf2f175de57e86cc4694a6db74cf885689b57)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantConfig",
    jsii_struct_bases=[_cdktn_78ede62e.TerraformMetaArguments],
    name_mapping={
        "connection": "connection",
        "count": "count",
        "depends_on": "dependsOn",
        "for_each": "forEach",
        "lifecycle": "lifecycle",
        "provider": "provider",
        "provisioners": "provisioners",
        "domain_identifier": "domainIdentifier",
        "entity_identifier": "entityIdentifier",
        "entity_type": "entityType",
        "policy_type": "policyType",
        "detail": "detail",
        "principal": "principal",
        "region": "region",
    },
)
class DatazonePolicyGrantConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        domain_identifier: builtins.str,
        entity_identifier: builtins.str,
        entity_type: builtins.str,
        policy_type: builtins.str,
        detail: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetail", typing.Dict[builtins.str, typing.Any]]]]] = None,
        principal: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipal", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param domain_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_identifier DatazonePolicyGrant#domain_identifier}.
        :param entity_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#entity_identifier DatazonePolicyGrant#entity_identifier}.
        :param entity_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#entity_type DatazonePolicyGrant#entity_type}.
        :param policy_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#policy_type DatazonePolicyGrant#policy_type}.
        :param detail: detail block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#detail DatazonePolicyGrant#detail}
        :param principal: principal block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#principal DatazonePolicyGrant#principal}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#region DatazonePolicyGrant#region}
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9e5d5b8422c1b91d1c415489c10c7e07d6ec8458a989106762ea4c719bed5c86)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument domain_identifier", value=domain_identifier, expected_type=type_hints["domain_identifier"])
            check_type(argname="argument entity_identifier", value=entity_identifier, expected_type=type_hints["entity_identifier"])
            check_type(argname="argument entity_type", value=entity_type, expected_type=type_hints["entity_type"])
            check_type(argname="argument policy_type", value=policy_type, expected_type=type_hints["policy_type"])
            check_type(argname="argument detail", value=detail, expected_type=type_hints["detail"])
            check_type(argname="argument principal", value=principal, expected_type=type_hints["principal"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "domain_identifier": domain_identifier,
            "entity_identifier": entity_identifier,
            "entity_type": entity_type,
            "policy_type": policy_type,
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
        if detail is not None:
            self._values["detail"] = detail
        if principal is not None:
            self._values["principal"] = principal
        if region is not None:
            self._values["region"] = region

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
    def domain_identifier(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_identifier DatazonePolicyGrant#domain_identifier}.'''
        result = self._values.get("domain_identifier")
        assert result is not None, "Required property 'domain_identifier' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def entity_identifier(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#entity_identifier DatazonePolicyGrant#entity_identifier}.'''
        result = self._values.get("entity_identifier")
        assert result is not None, "Required property 'entity_identifier' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def entity_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#entity_type DatazonePolicyGrant#entity_type}.'''
        result = self._values.get("entity_type")
        assert result is not None, "Required property 'entity_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def policy_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#policy_type DatazonePolicyGrant#policy_type}.'''
        result = self._values.get("policy_type")
        assert result is not None, "Required property 'policy_type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def detail(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetail"]]]:
        '''detail block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#detail DatazonePolicyGrant#detail}
        '''
        result = self._values.get("detail")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetail"]]], result)

    @builtins.property
    def principal(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipal"]]]:
        '''principal block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#principal DatazonePolicyGrant#principal}
        '''
        result = self._values.get("principal")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipal"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#region DatazonePolicyGrant#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetail",
    jsii_struct_bases=[],
    name_mapping={
        "add_to_project_member_pool": "addToProjectMemberPool",
        "create_asset_type": "createAssetType",
        "create_domain_unit": "createDomainUnit",
        "create_environment": "createEnvironment",
        "create_environment_from_blueprint": "createEnvironmentFromBlueprint",
        "create_environment_profile": "createEnvironmentProfile",
        "create_form_type": "createFormType",
        "create_glossary": "createGlossary",
        "create_project": "createProject",
        "create_project_from_project_profile": "createProjectFromProjectProfile",
        "delegate_create_environment_profile": "delegateCreateEnvironmentProfile",
        "override_domain_unit_owners": "overrideDomainUnitOwners",
        "override_project_owners": "overrideProjectOwners",
        "use_asset_type": "useAssetType",
    },
)
class DatazonePolicyGrantDetail:
    def __init__(
        self,
        *,
        add_to_project_member_pool: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailAddToProjectMemberPool", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_asset_type: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateAssetType", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_domain_unit: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateDomainUnit", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_environment: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateEnvironment", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_environment_from_blueprint: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_environment_profile: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateEnvironmentProfile", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_form_type: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateFormType", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_glossary: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateGlossary", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_project: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateProject", typing.Dict[builtins.str, typing.Any]]]]] = None,
        create_project_from_project_profile: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateProjectFromProjectProfile", typing.Dict[builtins.str, typing.Any]]]]] = None,
        delegate_create_environment_profile: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile", typing.Dict[builtins.str, typing.Any]]]]] = None,
        override_domain_unit_owners: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailOverrideDomainUnitOwners", typing.Dict[builtins.str, typing.Any]]]]] = None,
        override_project_owners: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailOverrideProjectOwners", typing.Dict[builtins.str, typing.Any]]]]] = None,
        use_asset_type: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailUseAssetType", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param add_to_project_member_pool: add_to_project_member_pool block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#add_to_project_member_pool DatazonePolicyGrant#add_to_project_member_pool}
        :param create_asset_type: create_asset_type block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_asset_type DatazonePolicyGrant#create_asset_type}
        :param create_domain_unit: create_domain_unit block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_domain_unit DatazonePolicyGrant#create_domain_unit}
        :param create_environment: create_environment block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_environment DatazonePolicyGrant#create_environment}
        :param create_environment_from_blueprint: create_environment_from_blueprint block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_environment_from_blueprint DatazonePolicyGrant#create_environment_from_blueprint}
        :param create_environment_profile: create_environment_profile block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_environment_profile DatazonePolicyGrant#create_environment_profile}
        :param create_form_type: create_form_type block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_form_type DatazonePolicyGrant#create_form_type}
        :param create_glossary: create_glossary block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_glossary DatazonePolicyGrant#create_glossary}
        :param create_project: create_project block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_project DatazonePolicyGrant#create_project}
        :param create_project_from_project_profile: create_project_from_project_profile block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_project_from_project_profile DatazonePolicyGrant#create_project_from_project_profile}
        :param delegate_create_environment_profile: delegate_create_environment_profile block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#delegate_create_environment_profile DatazonePolicyGrant#delegate_create_environment_profile}
        :param override_domain_unit_owners: override_domain_unit_owners block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#override_domain_unit_owners DatazonePolicyGrant#override_domain_unit_owners}
        :param override_project_owners: override_project_owners block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#override_project_owners DatazonePolicyGrant#override_project_owners}
        :param use_asset_type: use_asset_type block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#use_asset_type DatazonePolicyGrant#use_asset_type}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f475804a645f6d6641640908fc62e85a60cf4c52e328eb3a343a87ff2de7440c)
            check_type(argname="argument add_to_project_member_pool", value=add_to_project_member_pool, expected_type=type_hints["add_to_project_member_pool"])
            check_type(argname="argument create_asset_type", value=create_asset_type, expected_type=type_hints["create_asset_type"])
            check_type(argname="argument create_domain_unit", value=create_domain_unit, expected_type=type_hints["create_domain_unit"])
            check_type(argname="argument create_environment", value=create_environment, expected_type=type_hints["create_environment"])
            check_type(argname="argument create_environment_from_blueprint", value=create_environment_from_blueprint, expected_type=type_hints["create_environment_from_blueprint"])
            check_type(argname="argument create_environment_profile", value=create_environment_profile, expected_type=type_hints["create_environment_profile"])
            check_type(argname="argument create_form_type", value=create_form_type, expected_type=type_hints["create_form_type"])
            check_type(argname="argument create_glossary", value=create_glossary, expected_type=type_hints["create_glossary"])
            check_type(argname="argument create_project", value=create_project, expected_type=type_hints["create_project"])
            check_type(argname="argument create_project_from_project_profile", value=create_project_from_project_profile, expected_type=type_hints["create_project_from_project_profile"])
            check_type(argname="argument delegate_create_environment_profile", value=delegate_create_environment_profile, expected_type=type_hints["delegate_create_environment_profile"])
            check_type(argname="argument override_domain_unit_owners", value=override_domain_unit_owners, expected_type=type_hints["override_domain_unit_owners"])
            check_type(argname="argument override_project_owners", value=override_project_owners, expected_type=type_hints["override_project_owners"])
            check_type(argname="argument use_asset_type", value=use_asset_type, expected_type=type_hints["use_asset_type"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if add_to_project_member_pool is not None:
            self._values["add_to_project_member_pool"] = add_to_project_member_pool
        if create_asset_type is not None:
            self._values["create_asset_type"] = create_asset_type
        if create_domain_unit is not None:
            self._values["create_domain_unit"] = create_domain_unit
        if create_environment is not None:
            self._values["create_environment"] = create_environment
        if create_environment_from_blueprint is not None:
            self._values["create_environment_from_blueprint"] = create_environment_from_blueprint
        if create_environment_profile is not None:
            self._values["create_environment_profile"] = create_environment_profile
        if create_form_type is not None:
            self._values["create_form_type"] = create_form_type
        if create_glossary is not None:
            self._values["create_glossary"] = create_glossary
        if create_project is not None:
            self._values["create_project"] = create_project
        if create_project_from_project_profile is not None:
            self._values["create_project_from_project_profile"] = create_project_from_project_profile
        if delegate_create_environment_profile is not None:
            self._values["delegate_create_environment_profile"] = delegate_create_environment_profile
        if override_domain_unit_owners is not None:
            self._values["override_domain_unit_owners"] = override_domain_unit_owners
        if override_project_owners is not None:
            self._values["override_project_owners"] = override_project_owners
        if use_asset_type is not None:
            self._values["use_asset_type"] = use_asset_type

    @builtins.property
    def add_to_project_member_pool(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailAddToProjectMemberPool"]]]:
        '''add_to_project_member_pool block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#add_to_project_member_pool DatazonePolicyGrant#add_to_project_member_pool}
        '''
        result = self._values.get("add_to_project_member_pool")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailAddToProjectMemberPool"]]], result)

    @builtins.property
    def create_asset_type(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateAssetType"]]]:
        '''create_asset_type block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_asset_type DatazonePolicyGrant#create_asset_type}
        '''
        result = self._values.get("create_asset_type")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateAssetType"]]], result)

    @builtins.property
    def create_domain_unit(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateDomainUnit"]]]:
        '''create_domain_unit block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_domain_unit DatazonePolicyGrant#create_domain_unit}
        '''
        result = self._values.get("create_domain_unit")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateDomainUnit"]]], result)

    @builtins.property
    def create_environment(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironment"]]]:
        '''create_environment block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_environment DatazonePolicyGrant#create_environment}
        '''
        result = self._values.get("create_environment")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironment"]]], result)

    @builtins.property
    def create_environment_from_blueprint(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]]:
        '''create_environment_from_blueprint block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_environment_from_blueprint DatazonePolicyGrant#create_environment_from_blueprint}
        '''
        result = self._values.get("create_environment_from_blueprint")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]], result)

    @builtins.property
    def create_environment_profile(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentProfile"]]]:
        '''create_environment_profile block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_environment_profile DatazonePolicyGrant#create_environment_profile}
        '''
        result = self._values.get("create_environment_profile")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentProfile"]]], result)

    @builtins.property
    def create_form_type(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateFormType"]]]:
        '''create_form_type block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_form_type DatazonePolicyGrant#create_form_type}
        '''
        result = self._values.get("create_form_type")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateFormType"]]], result)

    @builtins.property
    def create_glossary(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateGlossary"]]]:
        '''create_glossary block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_glossary DatazonePolicyGrant#create_glossary}
        '''
        result = self._values.get("create_glossary")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateGlossary"]]], result)

    @builtins.property
    def create_project(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProject"]]]:
        '''create_project block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_project DatazonePolicyGrant#create_project}
        '''
        result = self._values.get("create_project")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProject"]]], result)

    @builtins.property
    def create_project_from_project_profile(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]]:
        '''create_project_from_project_profile block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#create_project_from_project_profile DatazonePolicyGrant#create_project_from_project_profile}
        '''
        result = self._values.get("create_project_from_project_profile")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]], result)

    @builtins.property
    def delegate_create_environment_profile(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]]:
        '''delegate_create_environment_profile block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#delegate_create_environment_profile DatazonePolicyGrant#delegate_create_environment_profile}
        '''
        result = self._values.get("delegate_create_environment_profile")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]], result)

    @builtins.property
    def override_domain_unit_owners(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]]:
        '''override_domain_unit_owners block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#override_domain_unit_owners DatazonePolicyGrant#override_domain_unit_owners}
        '''
        result = self._values.get("override_domain_unit_owners")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]], result)

    @builtins.property
    def override_project_owners(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideProjectOwners"]]]:
        '''override_project_owners block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#override_project_owners DatazonePolicyGrant#override_project_owners}
        '''
        result = self._values.get("override_project_owners")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideProjectOwners"]]], result)

    @builtins.property
    def use_asset_type(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailUseAssetType"]]]:
        '''use_asset_type block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#use_asset_type DatazonePolicyGrant#use_asset_type}
        '''
        result = self._values.get("use_asset_type")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailUseAssetType"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetail(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailAddToProjectMemberPool",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailAddToProjectMemberPool:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b0380673ac667588999e0efcb667a18cb6c6147af93dde7ce53a032473f6da5c)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailAddToProjectMemberPool(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailAddToProjectMemberPoolList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailAddToProjectMemberPoolList",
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
            type_hints = cached_type_hints(_typecheckingstub__ef6a60148d541aa96a351d590684ecf0b7b9c169a80d3fb9acffdbf989752041)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailAddToProjectMemberPoolOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83f732942f9cbb6cba406b65a8ce1885a7816f0f64a5f09fb5e3bf1a63be789f)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailAddToProjectMemberPoolOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailAddToProjectMemberPool"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailAddToProjectMemberPool"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailAddToProjectMemberPool"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9391a3f82844e5c0121421e47c81f7178f6d44cb5cffa06183cbb0175ff67437)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailAddToProjectMemberPoolOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailAddToProjectMemberPoolOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__58c2d9d295277af592e04d4c5f1e4ebba2a005a7181a0e34c1f1d8168800e589)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__04c6a5f3b4760be3ec7292907d90ab7862cbb59bdd7cfbd23b20a40fce5d4f16)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailAddToProjectMemberPool"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailAddToProjectMemberPool"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailAddToProjectMemberPool"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4050bb9d9b654475e719d295874d4a0a3c4a4521ccacd00e07514aa737a103cb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateAssetType",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailCreateAssetType:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d2efbb94daf6ae826c6defc90178d70477255fc1089ec2f78e5b015b525933aa)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateAssetType(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailCreateAssetTypeList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateAssetTypeList",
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
            type_hints = cached_type_hints(_typecheckingstub__af86d6fac162e875717eb122cf789c5a0ed1f26b4df680fb7604a5616217b3d6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateAssetTypeOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__da2dfc5011c3b052552a6be2eb340817f0e0709916c5395f80c2531e1e5c5ee5)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateAssetTypeOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateAssetType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateAssetType"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateAssetType"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f9c9d9954ddae126c741853478b4040bc1b18248fa7e91074371ff7273aa010f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateAssetTypeOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateAssetTypeOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__52da76c0e03fdb13a3b013a7e4974a2742ecb1f9f6e41267e7952ece0917b2ef)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__163b0af37be8013facc68b618ac05095813f7d800659ed24004e7418bb2082e6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateAssetType"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateAssetType"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateAssetType"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7bb02cda2d9c614df185db828c3415f020559cd718b02c6f62334d19d82aaacb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateDomainUnit",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailCreateDomainUnit:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0e59db811ece120abcda6897824d4e531e7283a6a1f410dace3d3b2f272b4c34)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateDomainUnit(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailCreateDomainUnitList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateDomainUnitList",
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
            type_hints = cached_type_hints(_typecheckingstub__cd74aeb81fa170a7509c2e417ab3ac3016add5792269d056948641e0c1fbe494)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateDomainUnitOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__120dc9b4d89901e0fbf91ac8a925521bb2cc12157ac5db96f22e65da899576e7)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateDomainUnitOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateDomainUnit"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateDomainUnit"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateDomainUnit"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__49f4f862b6c16ba35184f305dfe005ce108a62c321c894c7c6ff2332a7e4e087)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateDomainUnitOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateDomainUnitOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1fa061bb2e484ca1d640a972536bc4be4fcb718ce10ffd9d1a8828e02de708fd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__84b3c07e276de98aceb95c194498acde26d14d3449b7bae1994ccebfa271538d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateDomainUnit"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateDomainUnit"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateDomainUnit"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3ca7bc4663b1455485a6d880931f05ab383cd375bb9ec5f7d78178b2c4c05d5e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironment",
    jsii_struct_bases=[],
    name_mapping={},
)
class DatazonePolicyGrantDetailCreateEnvironment:
    def __init__(self) -> None:
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateEnvironment(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint",
    jsii_struct_bases=[],
    name_mapping={},
)
class DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint:
    def __init__(self) -> None:
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintList",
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
            type_hints = cached_type_hints(_typecheckingstub__256f5cee8c66f49a1d48fbba506ddb97ba578b747ab3f5cf6203407a4fc7b263)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__23e6d6cb819220812b91592a740258fecd3d3c6fc39aece00884b916541a4de4)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__635627ce93581d99206a10c44547d1c63cb1fef46d9a66a1ceec89cea0f75f8e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__848f17ebf4f311d0cfb8a2649f55bcdf813efd45580e4f1ae644bb76fe62e228)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a1c276329a37109b6704f6bbe270f858306a2e3e7b7c21c61d4dbbd2c0c84f34)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateEnvironmentList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentList",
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
            type_hints = cached_type_hints(_typecheckingstub__36aab626bb6b1207dde44b34811a47014cac557f2383141fbb94220bae51884f)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateEnvironmentOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2cb01f42bb1fcb3ef6f13dc0db9ad33667a7a2d7887ce77ed358825d222c02d0)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateEnvironmentOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironment"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironment"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironment"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1feaa531bffc8c45275b09f13def78c86bacb2f751482f3c7f7adde80872a8d9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateEnvironmentOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__6c74fb7b8fd6e51058b74332a519f4c9604400d5a4a3b1243639701c1386b2af)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironment"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironment"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironment"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__17759664c9fb5aaf2a8f5867b677de438f04ea2aa5bad053ef6449547ea03948)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentProfile",
    jsii_struct_bases=[],
    name_mapping={"domain_unit_id": "domainUnitId"},
)
class DatazonePolicyGrantDetailCreateEnvironmentProfile:
    def __init__(self, *, domain_unit_id: typing.Optional[builtins.str] = None) -> None:
        '''
        :param domain_unit_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_id DatazonePolicyGrant#domain_unit_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3cedb8935058dfb5ae89cc4e2f612541a6f5743f0015ab7031d3b9df6784d068)
            check_type(argname="argument domain_unit_id", value=domain_unit_id, expected_type=type_hints["domain_unit_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if domain_unit_id is not None:
            self._values["domain_unit_id"] = domain_unit_id

    @builtins.property
    def domain_unit_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_id DatazonePolicyGrant#domain_unit_id}.'''
        result = self._values.get("domain_unit_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateEnvironmentProfile(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailCreateEnvironmentProfileList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentProfileList",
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
            type_hints = cached_type_hints(_typecheckingstub__4d0a3e6813c86759562c49e694cc6ad28739e7e1104f26c32a4d9b9aeb610f8c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateEnvironmentProfileOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__02e89146ca952d27fa7a2fec4c9224ccd686b066f1a33d8f2b48236b4c347f2b)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateEnvironmentProfileOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentProfile"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentProfile"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentProfile"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e7cbcafcafd5f8c12de65ac0c4b8a2e9e49e4064288b224614b0f9f4db3cebfa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateEnvironmentProfileOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateEnvironmentProfileOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__90eb99e41a8d9813aa58ebe1cb40616e4727cd86962aa4a31c70d26a5aa4a549)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetDomainUnitId")
    def reset_domain_unit_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDomainUnitId", []))

    @builtins.property
    @jsii.member(jsii_name="domainUnitIdInput")
    def domain_unit_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "domainUnitIdInput"))

    @builtins.property
    @jsii.member(jsii_name="domainUnitId")
    def domain_unit_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "domainUnitId"))

    @domain_unit_id.setter
    def domain_unit_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d7526dd6dc51ba79ca29838b0e063e331ecdea15e8c63bf24c6654456b85a1ea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "domainUnitId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironmentProfile"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironmentProfile"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateEnvironmentProfile"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bf5aa3b8977c311e52fee960ed03f1e52e3e604a9f26cb727e97397eb35f55ba)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateFormType",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailCreateFormType:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3d34dbe1e6422159a63ac3c1ea9402559c4c930785ff41b68a38fe868abc65b4)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateFormType(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailCreateFormTypeList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateFormTypeList",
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
            type_hints = cached_type_hints(_typecheckingstub__7220c853329ea9bd6c829a9ea68e5599a8da11ff6fefc91c5263db8c72b786bd)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateFormTypeOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__febc5f55ac6d65138a881a8ce1fee83679c537f3bf04278f7f1bc5d08a87138d)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateFormTypeOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateFormType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateFormType"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateFormType"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2beba77e27258ef3682c0b6861fdfc31f97dd13f7971780264c8f3a641248c55)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateFormTypeOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateFormTypeOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__25169e6758b612c9136c15bb844167de3470b74fe768d2fa3dbcd03974b7c818)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0b9d2a069013c6a7b7ed76747b932655ed8a96b9128d75944d04f34d938966ff)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateFormType"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateFormType"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateFormType"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1bc7a6e96b659a80eead33e53c9631ee31d1b3c08092b148d6d308263141d3aa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateGlossary",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailCreateGlossary:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3440f9269d4a3b97553752cb79204862c1e335ecba8d0e4a0a3cb26836a1a09a)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateGlossary(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailCreateGlossaryList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateGlossaryList",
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
            type_hints = cached_type_hints(_typecheckingstub__d728abf3197657c36eb15fc6756e80ada910c78f7912aa89325603cf5eb49579)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateGlossaryOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__98580306293163b99c9b0c86ca9f13c9c4b0da1089510547af474c9c4d464621)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateGlossaryOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateGlossary"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateGlossary"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateGlossary"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1cdd839db3c0de15d13d06d723df397ff006544877341e9d83d68397a67346e9)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateGlossaryOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateGlossaryOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__7ed6874833719dfeda0d1911387a80917831f167011ee3b0e36fdd860a51159b)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1f070102587250a08e5fe819d03973c8bf33f362979a60d37f4fca0936a4278f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateGlossary"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateGlossary"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateGlossary"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__67aba2e522edfae60f288e66631d8436a2fa64e21d7bee74a1ac8805ce332606)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateProject",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailCreateProject:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7441d3ebbe8a89fa296e8e6745c87eac87ab1eff2fbc26fbf3ddbc5e1e9af47d)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateProject(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateProjectFromProjectProfile",
    jsii_struct_bases=[],
    name_mapping={
        "include_child_domain_units": "includeChildDomainUnits",
        "project_profiles": "projectProfiles",
    },
)
class DatazonePolicyGrantDetailCreateProjectFromProjectProfile:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
        project_profiles: typing.Optional[typing.Sequence[builtins.str]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        :param project_profiles: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project_profiles DatazonePolicyGrant#project_profiles}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b050e30578cb8f5214bc504094ea8e159af741eae7435373b4f9d821386bd76f)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
            check_type(argname="argument project_profiles", value=project_profiles, expected_type=type_hints["project_profiles"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units
        if project_profiles is not None:
            self._values["project_profiles"] = project_profiles

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    @builtins.property
    def project_profiles(self) -> typing.Optional[typing.List[builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project_profiles DatazonePolicyGrant#project_profiles}.'''
        result = self._values.get("project_profiles")
        return typing.cast(typing.Optional[typing.List[builtins.str]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailCreateProjectFromProjectProfile(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailCreateProjectFromProjectProfileList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateProjectFromProjectProfileList",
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
            type_hints = cached_type_hints(_typecheckingstub__2caea496b5949d026f86756d3d3438e2beb952c0690c0226ed55b6ae94f3563d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateProjectFromProjectProfileOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2cf9f3f2df45122185c330abe1ef3610192a1f714ab1e6dfe7cbea53a2969650)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateProjectFromProjectProfileOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2f5334445667f1be0ae98af6ef12550e488540d3e3b93028b31ea80deb5c478)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateProjectFromProjectProfileOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateProjectFromProjectProfileOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__8ec373a28a2167cf50e83cabd014e8d0790dd39f1fdb90ed9e7aa70e4987f7a4)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @jsii.member(jsii_name="resetProjectProfiles")
    def reset_project_profiles(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetProjectProfiles", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="projectProfilesInput")
    def project_profiles_input(self) -> typing.Optional[typing.List[builtins.str]]:
        return typing.cast(typing.Optional[typing.List[builtins.str]], jsii.get(self, "projectProfilesInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__177e08d8bbee54fa44359a29c5e63baa5ae25834d2d3416443ef1ad9a90c04b7)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="projectProfiles")
    def project_profiles(self) -> typing.List[builtins.str]:
        return typing.cast(typing.List[builtins.str], jsii.get(self, "projectProfiles"))

    @project_profiles.setter
    def project_profiles(self, value: typing.List[builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__fcb33b64e18e4dd2f0daab26f0e103d7cb4fe4870d7524ffacc7149d3b9e5a3b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "projectProfiles", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8a85fdd8186582bcb9ee7f23c95ebd05e50b1c126ebec88513c73dff1042a403)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateProjectList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateProjectList",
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
            type_hints = cached_type_hints(_typecheckingstub__e83d769838a1fce0b9f601ad35c12697d16d9047907018f07b2db7142374112c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailCreateProjectOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f03bc114b5c0aedcb0a7bcdcacbd5e5dd1193357359163d961b6a633daa71115)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailCreateProjectOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProject"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProject"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProject"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8af7f9a43c7a1d089a93b105db13a55c911d3aebc5bc5a0e9299e1569aa9a77a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailCreateProjectOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailCreateProjectOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__f384664d1f55ce137f9d22168182ece9f8fe7c96f14bfa4c68e6e7dad1b03327)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7b8bfb3d0e9914c2c8c926b4ffbb1de59ac7e579947bdde70367f9d4efeba3fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateProject"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateProject"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailCreateProject"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8a374d8e3400fa83d7a2b05b0a53485ff4951c4c637378929702e000ce62b88b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile",
    jsii_struct_bases=[],
    name_mapping={},
)
class DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile:
    def __init__(self) -> None:
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileList",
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
            type_hints = cached_type_hints(_typecheckingstub__0c221fb0134d760f751714b8a401041e64ded68b4a72807c14eb2f144218cf6a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__687c19636afa3303cf3df7486d3b40a7d07922fc998a444d00829694afb975be)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e8ada4d2b95a93a3b1f0a154f75a730804528f360deb7500875f22fe19849daa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__a88a5cb435374fe9cb5943fd8a7bff48976a39f296b516d90a917773b4471840)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5b6fd5558ff458b4ca6447a9eba7731c1f76a8a1168f1c87d2d236b5d4c1491c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailList",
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
            type_hints = cached_type_hints(_typecheckingstub__5752c20e3132d2cc2697362e6d137b3992ae728c04e76f576668bc6f200e70ee)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "DatazonePolicyGrantDetailOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4025d2f29f402ad222723f06cfb69bb7f844b27208e39aff01ec12cc1bbd6452)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetail"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetail"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetail"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26be36445d5d16522bffa663c20e06e5ec239d021ab0f7ce514b5b11ee8bf8ce)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__90e05ba10f7b9b2ebc27de0ea7e7ec3945d93e121c3b4ae13c88336afeebd091)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAddToProjectMemberPool")
    def put_add_to_project_member_pool(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailAddToProjectMemberPool", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c5179ad7c735013b3da6c83eb4e3740b5c78f233dd84b7bd1eb50e6a6d34fbf1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAddToProjectMemberPool", [value]))

    @jsii.member(jsii_name="putCreateAssetType")
    def put_create_asset_type(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateAssetType", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__86388704156e7efa74eb11b14b044d3b8eb04841089b3125a20f7d41961a783d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateAssetType", [value]))

    @jsii.member(jsii_name="putCreateDomainUnit")
    def put_create_domain_unit(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateDomainUnit", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__91beb9db8e5c607326c33c74801956654b62055181cac3afbbb75d3ff2774cc2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateDomainUnit", [value]))

    @jsii.member(jsii_name="putCreateEnvironment")
    def put_create_environment(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateEnvironment", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e34fb6377fddb7e82a6e4056d37f9a7c71094f5b55b8da2c2f89183761996b60)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateEnvironment", [value]))

    @jsii.member(jsii_name="putCreateEnvironmentFromBlueprint")
    def put_create_environment_from_blueprint(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b26c4cdced57854b2d06d60d781f690a254cbcec97546cf64172a01fc4d3345)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateEnvironmentFromBlueprint", [value]))

    @jsii.member(jsii_name="putCreateEnvironmentProfile")
    def put_create_environment_profile(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateEnvironmentProfile", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__83566890b006d11d5b379b3e5a2fa05661785fa90a231a69999824f56d5535ec)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateEnvironmentProfile", [value]))

    @jsii.member(jsii_name="putCreateFormType")
    def put_create_form_type(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateFormType", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2aef704b7bcd73c59108fd96c00839c0ab83d7bd8d0e227d34866548d01857f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateFormType", [value]))

    @jsii.member(jsii_name="putCreateGlossary")
    def put_create_glossary(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateGlossary", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__58c4b7d4ec9535e1376dc84931337bc47193b611525b813820f12e1f62339c54)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateGlossary", [value]))

    @jsii.member(jsii_name="putCreateProject")
    def put_create_project(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateProject", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__07d72fe0db63003b2ea48e04c82d6a3eda4d0237db5348b60ed42c7982292d50)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateProject", [value]))

    @jsii.member(jsii_name="putCreateProjectFromProjectProfile")
    def put_create_project_from_project_profile(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailCreateProjectFromProjectProfile", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a01a0d2d1628b2dab84642adf88c0d56b6aa0ee9f6701b25694a81aa10b154a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putCreateProjectFromProjectProfile", [value]))

    @jsii.member(jsii_name="putDelegateCreateEnvironmentProfile")
    def put_delegate_create_environment_profile(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d7adb037afe0e91d0c3b6f81e57f99d7339fc880a56a6dca9240b2c705c29b50)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDelegateCreateEnvironmentProfile", [value]))

    @jsii.member(jsii_name="putOverrideDomainUnitOwners")
    def put_override_domain_unit_owners(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailOverrideDomainUnitOwners", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30f97a7526a6f0ab2f115a290043ae766f7b808281e70a1d711f61c944fd96ed)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putOverrideDomainUnitOwners", [value]))

    @jsii.member(jsii_name="putOverrideProjectOwners")
    def put_override_project_owners(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailOverrideProjectOwners", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__25ece8e293b6948c925fee45d166e85cea7657333b7afcb119f7be2d7ff5e7d2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putOverrideProjectOwners", [value]))

    @jsii.member(jsii_name="putUseAssetType")
    def put_use_asset_type(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantDetailUseAssetType", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f5774d41abf586c749c29b436c0b07f46b8662d4f26bdf5868db6f30c2a28894)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putUseAssetType", [value]))

    @jsii.member(jsii_name="resetAddToProjectMemberPool")
    def reset_add_to_project_member_pool(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAddToProjectMemberPool", []))

    @jsii.member(jsii_name="resetCreateAssetType")
    def reset_create_asset_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateAssetType", []))

    @jsii.member(jsii_name="resetCreateDomainUnit")
    def reset_create_domain_unit(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateDomainUnit", []))

    @jsii.member(jsii_name="resetCreateEnvironment")
    def reset_create_environment(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateEnvironment", []))

    @jsii.member(jsii_name="resetCreateEnvironmentFromBlueprint")
    def reset_create_environment_from_blueprint(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateEnvironmentFromBlueprint", []))

    @jsii.member(jsii_name="resetCreateEnvironmentProfile")
    def reset_create_environment_profile(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateEnvironmentProfile", []))

    @jsii.member(jsii_name="resetCreateFormType")
    def reset_create_form_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateFormType", []))

    @jsii.member(jsii_name="resetCreateGlossary")
    def reset_create_glossary(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateGlossary", []))

    @jsii.member(jsii_name="resetCreateProject")
    def reset_create_project(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateProject", []))

    @jsii.member(jsii_name="resetCreateProjectFromProjectProfile")
    def reset_create_project_from_project_profile(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCreateProjectFromProjectProfile", []))

    @jsii.member(jsii_name="resetDelegateCreateEnvironmentProfile")
    def reset_delegate_create_environment_profile(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDelegateCreateEnvironmentProfile", []))

    @jsii.member(jsii_name="resetOverrideDomainUnitOwners")
    def reset_override_domain_unit_owners(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOverrideDomainUnitOwners", []))

    @jsii.member(jsii_name="resetOverrideProjectOwners")
    def reset_override_project_owners(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetOverrideProjectOwners", []))

    @jsii.member(jsii_name="resetUseAssetType")
    def reset_use_asset_type(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUseAssetType", []))

    @builtins.property
    @jsii.member(jsii_name="addToProjectMemberPool")
    def add_to_project_member_pool(
        self,
    ) -> "DatazonePolicyGrantDetailAddToProjectMemberPoolList":
        return typing.cast("DatazonePolicyGrantDetailAddToProjectMemberPoolList", jsii.get(self, "addToProjectMemberPool"))

    @builtins.property
    @jsii.member(jsii_name="createAssetType")
    def create_asset_type(self) -> "DatazonePolicyGrantDetailCreateAssetTypeList":
        return typing.cast("DatazonePolicyGrantDetailCreateAssetTypeList", jsii.get(self, "createAssetType"))

    @builtins.property
    @jsii.member(jsii_name="createDomainUnit")
    def create_domain_unit(self) -> "DatazonePolicyGrantDetailCreateDomainUnitList":
        return typing.cast("DatazonePolicyGrantDetailCreateDomainUnitList", jsii.get(self, "createDomainUnit"))

    @builtins.property
    @jsii.member(jsii_name="createEnvironment")
    def create_environment(self) -> "DatazonePolicyGrantDetailCreateEnvironmentList":
        return typing.cast("DatazonePolicyGrantDetailCreateEnvironmentList", jsii.get(self, "createEnvironment"))

    @builtins.property
    @jsii.member(jsii_name="createEnvironmentFromBlueprint")
    def create_environment_from_blueprint(
        self,
    ) -> "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintList":
        return typing.cast("DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintList", jsii.get(self, "createEnvironmentFromBlueprint"))

    @builtins.property
    @jsii.member(jsii_name="createEnvironmentProfile")
    def create_environment_profile(
        self,
    ) -> "DatazonePolicyGrantDetailCreateEnvironmentProfileList":
        return typing.cast("DatazonePolicyGrantDetailCreateEnvironmentProfileList", jsii.get(self, "createEnvironmentProfile"))

    @builtins.property
    @jsii.member(jsii_name="createFormType")
    def create_form_type(self) -> "DatazonePolicyGrantDetailCreateFormTypeList":
        return typing.cast("DatazonePolicyGrantDetailCreateFormTypeList", jsii.get(self, "createFormType"))

    @builtins.property
    @jsii.member(jsii_name="createGlossary")
    def create_glossary(self) -> "DatazonePolicyGrantDetailCreateGlossaryList":
        return typing.cast("DatazonePolicyGrantDetailCreateGlossaryList", jsii.get(self, "createGlossary"))

    @builtins.property
    @jsii.member(jsii_name="createProject")
    def create_project(self) -> "DatazonePolicyGrantDetailCreateProjectList":
        return typing.cast("DatazonePolicyGrantDetailCreateProjectList", jsii.get(self, "createProject"))

    @builtins.property
    @jsii.member(jsii_name="createProjectFromProjectProfile")
    def create_project_from_project_profile(
        self,
    ) -> "DatazonePolicyGrantDetailCreateProjectFromProjectProfileList":
        return typing.cast("DatazonePolicyGrantDetailCreateProjectFromProjectProfileList", jsii.get(self, "createProjectFromProjectProfile"))

    @builtins.property
    @jsii.member(jsii_name="delegateCreateEnvironmentProfile")
    def delegate_create_environment_profile(
        self,
    ) -> "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileList":
        return typing.cast("DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileList", jsii.get(self, "delegateCreateEnvironmentProfile"))

    @builtins.property
    @jsii.member(jsii_name="overrideDomainUnitOwners")
    def override_domain_unit_owners(
        self,
    ) -> "DatazonePolicyGrantDetailOverrideDomainUnitOwnersList":
        return typing.cast("DatazonePolicyGrantDetailOverrideDomainUnitOwnersList", jsii.get(self, "overrideDomainUnitOwners"))

    @builtins.property
    @jsii.member(jsii_name="overrideProjectOwners")
    def override_project_owners(
        self,
    ) -> "DatazonePolicyGrantDetailOverrideProjectOwnersList":
        return typing.cast("DatazonePolicyGrantDetailOverrideProjectOwnersList", jsii.get(self, "overrideProjectOwners"))

    @builtins.property
    @jsii.member(jsii_name="useAssetType")
    def use_asset_type(self) -> "DatazonePolicyGrantDetailUseAssetTypeList":
        return typing.cast("DatazonePolicyGrantDetailUseAssetTypeList", jsii.get(self, "useAssetType"))

    @builtins.property
    @jsii.member(jsii_name="addToProjectMemberPoolInput")
    def add_to_project_member_pool_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailAddToProjectMemberPool"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailAddToProjectMemberPool"]]], jsii.get(self, "addToProjectMemberPoolInput"))

    @builtins.property
    @jsii.member(jsii_name="createAssetTypeInput")
    def create_asset_type_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateAssetType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateAssetType"]]], jsii.get(self, "createAssetTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="createDomainUnitInput")
    def create_domain_unit_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateDomainUnit"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateDomainUnit"]]], jsii.get(self, "createDomainUnitInput"))

    @builtins.property
    @jsii.member(jsii_name="createEnvironmentFromBlueprintInput")
    def create_environment_from_blueprint_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint"]]], jsii.get(self, "createEnvironmentFromBlueprintInput"))

    @builtins.property
    @jsii.member(jsii_name="createEnvironmentInput")
    def create_environment_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironment"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironment"]]], jsii.get(self, "createEnvironmentInput"))

    @builtins.property
    @jsii.member(jsii_name="createEnvironmentProfileInput")
    def create_environment_profile_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentProfile"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateEnvironmentProfile"]]], jsii.get(self, "createEnvironmentProfileInput"))

    @builtins.property
    @jsii.member(jsii_name="createFormTypeInput")
    def create_form_type_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateFormType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateFormType"]]], jsii.get(self, "createFormTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="createGlossaryInput")
    def create_glossary_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateGlossary"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateGlossary"]]], jsii.get(self, "createGlossaryInput"))

    @builtins.property
    @jsii.member(jsii_name="createProjectFromProjectProfileInput")
    def create_project_from_project_profile_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProjectFromProjectProfile"]]], jsii.get(self, "createProjectFromProjectProfileInput"))

    @builtins.property
    @jsii.member(jsii_name="createProjectInput")
    def create_project_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProject"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailCreateProject"]]], jsii.get(self, "createProjectInput"))

    @builtins.property
    @jsii.member(jsii_name="delegateCreateEnvironmentProfileInput")
    def delegate_create_environment_profile_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile"]]], jsii.get(self, "delegateCreateEnvironmentProfileInput"))

    @builtins.property
    @jsii.member(jsii_name="overrideDomainUnitOwnersInput")
    def override_domain_unit_owners_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]], jsii.get(self, "overrideDomainUnitOwnersInput"))

    @builtins.property
    @jsii.member(jsii_name="overrideProjectOwnersInput")
    def override_project_owners_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideProjectOwners"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideProjectOwners"]]], jsii.get(self, "overrideProjectOwnersInput"))

    @builtins.property
    @jsii.member(jsii_name="useAssetTypeInput")
    def use_asset_type_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailUseAssetType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailUseAssetType"]]], jsii.get(self, "useAssetTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetail"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetail"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetail"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8cdd18c6189ca1ef6bab3a6a4c46e5d3c182a16de10939629cac381a920488cf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailOverrideDomainUnitOwners",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailOverrideDomainUnitOwners:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__01cbec04955b46c28b22c645d6c52af8ca1e80e44201d18aa3445d9af6196802)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailOverrideDomainUnitOwners(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailOverrideDomainUnitOwnersList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailOverrideDomainUnitOwnersList",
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
            type_hints = cached_type_hints(_typecheckingstub__0f3fec52c0758016b83274f6894d55f5d0f20af25ec7854bbe5c9b8392312e64)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailOverrideDomainUnitOwnersOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8713a1189bc4e11bac52a2b67121d18efb732b44516474fd50af946e7e7349a6)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailOverrideDomainUnitOwnersOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__802c17bbe8173bee8585f8cfe0f1c090ddc2d34adeab2b9df9c775b37be0fe7b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailOverrideDomainUnitOwnersOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailOverrideDomainUnitOwnersOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__cb922cf5133b31fe6694852fe4a1c2b992817c548005f9c747aa0a2ddbb7aa5c)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__834f9e37f86cf3f0f050bc705d38accddfdc2729487a4b08211f8680e08eb03e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailOverrideDomainUnitOwners"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailOverrideDomainUnitOwners"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailOverrideDomainUnitOwners"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c9b28da00fc8a42e917278ae3633743fb33c3a7a4e19200e2f790514daa5342f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailOverrideProjectOwners",
    jsii_struct_bases=[],
    name_mapping={"include_child_domain_units": "includeChildDomainUnits"},
)
class DatazonePolicyGrantDetailOverrideProjectOwners:
    def __init__(
        self,
        *,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9451475be9816c6ddc417a913be50f16cbc5bf99ea7e6c63bd335a0753150ab1)
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailOverrideProjectOwners(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailOverrideProjectOwnersList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailOverrideProjectOwnersList",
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
            type_hints = cached_type_hints(_typecheckingstub__bf48b24357bf00582b13b03887d929352c71a850898e0404ac2d8228bfce6078)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailOverrideProjectOwnersOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__45f2fceeba123efe3598f31729e809d12dd27905adb283586e8876353d64a754)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailOverrideProjectOwnersOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideProjectOwners"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideProjectOwners"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailOverrideProjectOwners"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7faa257db0cfbdf044ccae7adc5e70a49625ddaa0e906a97e61111436021cb6a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailOverrideProjectOwnersOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailOverrideProjectOwnersOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__657cc9d8465fcba17b84ec50fe0d4d692df8f5bbc4b46a66872cadde2512e5d6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__25a96b92274efc8fe3170700f425800903f74a171c2cb471670d968ef461418a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailOverrideProjectOwners"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailOverrideProjectOwners"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailOverrideProjectOwners"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5be924811aaf17204acd9a29b57fb4408a8093f7a1e718c96a4b8cb769ba6e86)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailUseAssetType",
    jsii_struct_bases=[],
    name_mapping={"domain_unit_id": "domainUnitId"},
)
class DatazonePolicyGrantDetailUseAssetType:
    def __init__(self, *, domain_unit_id: typing.Optional[builtins.str] = None) -> None:
        '''
        :param domain_unit_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_id DatazonePolicyGrant#domain_unit_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0ee38b5db3ae851e046e4f450f1887efc2781fc792359a444fd583884643d0f1)
            check_type(argname="argument domain_unit_id", value=domain_unit_id, expected_type=type_hints["domain_unit_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if domain_unit_id is not None:
            self._values["domain_unit_id"] = domain_unit_id

    @builtins.property
    def domain_unit_id(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_id DatazonePolicyGrant#domain_unit_id}.'''
        result = self._values.get("domain_unit_id")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantDetailUseAssetType(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantDetailUseAssetTypeList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailUseAssetTypeList",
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
            type_hints = cached_type_hints(_typecheckingstub__0ff3bc876edc507bfef57a52ffa911191444d31cf6305628757056a8b9b9573d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantDetailUseAssetTypeOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__63ca87e5fa8879d5c2a5ed29586cc160a84b88d42290f11291d797ae0f78a952)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantDetailUseAssetTypeOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailUseAssetType"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailUseAssetType"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantDetailUseAssetType"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__05a693a634f373604ad9c970caa11c5dfe25e480f1b5ec7c19d6621d86097dc0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantDetailUseAssetTypeOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantDetailUseAssetTypeOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2d640672b310989473724299f5d52b16aa2814b394e2708c25fd447ea17382d2)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetDomainUnitId")
    def reset_domain_unit_id(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDomainUnitId", []))

    @builtins.property
    @jsii.member(jsii_name="domainUnitIdInput")
    def domain_unit_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "domainUnitIdInput"))

    @builtins.property
    @jsii.member(jsii_name="domainUnitId")
    def domain_unit_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "domainUnitId"))

    @domain_unit_id.setter
    def domain_unit_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1f210a3f231a45f15c77afa34ff9d7274fd15423d2f029f80cd2ba34c0eb44d)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "domainUnitId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailUseAssetType"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailUseAssetType"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantDetailUseAssetType"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ebe5f9e1923ed97946ccc2d515c1ad786cf880feab5143858211fef01814d2dd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipal",
    jsii_struct_bases=[],
    name_mapping={
        "domain_unit": "domainUnit",
        "group": "group",
        "project": "project",
        "user": "user",
    },
)
class DatazonePolicyGrantPrincipal:
    def __init__(
        self,
        *,
        domain_unit: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalDomainUnit", typing.Dict[builtins.str, typing.Any]]]]] = None,
        group: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalGroup", typing.Dict[builtins.str, typing.Any]]]]] = None,
        project: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalProject", typing.Dict[builtins.str, typing.Any]]]]] = None,
        user: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalUser", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param domain_unit: domain_unit block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit DatazonePolicyGrant#domain_unit}
        :param group: group block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#group DatazonePolicyGrant#group}
        :param project: project block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project DatazonePolicyGrant#project}
        :param user: user block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#user DatazonePolicyGrant#user}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__99971fd94f17c9c8702d10f11bb76f90e0dabd5a3269c622b738bc8455cbccb5)
            check_type(argname="argument domain_unit", value=domain_unit, expected_type=type_hints["domain_unit"])
            check_type(argname="argument group", value=group, expected_type=type_hints["group"])
            check_type(argname="argument project", value=project, expected_type=type_hints["project"])
            check_type(argname="argument user", value=user, expected_type=type_hints["user"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if domain_unit is not None:
            self._values["domain_unit"] = domain_unit
        if group is not None:
            self._values["group"] = group
        if project is not None:
            self._values["project"] = project
        if user is not None:
            self._values["user"] = user

    @builtins.property
    def domain_unit(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnit"]]]:
        '''domain_unit block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit DatazonePolicyGrant#domain_unit}
        '''
        result = self._values.get("domain_unit")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnit"]]], result)

    @builtins.property
    def group(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalGroup"]]]:
        '''group block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#group DatazonePolicyGrant#group}
        '''
        result = self._values.get("group")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalGroup"]]], result)

    @builtins.property
    def project(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProject"]]]:
        '''project block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project DatazonePolicyGrant#project}
        '''
        result = self._values.get("project")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProject"]]], result)

    @builtins.property
    def user(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUser"]]]:
        '''user block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#user DatazonePolicyGrant#user}
        '''
        result = self._values.get("user")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUser"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipal(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalDomainUnit",
    jsii_struct_bases=[],
    name_mapping={
        "domain_unit_designation": "domainUnitDesignation",
        "all_domain_units_grant_filter": "allDomainUnitsGrantFilter",
        "domain_unit_identifier": "domainUnitIdentifier",
    },
)
class DatazonePolicyGrantPrincipalDomainUnit:
    def __init__(
        self,
        *,
        domain_unit_designation: builtins.str,
        all_domain_units_grant_filter: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter", typing.Dict[builtins.str, typing.Any]]]]] = None,
        domain_unit_identifier: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param domain_unit_designation: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_designation DatazonePolicyGrant#domain_unit_designation}.
        :param all_domain_units_grant_filter: all_domain_units_grant_filter block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#all_domain_units_grant_filter DatazonePolicyGrant#all_domain_units_grant_filter}
        :param domain_unit_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_identifier DatazonePolicyGrant#domain_unit_identifier}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9f1e4de7d90feea11570a8f933876403aadd933af884830a843461002dd3632e)
            check_type(argname="argument domain_unit_designation", value=domain_unit_designation, expected_type=type_hints["domain_unit_designation"])
            check_type(argname="argument all_domain_units_grant_filter", value=all_domain_units_grant_filter, expected_type=type_hints["all_domain_units_grant_filter"])
            check_type(argname="argument domain_unit_identifier", value=domain_unit_identifier, expected_type=type_hints["domain_unit_identifier"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "domain_unit_designation": domain_unit_designation,
        }
        if all_domain_units_grant_filter is not None:
            self._values["all_domain_units_grant_filter"] = all_domain_units_grant_filter
        if domain_unit_identifier is not None:
            self._values["domain_unit_identifier"] = domain_unit_identifier

    @builtins.property
    def domain_unit_designation(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_designation DatazonePolicyGrant#domain_unit_designation}.'''
        result = self._values.get("domain_unit_designation")
        assert result is not None, "Required property 'domain_unit_designation' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def all_domain_units_grant_filter(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]]:
        '''all_domain_units_grant_filter block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#all_domain_units_grant_filter DatazonePolicyGrant#all_domain_units_grant_filter}
        '''
        result = self._values.get("all_domain_units_grant_filter")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]], result)

    @builtins.property
    def domain_unit_identifier(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_identifier DatazonePolicyGrant#domain_unit_identifier}.'''
        result = self._values.get("domain_unit_identifier")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipalDomainUnit(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter",
    jsii_struct_bases=[],
    name_mapping={},
)
class DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter:
    def __init__(self) -> None:
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterList",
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
            type_hints = cached_type_hints(_typecheckingstub__260dcdd55e6c23abe36aba8129c5918efce09c4ffdb1c4b13670b62c86fcdc7a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0e1a9597445943ef8795aa017d900ce6abd89954ececdf08043e513b6d4c82b9)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9b5cf094c0a48f001295f5105e9c6f87ee2a1f229515ae182b9ed6121c9f6c20)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__69883c2ba5ae2a2e35934649987cab332c51395413fc35761b55f41b1d01d307)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__cedfa74d95a592ef84cfa5f4fe1ba8babc5e15a0ea638c5e678840220137918f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalDomainUnitList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalDomainUnitList",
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
            type_hints = cached_type_hints(_typecheckingstub__6ee520ff3aa521582ec7018cb1cc2d5839895f2ee9f9de9c191588a72385a960)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantPrincipalDomainUnitOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__55826bb14459607396f1a3ddc5cd049bbe23eb05fde094bd4cc24fa019ffabed)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalDomainUnitOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnit"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnit"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnit"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__917431bc09d31dbe3eeed949ede07e0dd4191d423fd3473d2c912b809cf1b04c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalDomainUnitOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalDomainUnitOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2f88639d44bfa47101ac9c511c685f23b9eca4764e88e6dbfbd5ff35ec6e732a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAllDomainUnitsGrantFilter")
    def put_all_domain_units_grant_filter(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__22f433e86d23d2cbf4f008978f734bb4980d0d36b17ed7396e22b154cab1b002)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAllDomainUnitsGrantFilter", [value]))

    @jsii.member(jsii_name="resetAllDomainUnitsGrantFilter")
    def reset_all_domain_units_grant_filter(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAllDomainUnitsGrantFilter", []))

    @jsii.member(jsii_name="resetDomainUnitIdentifier")
    def reset_domain_unit_identifier(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDomainUnitIdentifier", []))

    @builtins.property
    @jsii.member(jsii_name="allDomainUnitsGrantFilter")
    def all_domain_units_grant_filter(
        self,
    ) -> "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterList":
        return typing.cast("DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterList", jsii.get(self, "allDomainUnitsGrantFilter"))

    @builtins.property
    @jsii.member(jsii_name="allDomainUnitsGrantFilterInput")
    def all_domain_units_grant_filter_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter"]]], jsii.get(self, "allDomainUnitsGrantFilterInput"))

    @builtins.property
    @jsii.member(jsii_name="domainUnitDesignationInput")
    def domain_unit_designation_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "domainUnitDesignationInput"))

    @builtins.property
    @jsii.member(jsii_name="domainUnitIdentifierInput")
    def domain_unit_identifier_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "domainUnitIdentifierInput"))

    @builtins.property
    @jsii.member(jsii_name="domainUnitDesignation")
    def domain_unit_designation(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "domainUnitDesignation"))

    @domain_unit_designation.setter
    def domain_unit_designation(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__30a9f7c73421c7206ed8be550d41a03a17ae9464a2b04fc11c67a2e187f02e90)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "domainUnitDesignation", value)

    @builtins.property
    @jsii.member(jsii_name="domainUnitIdentifier")
    def domain_unit_identifier(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "domainUnitIdentifier"))

    @domain_unit_identifier.setter
    def domain_unit_identifier(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__633080d08ba9b69ac2a1663c6ac2a81b86b1e44860530999cca26c07598db901)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "domainUnitIdentifier", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalDomainUnit"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalDomainUnit"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalDomainUnit"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__34b87bb72de3885a4e97b8a43aa51eab15dcda70213f1522c44148cce98d78f8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalGroup",
    jsii_struct_bases=[],
    name_mapping={"group_identifier": "groupIdentifier"},
)
class DatazonePolicyGrantPrincipalGroup:
    def __init__(self, *, group_identifier: builtins.str) -> None:
        '''
        :param group_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#group_identifier DatazonePolicyGrant#group_identifier}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d028f82e13076d853cdea669990892ad60e6f7cc63b5a2fadc67e5a219655d6a)
            check_type(argname="argument group_identifier", value=group_identifier, expected_type=type_hints["group_identifier"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "group_identifier": group_identifier,
        }

    @builtins.property
    def group_identifier(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#group_identifier DatazonePolicyGrant#group_identifier}.'''
        result = self._values.get("group_identifier")
        assert result is not None, "Required property 'group_identifier' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipalGroup(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantPrincipalGroupList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalGroupList",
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
            type_hints = cached_type_hints(_typecheckingstub__2dac9ca8abca22e7e14efd798d724767dc6cef6af6ae0e2af2592a8d95afed58)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantPrincipalGroupOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5b754947aec21a7a1b095c0d4ac6925fe61f1986242ce4036f80b1caac407cd7)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalGroupOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalGroup"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalGroup"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalGroup"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f79ae8825b33d08145cb6417a9a73803c139f109b61d3824d8bcb1bcfc1b6d63)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalGroupOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalGroupOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__131625634cb8e7e2795095ee634e6d49201485e5310c1a536193468d85c305e8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="groupIdentifierInput")
    def group_identifier_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "groupIdentifierInput"))

    @builtins.property
    @jsii.member(jsii_name="groupIdentifier")
    def group_identifier(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "groupIdentifier"))

    @group_identifier.setter
    def group_identifier(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3442bbdf1c4ad1fde42301b5ea7faa74ae2ada9658c8206aa3437efc35b5b336)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "groupIdentifier", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalGroup"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalGroup"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalGroup"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d5e29bf72a8f19a7da17660adb8481b95345bd27a15df9d6381ce31863e44ab3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalList",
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
            type_hints = cached_type_hints(_typecheckingstub__ed6b3ef972a57b2cfd824247ca8c28b6fb4d845d64782aeb57b21e92af97cf32)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(self, index: jsii.Number) -> "DatazonePolicyGrantPrincipalOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d412346ce19804e9ee3c22cc86de3f6c390d52f9284f6c14a00826ef4dd0f214)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipal"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipal"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipal"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9520fec565236c1235181556f1388cf12f58733b2cb91d0b1465008627c6ada2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__62a12b5cc828ae00e63cf0c8b88777c05dfe3ee37d4f99cbfef02b8563fe9046)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putDomainUnit")
    def put_domain_unit(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalDomainUnit", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b09e42452e7a9d781f1ee6619d48aee3c949b0d1f62cd01947d0cf22c3a644fe)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDomainUnit", [value]))

    @jsii.member(jsii_name="putGroup")
    def put_group(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalGroup", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c75c5a6618335a239c8e432e59d4e14ae98b017c298aa1c74ec20d4fea495c1b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putGroup", [value]))

    @jsii.member(jsii_name="putProject")
    def put_project(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalProject", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c25618674e41924a0f7aaf34052e155766237bf0602b58b21519a8ab908e00a5)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putProject", [value]))

    @jsii.member(jsii_name="putUser")
    def put_user(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalUser", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a3cf8a47695d9bb91f311720865103d6deebd7f36fd531046edf73e84a9a7849)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putUser", [value]))

    @jsii.member(jsii_name="resetDomainUnit")
    def reset_domain_unit(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDomainUnit", []))

    @jsii.member(jsii_name="resetGroup")
    def reset_group(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetGroup", []))

    @jsii.member(jsii_name="resetProject")
    def reset_project(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetProject", []))

    @jsii.member(jsii_name="resetUser")
    def reset_user(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUser", []))

    @builtins.property
    @jsii.member(jsii_name="domainUnit")
    def domain_unit(self) -> "DatazonePolicyGrantPrincipalDomainUnitList":
        return typing.cast("DatazonePolicyGrantPrincipalDomainUnitList", jsii.get(self, "domainUnit"))

    @builtins.property
    @jsii.member(jsii_name="group")
    def group(self) -> "DatazonePolicyGrantPrincipalGroupList":
        return typing.cast("DatazonePolicyGrantPrincipalGroupList", jsii.get(self, "group"))

    @builtins.property
    @jsii.member(jsii_name="project")
    def project(self) -> "DatazonePolicyGrantPrincipalProjectList":
        return typing.cast("DatazonePolicyGrantPrincipalProjectList", jsii.get(self, "project"))

    @builtins.property
    @jsii.member(jsii_name="user")
    def user(self) -> "DatazonePolicyGrantPrincipalUserList":
        return typing.cast("DatazonePolicyGrantPrincipalUserList", jsii.get(self, "user"))

    @builtins.property
    @jsii.member(jsii_name="domainUnitInput")
    def domain_unit_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnit"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalDomainUnit"]]], jsii.get(self, "domainUnitInput"))

    @builtins.property
    @jsii.member(jsii_name="groupInput")
    def group_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalGroup"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalGroup"]]], jsii.get(self, "groupInput"))

    @builtins.property
    @jsii.member(jsii_name="projectInput")
    def project_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProject"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProject"]]], jsii.get(self, "projectInput"))

    @builtins.property
    @jsii.member(jsii_name="userInput")
    def user_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUser"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUser"]]], jsii.get(self, "userInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipal"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipal"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipal"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c796da2561daa386dff324b32d3028a1a2a8e432a0b49e723f6cd584fee0f059)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalProject",
    jsii_struct_bases=[],
    name_mapping={
        "project_designation": "projectDesignation",
        "domain_unit_filter": "domainUnitFilter",
        "project_identifier": "projectIdentifier",
    },
)
class DatazonePolicyGrantPrincipalProject:
    def __init__(
        self,
        *,
        project_designation: builtins.str,
        domain_unit_filter: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalProjectDomainUnitFilter", typing.Dict[builtins.str, typing.Any]]]]] = None,
        project_identifier: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param project_designation: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project_designation DatazonePolicyGrant#project_designation}.
        :param domain_unit_filter: domain_unit_filter block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_filter DatazonePolicyGrant#domain_unit_filter}
        :param project_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project_identifier DatazonePolicyGrant#project_identifier}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3876fa6a50914f3d2f2bac6a71e566e26d60a94e8feef6fb9c026d26349ea671)
            check_type(argname="argument project_designation", value=project_designation, expected_type=type_hints["project_designation"])
            check_type(argname="argument domain_unit_filter", value=domain_unit_filter, expected_type=type_hints["domain_unit_filter"])
            check_type(argname="argument project_identifier", value=project_identifier, expected_type=type_hints["project_identifier"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "project_designation": project_designation,
        }
        if domain_unit_filter is not None:
            self._values["domain_unit_filter"] = domain_unit_filter
        if project_identifier is not None:
            self._values["project_identifier"] = project_identifier

    @builtins.property
    def project_designation(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project_designation DatazonePolicyGrant#project_designation}.'''
        result = self._values.get("project_designation")
        assert result is not None, "Required property 'project_designation' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def domain_unit_filter(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]]:
        '''domain_unit_filter block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit_filter DatazonePolicyGrant#domain_unit_filter}
        '''
        result = self._values.get("domain_unit_filter")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]], result)

    @builtins.property
    def project_identifier(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#project_identifier DatazonePolicyGrant#project_identifier}.'''
        result = self._values.get("project_identifier")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipalProject(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalProjectDomainUnitFilter",
    jsii_struct_bases=[],
    name_mapping={
        "domain_unit": "domainUnit",
        "include_child_domain_units": "includeChildDomainUnits",
    },
)
class DatazonePolicyGrantPrincipalProjectDomainUnitFilter:
    def __init__(
        self,
        *,
        domain_unit: builtins.str,
        include_child_domain_units: typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]] = None,
    ) -> None:
        '''
        :param domain_unit: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit DatazonePolicyGrant#domain_unit}.
        :param include_child_domain_units: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9910cae235518219b270f6235c30f7b6ec983327acfca5a3bbba85200bfc4775)
            check_type(argname="argument domain_unit", value=domain_unit, expected_type=type_hints["domain_unit"])
            check_type(argname="argument include_child_domain_units", value=include_child_domain_units, expected_type=type_hints["include_child_domain_units"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "domain_unit": domain_unit,
        }
        if include_child_domain_units is not None:
            self._values["include_child_domain_units"] = include_child_domain_units

    @builtins.property
    def domain_unit(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#domain_unit DatazonePolicyGrant#domain_unit}.'''
        result = self._values.get("domain_unit")
        assert result is not None, "Required property 'domain_unit' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def include_child_domain_units(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#include_child_domain_units DatazonePolicyGrant#include_child_domain_units}.'''
        result = self._values.get("include_child_domain_units")
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipalProjectDomainUnitFilter(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantPrincipalProjectDomainUnitFilterList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalProjectDomainUnitFilterList",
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
            type_hints = cached_type_hints(_typecheckingstub__0c95ac3a712d426a5f1246d7057df933c2b5199ae088e77179795d7cbc2cf574)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantPrincipalProjectDomainUnitFilterOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__26fc00c38943da44fe266e549027944a7209c343497afcd9959bba65bb145eb3)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalProjectDomainUnitFilterOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__904abb316327557235a5494ce9663c556396baf0b9f4fcd2444c0958cb981d32)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalProjectDomainUnitFilterOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalProjectDomainUnitFilterOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__299807bc41ff06f8a686af7023f2e0a9ba1f9c86af653a06f57f9c8d061c5ca8)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetIncludeChildDomainUnits")
    def reset_include_child_domain_units(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIncludeChildDomainUnits", []))

    @builtins.property
    @jsii.member(jsii_name="domainUnitInput")
    def domain_unit_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "domainUnitInput"))

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnitsInput")
    def include_child_domain_units_input(
        self,
    ) -> typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]]:
        return typing.cast(typing.Optional[typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]], jsii.get(self, "includeChildDomainUnitsInput"))

    @builtins.property
    @jsii.member(jsii_name="domainUnit")
    def domain_unit(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "domainUnit"))

    @domain_unit.setter
    def domain_unit(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6ef78d7d9b687b275f58de39f9acd27d91f6534d0e8610d4f6f00e50303aa262)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "domainUnit", value)

    @builtins.property
    @jsii.member(jsii_name="includeChildDomainUnits")
    def include_child_domain_units(
        self,
    ) -> typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"]:
        return typing.cast(typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"], jsii.get(self, "includeChildDomainUnits"))

    @include_child_domain_units.setter
    def include_child_domain_units(
        self,
        value: typing.Union[builtins.bool, "_cdktn_78ede62e.IResolvable"],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c3c96f278313cbc69e90b704434d312d5429389804d39b3cc55cafb0696d669c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "includeChildDomainUnits", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__24a93dde8bb891a877f00b909bb35a3d553e3290e482d1e5a848c0eaa41a07a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalProjectList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalProjectList",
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
            type_hints = cached_type_hints(_typecheckingstub__8175694d509ea63e631bea421e52f12c30ec48d1fe9913f94eea28dbfdb9cfd7)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantPrincipalProjectOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2fb15b0cf5ba328071bf068fe0e8ec8f77a9d3a9a6c7454b3f68151a57911139)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalProjectOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProject"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProject"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProject"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__300e78a267bc01f1f3a97ed093d544ac517338f34c7b252d63ad7867d53c735c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalProjectOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalProjectOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__2886211a87c8576e0273049a3451ebdc78eda05de9470a1f9edef6e6e7462b95)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putDomainUnitFilter")
    def put_domain_unit_filter(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalProjectDomainUnitFilter", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c769c6379e74e8362fe544bd53e2083a3464f6ec4ec5190c423556328fa8e3fd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putDomainUnitFilter", [value]))

    @jsii.member(jsii_name="resetDomainUnitFilter")
    def reset_domain_unit_filter(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetDomainUnitFilter", []))

    @jsii.member(jsii_name="resetProjectIdentifier")
    def reset_project_identifier(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetProjectIdentifier", []))

    @builtins.property
    @jsii.member(jsii_name="domainUnitFilter")
    def domain_unit_filter(
        self,
    ) -> "DatazonePolicyGrantPrincipalProjectDomainUnitFilterList":
        return typing.cast("DatazonePolicyGrantPrincipalProjectDomainUnitFilterList", jsii.get(self, "domainUnitFilter"))

    @builtins.property
    @jsii.member(jsii_name="domainUnitFilterInput")
    def domain_unit_filter_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalProjectDomainUnitFilter"]]], jsii.get(self, "domainUnitFilterInput"))

    @builtins.property
    @jsii.member(jsii_name="projectDesignationInput")
    def project_designation_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "projectDesignationInput"))

    @builtins.property
    @jsii.member(jsii_name="projectIdentifierInput")
    def project_identifier_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "projectIdentifierInput"))

    @builtins.property
    @jsii.member(jsii_name="projectDesignation")
    def project_designation(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "projectDesignation"))

    @project_designation.setter
    def project_designation(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__878be44b738d0f30329a8930498a4e419f931e77cc52f7c81d0f39456143f6b0)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "projectDesignation", value)

    @builtins.property
    @jsii.member(jsii_name="projectIdentifier")
    def project_identifier(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "projectIdentifier"))

    @project_identifier.setter
    def project_identifier(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__528c0da3edf7e13f08183065840d99aa64ab79db8753c715f41cb3757b7e5436)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "projectIdentifier", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalProject"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalProject"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalProject"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b8c54deb99ff29e897fd397679fadd845f9b6c9ff85bec93ea8ab295ee977187)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalUser",
    jsii_struct_bases=[],
    name_mapping={
        "all_users_grant_filter": "allUsersGrantFilter",
        "user_identifier": "userIdentifier",
    },
)
class DatazonePolicyGrantPrincipalUser:
    def __init__(
        self,
        *,
        all_users_grant_filter: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter", typing.Dict[builtins.str, typing.Any]]]]] = None,
        user_identifier: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param all_users_grant_filter: all_users_grant_filter block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#all_users_grant_filter DatazonePolicyGrant#all_users_grant_filter}
        :param user_identifier: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#user_identifier DatazonePolicyGrant#user_identifier}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f511d6a152188b7dd39d8183d519c420b32b042ef610952f069999e3567839bc)
            check_type(argname="argument all_users_grant_filter", value=all_users_grant_filter, expected_type=type_hints["all_users_grant_filter"])
            check_type(argname="argument user_identifier", value=user_identifier, expected_type=type_hints["user_identifier"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if all_users_grant_filter is not None:
            self._values["all_users_grant_filter"] = all_users_grant_filter
        if user_identifier is not None:
            self._values["user_identifier"] = user_identifier

    @builtins.property
    def all_users_grant_filter(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]]:
        '''all_users_grant_filter block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#all_users_grant_filter DatazonePolicyGrant#all_users_grant_filter}
        '''
        result = self._values.get("all_users_grant_filter")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]], result)

    @builtins.property
    def user_identifier(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/datazone_policy_grant#user_identifier DatazonePolicyGrant#user_identifier}.'''
        result = self._values.get("user_identifier")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipalUser(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalUserAllUsersGrantFilter",
    jsii_struct_bases=[],
    name_mapping={},
)
class DatazonePolicyGrantPrincipalUserAllUsersGrantFilter:
    def __init__(self) -> None:
        self._values: typing.Dict[builtins.str, typing.Any] = {}

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "DatazonePolicyGrantPrincipalUserAllUsersGrantFilter(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class DatazonePolicyGrantPrincipalUserAllUsersGrantFilterList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalUserAllUsersGrantFilterList",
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
            type_hints = cached_type_hints(_typecheckingstub__04799d33dd54e798c51c9f35ef4da423e4b4c0a43d1a528f988f605f9203dca3)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantPrincipalUserAllUsersGrantFilterOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d9504f970fbead686f40dd153bee672af10d2b4e3e425d7eb73ed784d314ba9d)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalUserAllUsersGrantFilterOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__22484dbd902fec8bcca8e933a2b424d236154ad67f75e296947a209050902662)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalUserAllUsersGrantFilterOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalUserAllUsersGrantFilterOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__15c67ae06bc2d07dd1f94c45d2e3f62309205e5b98812102804141a009294937)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7e824ae2e507f3a0f4ff2b9a88656f353a0f73e7fe9c6ac49ff581a848a07346)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalUserList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalUserList",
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
            type_hints = cached_type_hints(_typecheckingstub__dec2250e4d71d80edc0c381b9dc7bf6b3b5bb5c20661e6fdd99955c0f0023341)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "DatazonePolicyGrantPrincipalUserOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__094c6eac6dcbce8a494ffb08a58051b9b0667840ae27b5e8a39604f31a9e9878)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("DatazonePolicyGrantPrincipalUserOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUser"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUser"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUser"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b4285baa2a8582c8fe58bfd79bd8f2df7f41e64d6fb0751e309c96d42cfff8e)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class DatazonePolicyGrantPrincipalUserOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.datazonePolicyGrant.DatazonePolicyGrantPrincipalUserOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__1df556b9861c4e083638f031683a984987de89b6ff05e4ebf9670ee399a259e0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putAllUsersGrantFilter")
    def put_all_users_grant_filter(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__7c4a77a6dcd9139bc7e33c78d6302a568a9ed555efc6bb07451c8c9f0bfdae85)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putAllUsersGrantFilter", [value]))

    @jsii.member(jsii_name="resetAllUsersGrantFilter")
    def reset_all_users_grant_filter(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetAllUsersGrantFilter", []))

    @jsii.member(jsii_name="resetUserIdentifier")
    def reset_user_identifier(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetUserIdentifier", []))

    @builtins.property
    @jsii.member(jsii_name="allUsersGrantFilter")
    def all_users_grant_filter(
        self,
    ) -> "DatazonePolicyGrantPrincipalUserAllUsersGrantFilterList":
        return typing.cast("DatazonePolicyGrantPrincipalUserAllUsersGrantFilterList", jsii.get(self, "allUsersGrantFilter"))

    @builtins.property
    @jsii.member(jsii_name="allUsersGrantFilterInput")
    def all_users_grant_filter_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["DatazonePolicyGrantPrincipalUserAllUsersGrantFilter"]]], jsii.get(self, "allUsersGrantFilterInput"))

    @builtins.property
    @jsii.member(jsii_name="userIdentifierInput")
    def user_identifier_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "userIdentifierInput"))

    @builtins.property
    @jsii.member(jsii_name="userIdentifier")
    def user_identifier(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "userIdentifier"))

    @user_identifier.setter
    def user_identifier(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4f815c73c1afd2d17ff561792828ecc725dc54c37e170c0f073fce0966411cf6)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "userIdentifier", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalUser"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalUser"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "DatazonePolicyGrantPrincipalUser"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__89b9d64c59405b5b3672ffd3a04d953672c77a0c6e5039b8a16bec4ad6fa76a3)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "DatazonePolicyGrant",
    "DatazonePolicyGrantConfig",
    "DatazonePolicyGrantDetail",
    "DatazonePolicyGrantDetailAddToProjectMemberPool",
    "DatazonePolicyGrantDetailAddToProjectMemberPoolList",
    "DatazonePolicyGrantDetailAddToProjectMemberPoolOutputReference",
    "DatazonePolicyGrantDetailCreateAssetType",
    "DatazonePolicyGrantDetailCreateAssetTypeList",
    "DatazonePolicyGrantDetailCreateAssetTypeOutputReference",
    "DatazonePolicyGrantDetailCreateDomainUnit",
    "DatazonePolicyGrantDetailCreateDomainUnitList",
    "DatazonePolicyGrantDetailCreateDomainUnitOutputReference",
    "DatazonePolicyGrantDetailCreateEnvironment",
    "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint",
    "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintList",
    "DatazonePolicyGrantDetailCreateEnvironmentFromBlueprintOutputReference",
    "DatazonePolicyGrantDetailCreateEnvironmentList",
    "DatazonePolicyGrantDetailCreateEnvironmentOutputReference",
    "DatazonePolicyGrantDetailCreateEnvironmentProfile",
    "DatazonePolicyGrantDetailCreateEnvironmentProfileList",
    "DatazonePolicyGrantDetailCreateEnvironmentProfileOutputReference",
    "DatazonePolicyGrantDetailCreateFormType",
    "DatazonePolicyGrantDetailCreateFormTypeList",
    "DatazonePolicyGrantDetailCreateFormTypeOutputReference",
    "DatazonePolicyGrantDetailCreateGlossary",
    "DatazonePolicyGrantDetailCreateGlossaryList",
    "DatazonePolicyGrantDetailCreateGlossaryOutputReference",
    "DatazonePolicyGrantDetailCreateProject",
    "DatazonePolicyGrantDetailCreateProjectFromProjectProfile",
    "DatazonePolicyGrantDetailCreateProjectFromProjectProfileList",
    "DatazonePolicyGrantDetailCreateProjectFromProjectProfileOutputReference",
    "DatazonePolicyGrantDetailCreateProjectList",
    "DatazonePolicyGrantDetailCreateProjectOutputReference",
    "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile",
    "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileList",
    "DatazonePolicyGrantDetailDelegateCreateEnvironmentProfileOutputReference",
    "DatazonePolicyGrantDetailList",
    "DatazonePolicyGrantDetailOutputReference",
    "DatazonePolicyGrantDetailOverrideDomainUnitOwners",
    "DatazonePolicyGrantDetailOverrideDomainUnitOwnersList",
    "DatazonePolicyGrantDetailOverrideDomainUnitOwnersOutputReference",
    "DatazonePolicyGrantDetailOverrideProjectOwners",
    "DatazonePolicyGrantDetailOverrideProjectOwnersList",
    "DatazonePolicyGrantDetailOverrideProjectOwnersOutputReference",
    "DatazonePolicyGrantDetailUseAssetType",
    "DatazonePolicyGrantDetailUseAssetTypeList",
    "DatazonePolicyGrantDetailUseAssetTypeOutputReference",
    "DatazonePolicyGrantPrincipal",
    "DatazonePolicyGrantPrincipalDomainUnit",
    "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter",
    "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterList",
    "DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilterOutputReference",
    "DatazonePolicyGrantPrincipalDomainUnitList",
    "DatazonePolicyGrantPrincipalDomainUnitOutputReference",
    "DatazonePolicyGrantPrincipalGroup",
    "DatazonePolicyGrantPrincipalGroupList",
    "DatazonePolicyGrantPrincipalGroupOutputReference",
    "DatazonePolicyGrantPrincipalList",
    "DatazonePolicyGrantPrincipalOutputReference",
    "DatazonePolicyGrantPrincipalProject",
    "DatazonePolicyGrantPrincipalProjectDomainUnitFilter",
    "DatazonePolicyGrantPrincipalProjectDomainUnitFilterList",
    "DatazonePolicyGrantPrincipalProjectDomainUnitFilterOutputReference",
    "DatazonePolicyGrantPrincipalProjectList",
    "DatazonePolicyGrantPrincipalProjectOutputReference",
    "DatazonePolicyGrantPrincipalUser",
    "DatazonePolicyGrantPrincipalUserAllUsersGrantFilter",
    "DatazonePolicyGrantPrincipalUserAllUsersGrantFilterList",
    "DatazonePolicyGrantPrincipalUserAllUsersGrantFilterOutputReference",
    "DatazonePolicyGrantPrincipalUserList",
    "DatazonePolicyGrantPrincipalUserOutputReference",
]

publication.publish()

def _typecheckingstub__67d0ded60f9061de4ca1eb479f617726649e7e7ef34ae3d98d5a1810f2e285eb(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    domain_identifier: builtins.str,
    entity_identifier: builtins.str,
    entity_type: builtins.str,
    policy_type: builtins.str,
    detail: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetail, typing.Dict[builtins.str, typing.Any]]]]] = None,
    principal: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipal, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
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

def _typecheckingstub__3bc71d84b420a67e4bbab322f66ae1317324e59f5a15972e9f872a33770e7dbd(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ccb414145f07dda033a16359108ad651042924b547f785449e04d9026624d7a8(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetail, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1bfccfb9272696458c3f351c323bd56d5c6fd17ac04f3c7ee7c6fa6d348c971c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipal, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b6a376181fae4f6761e93073bc1ff91bcac8378a69c77a4bb3cb17391e319e9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__de3c871ed0658f28c25258e2a4e59f08d70d625d07e6c6e7449b8ccbe7830ac6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e74dde4e73d0e44a881d9841943579a617bccf81ff02aa47d966624ac56f5ae9(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__11ba85bf21c505616c50fe6e86ec5514b0d36d3eb8d78d6f0a438c157c5408ba(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__528dad53f64e7d2cb42d2aa7fe8bf2f175de57e86cc4694a6db74cf885689b57(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9e5d5b8422c1b91d1c415489c10c7e07d6ec8458a989106762ea4c719bed5c86(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    domain_identifier: builtins.str,
    entity_identifier: builtins.str,
    entity_type: builtins.str,
    policy_type: builtins.str,
    detail: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetail, typing.Dict[builtins.str, typing.Any]]]]] = None,
    principal: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipal, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f475804a645f6d6641640908fc62e85a60cf4c52e328eb3a343a87ff2de7440c(
    *,
    add_to_project_member_pool: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailAddToProjectMemberPool, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_asset_type: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateAssetType, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_domain_unit: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateDomainUnit, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_environment: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateEnvironment, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_environment_from_blueprint: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_environment_profile: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateEnvironmentProfile, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_form_type: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateFormType, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_glossary: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateGlossary, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_project: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateProject, typing.Dict[builtins.str, typing.Any]]]]] = None,
    create_project_from_project_profile: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateProjectFromProjectProfile, typing.Dict[builtins.str, typing.Any]]]]] = None,
    delegate_create_environment_profile: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile, typing.Dict[builtins.str, typing.Any]]]]] = None,
    override_domain_unit_owners: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailOverrideDomainUnitOwners, typing.Dict[builtins.str, typing.Any]]]]] = None,
    override_project_owners: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailOverrideProjectOwners, typing.Dict[builtins.str, typing.Any]]]]] = None,
    use_asset_type: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailUseAssetType, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b0380673ac667588999e0efcb667a18cb6c6147af93dde7ce53a032473f6da5c(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ef6a60148d541aa96a351d590684ecf0b7b9c169a80d3fb9acffdbf989752041(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83f732942f9cbb6cba406b65a8ce1885a7816f0f64a5f09fb5e3bf1a63be789f(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9391a3f82844e5c0121421e47c81f7178f6d44cb5cffa06183cbb0175ff67437(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailAddToProjectMemberPool]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__58c2d9d295277af592e04d4c5f1e4ebba2a005a7181a0e34c1f1d8168800e589(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__04c6a5f3b4760be3ec7292907d90ab7862cbb59bdd7cfbd23b20a40fce5d4f16(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4050bb9d9b654475e719d295874d4a0a3c4a4521ccacd00e07514aa737a103cb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailAddToProjectMemberPool]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d2efbb94daf6ae826c6defc90178d70477255fc1089ec2f78e5b015b525933aa(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__af86d6fac162e875717eb122cf789c5a0ed1f26b4df680fb7604a5616217b3d6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__da2dfc5011c3b052552a6be2eb340817f0e0709916c5395f80c2531e1e5c5ee5(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f9c9d9954ddae126c741853478b4040bc1b18248fa7e91074371ff7273aa010f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateAssetType]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__52da76c0e03fdb13a3b013a7e4974a2742ecb1f9f6e41267e7952ece0917b2ef(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__163b0af37be8013facc68b618ac05095813f7d800659ed24004e7418bb2082e6(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7bb02cda2d9c614df185db828c3415f020559cd718b02c6f62334d19d82aaacb(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateAssetType]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0e59db811ece120abcda6897824d4e531e7283a6a1f410dace3d3b2f272b4c34(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cd74aeb81fa170a7509c2e417ab3ac3016add5792269d056948641e0c1fbe494(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__120dc9b4d89901e0fbf91ac8a925521bb2cc12157ac5db96f22e65da899576e7(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__49f4f862b6c16ba35184f305dfe005ce108a62c321c894c7c6ff2332a7e4e087(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateDomainUnit]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1fa061bb2e484ca1d640a972536bc4be4fcb718ce10ffd9d1a8828e02de708fd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__84b3c07e276de98aceb95c194498acde26d14d3449b7bae1994ccebfa271538d(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3ca7bc4663b1455485a6d880931f05ab383cd375bb9ec5f7d78178b2c4c05d5e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateDomainUnit]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__256f5cee8c66f49a1d48fbba506ddb97ba578b747ab3f5cf6203407a4fc7b263(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__23e6d6cb819220812b91592a740258fecd3d3c6fc39aece00884b916541a4de4(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__635627ce93581d99206a10c44547d1c63cb1fef46d9a66a1ceec89cea0f75f8e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__848f17ebf4f311d0cfb8a2649f55bcdf813efd45580e4f1ae644bb76fe62e228(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a1c276329a37109b6704f6bbe270f858306a2e3e7b7c21c61d4dbbd2c0c84f34(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__36aab626bb6b1207dde44b34811a47014cac557f2383141fbb94220bae51884f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2cb01f42bb1fcb3ef6f13dc0db9ad33667a7a2d7887ce77ed358825d222c02d0(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1feaa531bffc8c45275b09f13def78c86bacb2f751482f3c7f7adde80872a8d9(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateEnvironment]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6c74fb7b8fd6e51058b74332a519f4c9604400d5a4a3b1243639701c1386b2af(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__17759664c9fb5aaf2a8f5867b677de438f04ea2aa5bad053ef6449547ea03948(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateEnvironment]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3cedb8935058dfb5ae89cc4e2f612541a6f5743f0015ab7031d3b9df6784d068(
    *,
    domain_unit_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4d0a3e6813c86759562c49e694cc6ad28739e7e1104f26c32a4d9b9aeb610f8c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__02e89146ca952d27fa7a2fec4c9224ccd686b066f1a33d8f2b48236b4c347f2b(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e7cbcafcafd5f8c12de65ac0c4b8a2e9e49e4064288b224614b0f9f4db3cebfa(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateEnvironmentProfile]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__90eb99e41a8d9813aa58ebe1cb40616e4727cd86962aa4a31c70d26a5aa4a549(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d7526dd6dc51ba79ca29838b0e063e331ecdea15e8c63bf24c6654456b85a1ea(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bf5aa3b8977c311e52fee960ed03f1e52e3e604a9f26cb727e97397eb35f55ba(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateEnvironmentProfile]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3d34dbe1e6422159a63ac3c1ea9402559c4c930785ff41b68a38fe868abc65b4(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7220c853329ea9bd6c829a9ea68e5599a8da11ff6fefc91c5263db8c72b786bd(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__febc5f55ac6d65138a881a8ce1fee83679c537f3bf04278f7f1bc5d08a87138d(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2beba77e27258ef3682c0b6861fdfc31f97dd13f7971780264c8f3a641248c55(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateFormType]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25169e6758b612c9136c15bb844167de3470b74fe768d2fa3dbcd03974b7c818(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0b9d2a069013c6a7b7ed76747b932655ed8a96b9128d75944d04f34d938966ff(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1bc7a6e96b659a80eead33e53c9631ee31d1b3c08092b148d6d308263141d3aa(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateFormType]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3440f9269d4a3b97553752cb79204862c1e335ecba8d0e4a0a3cb26836a1a09a(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d728abf3197657c36eb15fc6756e80ada910c78f7912aa89325603cf5eb49579(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__98580306293163b99c9b0c86ca9f13c9c4b0da1089510547af474c9c4d464621(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1cdd839db3c0de15d13d06d723df397ff006544877341e9d83d68397a67346e9(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateGlossary]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7ed6874833719dfeda0d1911387a80917831f167011ee3b0e36fdd860a51159b(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1f070102587250a08e5fe819d03973c8bf33f362979a60d37f4fca0936a4278f(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__67aba2e522edfae60f288e66631d8436a2fa64e21d7bee74a1ac8805ce332606(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateGlossary]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7441d3ebbe8a89fa296e8e6745c87eac87ab1eff2fbc26fbf3ddbc5e1e9af47d(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b050e30578cb8f5214bc504094ea8e159af741eae7435373b4f9d821386bd76f(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
    project_profiles: typing.Optional[typing.Sequence[builtins.str]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2caea496b5949d026f86756d3d3438e2beb952c0690c0226ed55b6ae94f3563d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2cf9f3f2df45122185c330abe1ef3610192a1f714ab1e6dfe7cbea53a2969650(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2f5334445667f1be0ae98af6ef12550e488540d3e3b93028b31ea80deb5c478(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateProjectFromProjectProfile]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8ec373a28a2167cf50e83cabd014e8d0790dd39f1fdb90ed9e7aa70e4987f7a4(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__177e08d8bbee54fa44359a29c5e63baa5ae25834d2d3416443ef1ad9a90c04b7(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__fcb33b64e18e4dd2f0daab26f0e103d7cb4fe4870d7524ffacc7149d3b9e5a3b(
    value: typing.List[builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8a85fdd8186582bcb9ee7f23c95ebd05e50b1c126ebec88513c73dff1042a403(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateProjectFromProjectProfile]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e83d769838a1fce0b9f601ad35c12697d16d9047907018f07b2db7142374112c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f03bc114b5c0aedcb0a7bcdcacbd5e5dd1193357359163d961b6a633daa71115(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8af7f9a43c7a1d089a93b105db13a55c911d3aebc5bc5a0e9299e1569aa9a77a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailCreateProject]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f384664d1f55ce137f9d22168182ece9f8fe7c96f14bfa4c68e6e7dad1b03327(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7b8bfb3d0e9914c2c8c926b4ffbb1de59ac7e579947bdde70367f9d4efeba3fd(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8a374d8e3400fa83d7a2b05b0a53485ff4951c4c637378929702e000ce62b88b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailCreateProject]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c221fb0134d760f751714b8a401041e64ded68b4a72807c14eb2f144218cf6a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__687c19636afa3303cf3df7486d3b40a7d07922fc998a444d00829694afb975be(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e8ada4d2b95a93a3b1f0a154f75a730804528f360deb7500875f22fe19849daa(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a88a5cb435374fe9cb5943fd8a7bff48976a39f296b516d90a917773b4471840(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b6fd5558ff458b4ca6447a9eba7731c1f76a8a1168f1c87d2d236b5d4c1491c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5752c20e3132d2cc2697362e6d137b3992ae728c04e76f576668bc6f200e70ee(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4025d2f29f402ad222723f06cfb69bb7f844b27208e39aff01ec12cc1bbd6452(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26be36445d5d16522bffa663c20e06e5ec239d021ab0f7ce514b5b11ee8bf8ce(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetail]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__90e05ba10f7b9b2ebc27de0ea7e7ec3945d93e121c3b4ae13c88336afeebd091(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c5179ad7c735013b3da6c83eb4e3740b5c78f233dd84b7bd1eb50e6a6d34fbf1(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailAddToProjectMemberPool, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__86388704156e7efa74eb11b14b044d3b8eb04841089b3125a20f7d41961a783d(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateAssetType, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__91beb9db8e5c607326c33c74801956654b62055181cac3afbbb75d3ff2774cc2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateDomainUnit, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e34fb6377fddb7e82a6e4056d37f9a7c71094f5b55b8da2c2f89183761996b60(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateEnvironment, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b26c4cdced57854b2d06d60d781f690a254cbcec97546cf64172a01fc4d3345(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateEnvironmentFromBlueprint, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__83566890b006d11d5b379b3e5a2fa05661785fa90a231a69999824f56d5535ec(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateEnvironmentProfile, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2aef704b7bcd73c59108fd96c00839c0ab83d7bd8d0e227d34866548d01857f(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateFormType, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__58c4b7d4ec9535e1376dc84931337bc47193b611525b813820f12e1f62339c54(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateGlossary, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__07d72fe0db63003b2ea48e04c82d6a3eda4d0237db5348b60ed42c7982292d50(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateProject, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a01a0d2d1628b2dab84642adf88c0d56b6aa0ee9f6701b25694a81aa10b154a4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailCreateProjectFromProjectProfile, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d7adb037afe0e91d0c3b6f81e57f99d7339fc880a56a6dca9240b2c705c29b50(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailDelegateCreateEnvironmentProfile, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30f97a7526a6f0ab2f115a290043ae766f7b808281e70a1d711f61c944fd96ed(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailOverrideDomainUnitOwners, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25ece8e293b6948c925fee45d166e85cea7657333b7afcb119f7be2d7ff5e7d2(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailOverrideProjectOwners, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f5774d41abf586c749c29b436c0b07f46b8662d4f26bdf5868db6f30c2a28894(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantDetailUseAssetType, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8cdd18c6189ca1ef6bab3a6a4c46e5d3c182a16de10939629cac381a920488cf(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetail]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__01cbec04955b46c28b22c645d6c52af8ca1e80e44201d18aa3445d9af6196802(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f3fec52c0758016b83274f6894d55f5d0f20af25ec7854bbe5c9b8392312e64(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8713a1189bc4e11bac52a2b67121d18efb732b44516474fd50af946e7e7349a6(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__802c17bbe8173bee8585f8cfe0f1c090ddc2d34adeab2b9df9c775b37be0fe7b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailOverrideDomainUnitOwners]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cb922cf5133b31fe6694852fe4a1c2b992817c548005f9c747aa0a2ddbb7aa5c(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__834f9e37f86cf3f0f050bc705d38accddfdc2729487a4b08211f8680e08eb03e(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c9b28da00fc8a42e917278ae3633743fb33c3a7a4e19200e2f790514daa5342f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailOverrideDomainUnitOwners]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9451475be9816c6ddc417a913be50f16cbc5bf99ea7e6c63bd335a0753150ab1(
    *,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__bf48b24357bf00582b13b03887d929352c71a850898e0404ac2d8228bfce6078(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__45f2fceeba123efe3598f31729e809d12dd27905adb283586e8876353d64a754(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7faa257db0cfbdf044ccae7adc5e70a49625ddaa0e906a97e61111436021cb6a(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailOverrideProjectOwners]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__657cc9d8465fcba17b84ec50fe0d4d692df8f5bbc4b46a66872cadde2512e5d6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__25a96b92274efc8fe3170700f425800903f74a171c2cb471670d968ef461418a(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5be924811aaf17204acd9a29b57fb4408a8093f7a1e718c96a4b8cb769ba6e86(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailOverrideProjectOwners]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ee38b5db3ae851e046e4f450f1887efc2781fc792359a444fd583884643d0f1(
    *,
    domain_unit_id: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ff3bc876edc507bfef57a52ffa911191444d31cf6305628757056a8b9b9573d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__63ca87e5fa8879d5c2a5ed29586cc160a84b88d42290f11291d797ae0f78a952(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__05a693a634f373604ad9c970caa11c5dfe25e480f1b5ec7c19d6621d86097dc0(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantDetailUseAssetType]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d640672b310989473724299f5d52b16aa2814b394e2708c25fd447ea17382d2(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1f210a3f231a45f15c77afa34ff9d7274fd15423d2f029f80cd2ba34c0eb44d(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ebe5f9e1923ed97946ccc2d515c1ad786cf880feab5143858211fef01814d2dd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantDetailUseAssetType]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__99971fd94f17c9c8702d10f11bb76f90e0dabd5a3269c622b738bc8455cbccb5(
    *,
    domain_unit: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalDomainUnit, typing.Dict[builtins.str, typing.Any]]]]] = None,
    group: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalGroup, typing.Dict[builtins.str, typing.Any]]]]] = None,
    project: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalProject, typing.Dict[builtins.str, typing.Any]]]]] = None,
    user: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalUser, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9f1e4de7d90feea11570a8f933876403aadd933af884830a843461002dd3632e(
    *,
    domain_unit_designation: builtins.str,
    all_domain_units_grant_filter: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter, typing.Dict[builtins.str, typing.Any]]]]] = None,
    domain_unit_identifier: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__260dcdd55e6c23abe36aba8129c5918efce09c4ffdb1c4b13670b62c86fcdc7a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0e1a9597445943ef8795aa017d900ce6abd89954ececdf08043e513b6d4c82b9(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9b5cf094c0a48f001295f5105e9c6f87ee2a1f229515ae182b9ed6121c9f6c20(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__69883c2ba5ae2a2e35934649987cab332c51395413fc35761b55f41b1d01d307(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cedfa74d95a592ef84cfa5f4fe1ba8babc5e15a0ea638c5e678840220137918f(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ee520ff3aa521582ec7018cb1cc2d5839895f2ee9f9de9c191588a72385a960(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__55826bb14459607396f1a3ddc5cd049bbe23eb05fde094bd4cc24fa019ffabed(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__917431bc09d31dbe3eeed949ede07e0dd4191d423fd3473d2c912b809cf1b04c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipalDomainUnit]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2f88639d44bfa47101ac9c511c685f23b9eca4764e88e6dbfbd5ff35ec6e732a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__22f433e86d23d2cbf4f008978f734bb4980d0d36b17ed7396e22b154cab1b002(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalDomainUnitAllDomainUnitsGrantFilter, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__30a9f7c73421c7206ed8be550d41a03a17ae9464a2b04fc11c67a2e187f02e90(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__633080d08ba9b69ac2a1663c6ac2a81b86b1e44860530999cca26c07598db901(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__34b87bb72de3885a4e97b8a43aa51eab15dcda70213f1522c44148cce98d78f8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipalDomainUnit]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d028f82e13076d853cdea669990892ad60e6f7cc63b5a2fadc67e5a219655d6a(
    *,
    group_identifier: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2dac9ca8abca22e7e14efd798d724767dc6cef6af6ae0e2af2592a8d95afed58(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5b754947aec21a7a1b095c0d4ac6925fe61f1986242ce4036f80b1caac407cd7(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f79ae8825b33d08145cb6417a9a73803c139f109b61d3824d8bcb1bcfc1b6d63(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipalGroup]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__131625634cb8e7e2795095ee634e6d49201485e5310c1a536193468d85c305e8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3442bbdf1c4ad1fde42301b5ea7faa74ae2ada9658c8206aa3437efc35b5b336(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d5e29bf72a8f19a7da17660adb8481b95345bd27a15df9d6381ce31863e44ab3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipalGroup]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ed6b3ef972a57b2cfd824247ca8c28b6fb4d845d64782aeb57b21e92af97cf32(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d412346ce19804e9ee3c22cc86de3f6c390d52f9284f6c14a00826ef4dd0f214(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9520fec565236c1235181556f1388cf12f58733b2cb91d0b1465008627c6ada2(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipal]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__62a12b5cc828ae00e63cf0c8b88777c05dfe3ee37d4f99cbfef02b8563fe9046(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b09e42452e7a9d781f1ee6619d48aee3c949b0d1f62cd01947d0cf22c3a644fe(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalDomainUnit, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c75c5a6618335a239c8e432e59d4e14ae98b017c298aa1c74ec20d4fea495c1b(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalGroup, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c25618674e41924a0f7aaf34052e155766237bf0602b58b21519a8ab908e00a5(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalProject, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3cf8a47695d9bb91f311720865103d6deebd7f36fd531046edf73e84a9a7849(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalUser, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c796da2561daa386dff324b32d3028a1a2a8e432a0b49e723f6cd584fee0f059(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipal]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3876fa6a50914f3d2f2bac6a71e566e26d60a94e8feef6fb9c026d26349ea671(
    *,
    project_designation: builtins.str,
    domain_unit_filter: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalProjectDomainUnitFilter, typing.Dict[builtins.str, typing.Any]]]]] = None,
    project_identifier: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9910cae235518219b270f6235c30f7b6ec983327acfca5a3bbba85200bfc4775(
    *,
    domain_unit: builtins.str,
    include_child_domain_units: typing.Optional[typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c95ac3a712d426a5f1246d7057df933c2b5199ae088e77179795d7cbc2cf574(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__26fc00c38943da44fe266e549027944a7209c343497afcd9959bba65bb145eb3(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__904abb316327557235a5494ce9663c556396baf0b9f4fcd2444c0958cb981d32(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipalProjectDomainUnitFilter]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__299807bc41ff06f8a686af7023f2e0a9ba1f9c86af653a06f57f9c8d061c5ca8(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6ef78d7d9b687b275f58de39f9acd27d91f6534d0e8610d4f6f00e50303aa262(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c3c96f278313cbc69e90b704434d312d5429389804d39b3cc55cafb0696d669c(
    value: typing.Union[builtins.bool, _cdktn_78ede62e.IResolvable],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__24a93dde8bb891a877f00b909bb35a3d553e3290e482d1e5a848c0eaa41a07a4(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipalProjectDomainUnitFilter]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8175694d509ea63e631bea421e52f12c30ec48d1fe9913f94eea28dbfdb9cfd7(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2fb15b0cf5ba328071bf068fe0e8ec8f77a9d3a9a6c7454b3f68151a57911139(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__300e78a267bc01f1f3a97ed093d544ac517338f34c7b252d63ad7867d53c735c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipalProject]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2886211a87c8576e0273049a3451ebdc78eda05de9470a1f9edef6e6e7462b95(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c769c6379e74e8362fe544bd53e2083a3464f6ec4ec5190c423556328fa8e3fd(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalProjectDomainUnitFilter, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__878be44b738d0f30329a8930498a4e419f931e77cc52f7c81d0f39456143f6b0(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__528c0da3edf7e13f08183065840d99aa64ab79db8753c715f41cb3757b7e5436(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b8c54deb99ff29e897fd397679fadd845f9b6c9ff85bec93ea8ab295ee977187(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipalProject]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f511d6a152188b7dd39d8183d519c420b32b042ef610952f069999e3567839bc(
    *,
    all_users_grant_filter: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalUserAllUsersGrantFilter, typing.Dict[builtins.str, typing.Any]]]]] = None,
    user_identifier: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__04799d33dd54e798c51c9f35ef4da423e4b4c0a43d1a528f988f605f9203dca3(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d9504f970fbead686f40dd153bee672af10d2b4e3e425d7eb73ed784d314ba9d(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__22484dbd902fec8bcca8e933a2b424d236154ad67f75e296947a209050902662(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipalUserAllUsersGrantFilter]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__15c67ae06bc2d07dd1f94c45d2e3f62309205e5b98812102804141a009294937(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7e824ae2e507f3a0f4ff2b9a88656f353a0f73e7fe9c6ac49ff581a848a07346(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipalUserAllUsersGrantFilter]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__dec2250e4d71d80edc0c381b9dc7bf6b3b5bb5c20661e6fdd99955c0f0023341(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__094c6eac6dcbce8a494ffb08a58051b9b0667840ae27b5e8a39604f31a9e9878(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b4285baa2a8582c8fe58bfd79bd8f2df7f41e64d6fb0751e309c96d42cfff8e(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[DatazonePolicyGrantPrincipalUser]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1df556b9861c4e083638f031683a984987de89b6ff05e4ebf9670ee399a259e0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__7c4a77a6dcd9139bc7e33c78d6302a568a9ed555efc6bb07451c8c9f0bfdae85(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[DatazonePolicyGrantPrincipalUserAllUsersGrantFilter, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4f815c73c1afd2d17ff561792828ecc725dc54c37e170c0f073fce0966411cf6(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__89b9d64c59405b5b3672ffd3a04d953672c77a0c6e5039b8a16bec4ad6fa76a3(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, DatazonePolicyGrantPrincipalUser]],
) -> None:
    """Type checking stubs"""
    pass
