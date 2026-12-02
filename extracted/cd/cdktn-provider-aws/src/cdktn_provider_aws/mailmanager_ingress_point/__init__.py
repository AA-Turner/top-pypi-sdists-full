r'''
# `aws_mailmanager_ingress_point`

Refer to the Terraform Registry for docs: [`aws_mailmanager_ingress_point`](https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point).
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


class MailmanagerIngressPoint(
    _cdktn_78ede62e.TerraformResource,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPoint",
):
    '''Represents a {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point aws_mailmanager_ingress_point}.'''

    def __init__(
        self,
        scope: "_constructs_77d1e7e8.Construct",
        id: builtins.str,
        *,
        name: builtins.str,
        rule_set_id: builtins.str,
        traffic_policy_id: builtins.str,
        type: builtins.str,
        ingress_point_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointIngressPointConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        network_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointNetworkConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        status_to_update: typing.Optional[builtins.str] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["MailmanagerIngressPointTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        tls_policy: typing.Optional[builtins.str] = None,
        connection: typing.Optional[typing.Union[typing.Union["_cdktn_78ede62e.SSHProvisionerConnection", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.WinrmProvisionerConnection", typing.Dict[builtins.str, typing.Any]]]] = None,
        count: typing.Optional[typing.Union[jsii.Number, "_cdktn_78ede62e.TerraformCount"]] = None,
        depends_on: typing.Optional[typing.Sequence["_cdktn_78ede62e.ITerraformDependable"]] = None,
        for_each: typing.Optional["_cdktn_78ede62e.ITerraformIterator"] = None,
        lifecycle: typing.Optional[typing.Union["_cdktn_78ede62e.TerraformResourceLifecycle", typing.Dict[builtins.str, typing.Any]]] = None,
        provider: typing.Optional["_cdktn_78ede62e.TerraformProvider"] = None,
        provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union["_cdktn_78ede62e.FileProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.LocalExecProvisioner", typing.Dict[builtins.str, typing.Any]], typing.Union["_cdktn_78ede62e.RemoteExecProvisioner", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''Create a new {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point aws_mailmanager_ingress_point} Resource.

        :param scope: The scope in which to define this construct.
        :param id: The scoped construct ID. Must be unique amongst siblings in the same scope
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#name MailmanagerIngressPoint#name}.
        :param rule_set_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#rule_set_id MailmanagerIngressPoint#rule_set_id}.
        :param traffic_policy_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#traffic_policy_id MailmanagerIngressPoint#traffic_policy_id}.
        :param type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#type MailmanagerIngressPoint#type}.
        :param ingress_point_configuration: ingress_point_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#ingress_point_configuration MailmanagerIngressPoint#ingress_point_configuration}
        :param network_configuration: network_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#network_configuration MailmanagerIngressPoint#network_configuration}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#region MailmanagerIngressPoint#region}
        :param status_to_update: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#status_to_update MailmanagerIngressPoint#status_to_update}.
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tags MailmanagerIngressPoint#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#timeouts MailmanagerIngressPoint#timeouts}
        :param tls_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tls_policy MailmanagerIngressPoint#tls_policy}.
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__bdfa8cd0e978d078e976c74f200b8dee87d2f4108dee4e1d4a254cb5c1aa35ca)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument id", value=id, expected_type=type_hints["id"])
        config = MailmanagerIngressPointConfig(
            name=name,
            rule_set_id=rule_set_id,
            traffic_policy_id=traffic_policy_id,
            type=type,
            ingress_point_configuration=ingress_point_configuration,
            network_configuration=network_configuration,
            region=region,
            status_to_update=status_to_update,
            tags=tags,
            timeouts=timeouts,
            tls_policy=tls_policy,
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
        '''Generates CDKTN code for importing a MailmanagerIngressPoint resource upon running "cdktn plan ".

        :param scope: The scope in which to define this construct.
        :param import_to_id: The construct id used in the generated config for the MailmanagerIngressPoint to import.
        :param import_from_id: The id of the existing MailmanagerIngressPoint that should be imported. Refer to the {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#import import section} in the documentation of this resource for the id to use
        :param provider: ? Optional instance of the provider where the MailmanagerIngressPoint to import is found.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d23cf5b2597289bc4e11d0a7a2d2c511b1eec971c3bef73b4cef005bb034f2d)
            check_type(argname="argument scope", value=scope, expected_type=type_hints["scope"])
            check_type(argname="argument import_to_id", value=import_to_id, expected_type=type_hints["import_to_id"])
            check_type(argname="argument import_from_id", value=import_from_id, expected_type=type_hints["import_from_id"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
        return typing.cast("_cdktn_78ede62e.ImportableResource", jsii.sinvoke(cls, "generateConfigForImport", [scope, import_to_id, import_from_id, provider]))

    @jsii.member(jsii_name="putIngressPointConfiguration")
    def put_ingress_point_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointIngressPointConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__76de0724eba64425212ce6f9af0270704bcc2b4509000547874fa4416c58561c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putIngressPointConfiguration", [value]))

    @jsii.member(jsii_name="putNetworkConfiguration")
    def put_network_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointNetworkConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1c204093628099c27bf711346ecfaf8564519530e427cea83470f626eee8153a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putNetworkConfiguration", [value]))

    @jsii.member(jsii_name="putTimeouts")
    def put_timeouts(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#create MailmanagerIngressPoint#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#delete MailmanagerIngressPoint#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#update MailmanagerIngressPoint#update}
        '''
        value = MailmanagerIngressPointTimeouts(
            create=create, delete=delete, update=update
        )

        return typing.cast(None, jsii.invoke(self, "putTimeouts", [value]))

    @jsii.member(jsii_name="resetIngressPointConfiguration")
    def reset_ingress_point_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetIngressPointConfiguration", []))

    @jsii.member(jsii_name="resetNetworkConfiguration")
    def reset_network_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetNetworkConfiguration", []))

    @jsii.member(jsii_name="resetRegion")
    def reset_region(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetRegion", []))

    @jsii.member(jsii_name="resetStatusToUpdate")
    def reset_status_to_update(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetStatusToUpdate", []))

    @jsii.member(jsii_name="resetTags")
    def reset_tags(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTags", []))

    @jsii.member(jsii_name="resetTimeouts")
    def reset_timeouts(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTimeouts", []))

    @jsii.member(jsii_name="resetTlsPolicy")
    def reset_tls_policy(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTlsPolicy", []))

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
    @jsii.member(jsii_name="aRecord")
    def a_record(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "aRecord"))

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
    @jsii.member(jsii_name="ingressPointConfiguration")
    def ingress_point_configuration(
        self,
    ) -> "MailmanagerIngressPointIngressPointConfigurationList":
        return typing.cast("MailmanagerIngressPointIngressPointConfigurationList", jsii.get(self, "ingressPointConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="lastUpdatedTimestamp")
    def last_updated_timestamp(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "lastUpdatedTimestamp"))

    @builtins.property
    @jsii.member(jsii_name="networkConfiguration")
    def network_configuration(
        self,
    ) -> "MailmanagerIngressPointNetworkConfigurationList":
        return typing.cast("MailmanagerIngressPointNetworkConfigurationList", jsii.get(self, "networkConfiguration"))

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
    def timeouts(self) -> "MailmanagerIngressPointTimeoutsOutputReference":
        return typing.cast("MailmanagerIngressPointTimeoutsOutputReference", jsii.get(self, "timeouts"))

    @builtins.property
    @jsii.member(jsii_name="ingressPointConfigurationInput")
    def ingress_point_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfiguration"]]], jsii.get(self, "ingressPointConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="nameInput")
    def name_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "nameInput"))

    @builtins.property
    @jsii.member(jsii_name="networkConfigurationInput")
    def network_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfiguration"]]], jsii.get(self, "networkConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="regionInput")
    def region_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "regionInput"))

    @builtins.property
    @jsii.member(jsii_name="ruleSetIdInput")
    def rule_set_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ruleSetIdInput"))

    @builtins.property
    @jsii.member(jsii_name="statusToUpdateInput")
    def status_to_update_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "statusToUpdateInput"))

    @builtins.property
    @jsii.member(jsii_name="tagsInput")
    def tags_input(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], jsii.get(self, "tagsInput"))

    @builtins.property
    @jsii.member(jsii_name="timeoutsInput")
    def timeouts_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointTimeouts"]], jsii.get(self, "timeoutsInput"))

    @builtins.property
    @jsii.member(jsii_name="tlsPolicyInput")
    def tls_policy_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "tlsPolicyInput"))

    @builtins.property
    @jsii.member(jsii_name="trafficPolicyIdInput")
    def traffic_policy_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "trafficPolicyIdInput"))

    @builtins.property
    @jsii.member(jsii_name="typeInput")
    def type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "typeInput"))

    @builtins.property
    @jsii.member(jsii_name="name")
    def name(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "name"))

    @name.setter
    def name(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__e1ce487f8bbbfd0ebaee68aa6081f4e16a71ee5ec53656eac85ce14acd5e6ecb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "name", value)

    @builtins.property
    @jsii.member(jsii_name="region")
    def region(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "region"))

    @region.setter
    def region(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__c5297682a2b1b586ae5e277b366f23de4a9b57d78b83f02e04b70e930e2a9204)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "region", value)

    @builtins.property
    @jsii.member(jsii_name="ruleSetId")
    def rule_set_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ruleSetId"))

    @rule_set_id.setter
    def rule_set_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0c7c4ffc1ff8534325d09d9d0bc2e95e96ea0b97fa29cc1ccda3423ff4472f9a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ruleSetId", value)

    @builtins.property
    @jsii.member(jsii_name="statusToUpdate")
    def status_to_update(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "statusToUpdate"))

    @status_to_update.setter
    def status_to_update(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__604f427c0325c088f92e1c75dce56d3908a79eebddcd21cfde60e60f70bfccea)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "statusToUpdate", value)

    @builtins.property
    @jsii.member(jsii_name="tags")
    def tags(self) -> typing.Mapping[builtins.str, builtins.str]:
        return typing.cast(typing.Mapping[builtins.str, builtins.str], jsii.get(self, "tags"))

    @tags.setter
    def tags(self, value: typing.Mapping[builtins.str, builtins.str]) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8a9c43b49fda4f650fc5f6790319349a09a44be30809b522f5d77acac969524b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tags", value)

    @builtins.property
    @jsii.member(jsii_name="tlsPolicy")
    def tls_policy(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "tlsPolicy"))

    @tls_policy.setter
    def tls_policy(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0f77d986d22cd7ce22c2d1fcfe268ff63433f10cd5dffb64dca01f206195e299)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "tlsPolicy", value)

    @builtins.property
    @jsii.member(jsii_name="trafficPolicyId")
    def traffic_policy_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "trafficPolicyId"))

    @traffic_policy_id.setter
    def traffic_policy_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3b9711633b8fb6cb6d8d2e8fa681b9e998d71f0c7dd61c613d969284f2ea95ab)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "trafficPolicyId", value)

    @builtins.property
    @jsii.member(jsii_name="type")
    def type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "type"))

    @type.setter
    def type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6a05805069eaf497fb1d308c9e4451de5216a955811cca83ae8fe8e546330c07)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "type", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointConfig",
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
        "rule_set_id": "ruleSetId",
        "traffic_policy_id": "trafficPolicyId",
        "type": "type",
        "ingress_point_configuration": "ingressPointConfiguration",
        "network_configuration": "networkConfiguration",
        "region": "region",
        "status_to_update": "statusToUpdate",
        "tags": "tags",
        "timeouts": "timeouts",
        "tls_policy": "tlsPolicy",
    },
)
class MailmanagerIngressPointConfig(_cdktn_78ede62e.TerraformMetaArguments):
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
        rule_set_id: builtins.str,
        traffic_policy_id: builtins.str,
        type: builtins.str,
        ingress_point_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointIngressPointConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        network_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointNetworkConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        region: typing.Optional[builtins.str] = None,
        status_to_update: typing.Optional[builtins.str] = None,
        tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
        timeouts: typing.Optional[typing.Union["MailmanagerIngressPointTimeouts", typing.Dict[builtins.str, typing.Any]]] = None,
        tls_policy: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param connection: 
        :param count: 
        :param depends_on: 
        :param for_each: 
        :param lifecycle: 
        :param provider: 
        :param provisioners: 
        :param name: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#name MailmanagerIngressPoint#name}.
        :param rule_set_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#rule_set_id MailmanagerIngressPoint#rule_set_id}.
        :param traffic_policy_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#traffic_policy_id MailmanagerIngressPoint#traffic_policy_id}.
        :param type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#type MailmanagerIngressPoint#type}.
        :param ingress_point_configuration: ingress_point_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#ingress_point_configuration MailmanagerIngressPoint#ingress_point_configuration}
        :param network_configuration: network_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#network_configuration MailmanagerIngressPoint#network_configuration}
        :param region: Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#region MailmanagerIngressPoint#region}
        :param status_to_update: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#status_to_update MailmanagerIngressPoint#status_to_update}.
        :param tags: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tags MailmanagerIngressPoint#tags}.
        :param timeouts: timeouts block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#timeouts MailmanagerIngressPoint#timeouts}
        :param tls_policy: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tls_policy MailmanagerIngressPoint#tls_policy}.
        '''
        if isinstance(lifecycle, dict):
            lifecycle = _cdktn_78ede62e.TerraformResourceLifecycle(**lifecycle)
        if isinstance(timeouts, dict):
            timeouts = MailmanagerIngressPointTimeouts(**timeouts)
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__93acb4ade273a75b6dce409770522e082b6d8b40d2e6efce505dd8093372ce3d)
            check_type(argname="argument connection", value=connection, expected_type=type_hints["connection"])
            check_type(argname="argument count", value=count, expected_type=type_hints["count"])
            check_type(argname="argument depends_on", value=depends_on, expected_type=type_hints["depends_on"])
            check_type(argname="argument for_each", value=for_each, expected_type=type_hints["for_each"])
            check_type(argname="argument lifecycle", value=lifecycle, expected_type=type_hints["lifecycle"])
            check_type(argname="argument provider", value=provider, expected_type=type_hints["provider"])
            check_type(argname="argument provisioners", value=provisioners, expected_type=type_hints["provisioners"])
            check_type(argname="argument name", value=name, expected_type=type_hints["name"])
            check_type(argname="argument rule_set_id", value=rule_set_id, expected_type=type_hints["rule_set_id"])
            check_type(argname="argument traffic_policy_id", value=traffic_policy_id, expected_type=type_hints["traffic_policy_id"])
            check_type(argname="argument type", value=type, expected_type=type_hints["type"])
            check_type(argname="argument ingress_point_configuration", value=ingress_point_configuration, expected_type=type_hints["ingress_point_configuration"])
            check_type(argname="argument network_configuration", value=network_configuration, expected_type=type_hints["network_configuration"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument status_to_update", value=status_to_update, expected_type=type_hints["status_to_update"])
            check_type(argname="argument tags", value=tags, expected_type=type_hints["tags"])
            check_type(argname="argument timeouts", value=timeouts, expected_type=type_hints["timeouts"])
            check_type(argname="argument tls_policy", value=tls_policy, expected_type=type_hints["tls_policy"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "name": name,
            "rule_set_id": rule_set_id,
            "traffic_policy_id": traffic_policy_id,
            "type": type,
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
        if ingress_point_configuration is not None:
            self._values["ingress_point_configuration"] = ingress_point_configuration
        if network_configuration is not None:
            self._values["network_configuration"] = network_configuration
        if region is not None:
            self._values["region"] = region
        if status_to_update is not None:
            self._values["status_to_update"] = status_to_update
        if tags is not None:
            self._values["tags"] = tags
        if timeouts is not None:
            self._values["timeouts"] = timeouts
        if tls_policy is not None:
            self._values["tls_policy"] = tls_policy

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
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#name MailmanagerIngressPoint#name}.'''
        result = self._values.get("name")
        assert result is not None, "Required property 'name' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def rule_set_id(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#rule_set_id MailmanagerIngressPoint#rule_set_id}.'''
        result = self._values.get("rule_set_id")
        assert result is not None, "Required property 'rule_set_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def traffic_policy_id(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#traffic_policy_id MailmanagerIngressPoint#traffic_policy_id}.'''
        result = self._values.get("traffic_policy_id")
        assert result is not None, "Required property 'traffic_policy_id' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#type MailmanagerIngressPoint#type}.'''
        result = self._values.get("type")
        assert result is not None, "Required property 'type' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def ingress_point_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfiguration"]]]:
        '''ingress_point_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#ingress_point_configuration MailmanagerIngressPoint#ingress_point_configuration}
        '''
        result = self._values.get("ingress_point_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfiguration"]]], result)

    @builtins.property
    def network_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfiguration"]]]:
        '''network_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#network_configuration MailmanagerIngressPoint#network_configuration}
        '''
        result = self._values.get("network_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfiguration"]]], result)

    @builtins.property
    def region(self) -> typing.Optional[builtins.str]:
        '''Region where this resource will be `managed <https://docs.aws.amazon.com/general/latest/gr/rande.html#regional-endpoints>`_. Defaults to the Region set in the `provider configuration <https://registry.terraform.io/providers/hashicorp/aws/latest/docs#aws-configuration-reference>`_.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#region MailmanagerIngressPoint#region}
        '''
        result = self._values.get("region")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def status_to_update(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#status_to_update MailmanagerIngressPoint#status_to_update}.'''
        result = self._values.get("status_to_update")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def tags(self) -> typing.Optional[typing.Mapping[builtins.str, builtins.str]]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tags MailmanagerIngressPoint#tags}.'''
        result = self._values.get("tags")
        return typing.cast(typing.Optional[typing.Mapping[builtins.str, builtins.str]], result)

    @builtins.property
    def timeouts(self) -> typing.Optional["MailmanagerIngressPointTimeouts"]:
        '''timeouts block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#timeouts MailmanagerIngressPoint#timeouts}
        '''
        result = self._values.get("timeouts")
        return typing.cast(typing.Optional["MailmanagerIngressPointTimeouts"], result)

    @builtins.property
    def tls_policy(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tls_policy MailmanagerIngressPoint#tls_policy}.'''
        result = self._values.get("tls_policy")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointConfig(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "secret_arn": "secretArn",
        "smtp_password_wo": "smtpPasswordWo",
        "smtp_password_wo_version": "smtpPasswordWoVersion",
        "tls_auth_configuration": "tlsAuthConfiguration",
    },
)
class MailmanagerIngressPointIngressPointConfiguration:
    def __init__(
        self,
        *,
        secret_arn: typing.Optional[builtins.str] = None,
        smtp_password_wo: typing.Optional[builtins.str] = None,
        smtp_password_wo_version: typing.Optional[jsii.Number] = None,
        tls_auth_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param secret_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#secret_arn MailmanagerIngressPoint#secret_arn}.
        :param smtp_password_wo: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#smtp_password_wo MailmanagerIngressPoint#smtp_password_wo}.
        :param smtp_password_wo_version: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#smtp_password_wo_version MailmanagerIngressPoint#smtp_password_wo_version}.
        :param tls_auth_configuration: tls_auth_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tls_auth_configuration MailmanagerIngressPoint#tls_auth_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__19b327b9b6b1c6337b73271074264c216df1465720c0cc7040a1750f0339016b)
            check_type(argname="argument secret_arn", value=secret_arn, expected_type=type_hints["secret_arn"])
            check_type(argname="argument smtp_password_wo", value=smtp_password_wo, expected_type=type_hints["smtp_password_wo"])
            check_type(argname="argument smtp_password_wo_version", value=smtp_password_wo_version, expected_type=type_hints["smtp_password_wo_version"])
            check_type(argname="argument tls_auth_configuration", value=tls_auth_configuration, expected_type=type_hints["tls_auth_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if secret_arn is not None:
            self._values["secret_arn"] = secret_arn
        if smtp_password_wo is not None:
            self._values["smtp_password_wo"] = smtp_password_wo
        if smtp_password_wo_version is not None:
            self._values["smtp_password_wo_version"] = smtp_password_wo_version
        if tls_auth_configuration is not None:
            self._values["tls_auth_configuration"] = tls_auth_configuration

    @builtins.property
    def secret_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#secret_arn MailmanagerIngressPoint#secret_arn}.'''
        result = self._values.get("secret_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def smtp_password_wo(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#smtp_password_wo MailmanagerIngressPoint#smtp_password_wo}.'''
        result = self._values.get("smtp_password_wo")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def smtp_password_wo_version(self) -> typing.Optional[jsii.Number]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#smtp_password_wo_version MailmanagerIngressPoint#smtp_password_wo_version}.'''
        result = self._values.get("smtp_password_wo_version")
        return typing.cast(typing.Optional[jsii.Number], result)

    @builtins.property
    def tls_auth_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]]:
        '''tls_auth_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#tls_auth_configuration MailmanagerIngressPoint#tls_auth_configuration}
        '''
        result = self._values.get("tls_auth_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointIngressPointConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerIngressPointIngressPointConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__a202a24ec7edb437fd6ad247bd8d5b9a67f8fec7e29b92e58d676c700c1bc562)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerIngressPointIngressPointConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__d787894a758b28281c063c22bd4cd580106460a2b1cfa971169c03feae5714bd)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerIngressPointIngressPointConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__be1803a989ef54f791a16ca5357a4c1170ae3109359c74c0ce688bbb9d534f27)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerIngressPointIngressPointConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__3b14cd65b5baaa101b644de013e9168fa9c96c8fbdc9ee50eb51e211facf7449)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putTlsAuthConfiguration")
    def put_tls_auth_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2d6c04c5d16a747135f53592ee80574078969c48ffb272f2f2cf383a0eda9507)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTlsAuthConfiguration", [value]))

    @jsii.member(jsii_name="resetSecretArn")
    def reset_secret_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSecretArn", []))

    @jsii.member(jsii_name="resetSmtpPasswordWo")
    def reset_smtp_password_wo(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSmtpPasswordWo", []))

    @jsii.member(jsii_name="resetSmtpPasswordWoVersion")
    def reset_smtp_password_wo_version(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetSmtpPasswordWoVersion", []))

    @jsii.member(jsii_name="resetTlsAuthConfiguration")
    def reset_tls_auth_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTlsAuthConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="tlsAuthConfiguration")
    def tls_auth_configuration(
        self,
    ) -> "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationList":
        return typing.cast("MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationList", jsii.get(self, "tlsAuthConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="secretArnInput")
    def secret_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "secretArnInput"))

    @builtins.property
    @jsii.member(jsii_name="smtpPasswordWoInput")
    def smtp_password_wo_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "smtpPasswordWoInput"))

    @builtins.property
    @jsii.member(jsii_name="smtpPasswordWoVersionInput")
    def smtp_password_wo_version_input(self) -> typing.Optional[jsii.Number]:
        return typing.cast(typing.Optional[jsii.Number], jsii.get(self, "smtpPasswordWoVersionInput"))

    @builtins.property
    @jsii.member(jsii_name="tlsAuthConfigurationInput")
    def tls_auth_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]], jsii.get(self, "tlsAuthConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="secretArn")
    def secret_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "secretArn"))

    @secret_arn.setter
    def secret_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__2ee6eae96b9672f53d4c2f14cc979837ee44439e1cbd7a4cc2f32164ac51854f)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "secretArn", value)

    @builtins.property
    @jsii.member(jsii_name="smtpPasswordWo")
    def smtp_password_wo(self) -> builtins.str:
        '''
        :deprecated: Write-only: the provider never returns this value; reading it always yields null by protocol contract. The getter remains for compatibility and will be removed in a future prebuilt-provider major.

        :stability: deprecated
        '''
        return typing.cast(builtins.str, jsii.get(self, "smtpPasswordWo"))

    @smtp_password_wo.setter
    def smtp_password_wo(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ebf8d11672e6f3107306293ef6d6dd950eb1ea9b8446342a82aa9ee4f62e358a)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "smtpPasswordWo", value)

    @builtins.property
    @jsii.member(jsii_name="smtpPasswordWoVersion")
    def smtp_password_wo_version(self) -> jsii.Number:
        return typing.cast(jsii.Number, jsii.get(self, "smtpPasswordWoVersion"))

    @smtp_password_wo_version.setter
    def smtp_password_wo_version(self, value: jsii.Number) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__5e26b07d5a11f8f2fe12a013ee9e0384dd9f7a43e37a2a9a79f243bbb2854caf)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "smtpPasswordWoVersion", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9bba5ecb73121f37084379c2f6782b3f7d2e26a6d3bdc9aa02cdae1f5c433fdd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration",
    jsii_struct_bases=[],
    name_mapping={"trust_store": "trustStore"},
)
class MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration:
    def __init__(
        self,
        *,
        trust_store: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param trust_store: trust_store block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#trust_store MailmanagerIngressPoint#trust_store}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f95559ccbe479bb9f19739e36eb0f5d102ffd2303cd83fe594306196e6f2f203)
            check_type(argname="argument trust_store", value=trust_store, expected_type=type_hints["trust_store"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if trust_store is not None:
            self._values["trust_store"] = trust_store

    @builtins.property
    def trust_store(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]]:
        '''trust_store block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#trust_store MailmanagerIngressPoint#trust_store}
        '''
        result = self._values.get("trust_store")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__3a51cf613eb2f5f64acd635f96d187a450664fb1273396886f70cee701ac1602)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__66f5d67aa0d6f79bf176f85491ed3b8ef550f2a48579ed8971477aac9fe4ad1a)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ec5a8b2a10da2d4f76de91d214d7acd0abb03d57585704a63f80b6fc81c501cd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__4dd4a33cbe7b57dd2d6b7ccd9ee5f269723b768baae5bbd0f35ac18f29001d7d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putTrustStore")
    def put_trust_store(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f3875354e0b1c40dbdf1626e4cb2b42b1f6a070082d655f88247ad529cc11655)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putTrustStore", [value]))

    @jsii.member(jsii_name="resetTrustStore")
    def reset_trust_store(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetTrustStore", []))

    @builtins.property
    @jsii.member(jsii_name="trustStore")
    def trust_store(
        self,
    ) -> "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreList":
        return typing.cast("MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreList", jsii.get(self, "trustStore"))

    @builtins.property
    @jsii.member(jsii_name="trustStoreInput")
    def trust_store_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]], jsii.get(self, "trustStoreInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a50e4c773711769efc75891d80c233bcab71a70ce00d0db13779f6f9448db9ab)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore",
    jsii_struct_bases=[],
    name_mapping={
        "ca_content": "caContent",
        "crl_content": "crlContent",
        "kms_key_arn": "kmsKeyArn",
    },
)
class MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore:
    def __init__(
        self,
        *,
        ca_content: builtins.str,
        crl_content: typing.Optional[builtins.str] = None,
        kms_key_arn: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param ca_content: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#ca_content MailmanagerIngressPoint#ca_content}.
        :param crl_content: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#crl_content MailmanagerIngressPoint#crl_content}.
        :param kms_key_arn: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#kms_key_arn MailmanagerIngressPoint#kms_key_arn}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__4bb7ba99fabe8f4eecab9b76a39fd22cce7497832a608cd21803d81e126e977a)
            check_type(argname="argument ca_content", value=ca_content, expected_type=type_hints["ca_content"])
            check_type(argname="argument crl_content", value=crl_content, expected_type=type_hints["crl_content"])
            check_type(argname="argument kms_key_arn", value=kms_key_arn, expected_type=type_hints["kms_key_arn"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "ca_content": ca_content,
        }
        if crl_content is not None:
            self._values["crl_content"] = crl_content
        if kms_key_arn is not None:
            self._values["kms_key_arn"] = kms_key_arn

    @builtins.property
    def ca_content(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#ca_content MailmanagerIngressPoint#ca_content}.'''
        result = self._values.get("ca_content")
        assert result is not None, "Required property 'ca_content' is missing"
        return typing.cast(builtins.str, result)

    @builtins.property
    def crl_content(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#crl_content MailmanagerIngressPoint#crl_content}.'''
        result = self._values.get("crl_content")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def kms_key_arn(self) -> typing.Optional[builtins.str]:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#kms_key_arn MailmanagerIngressPoint#kms_key_arn}.'''
        result = self._values.get("kms_key_arn")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreList",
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
            type_hints = cached_type_hints(_typecheckingstub__3000e74196450784729767d005081f5757afcc219cc32c9bf2e68a2041572af6)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ac8bbecdb76bf5f5e84df4800cc1414774ddca070a143eaad3b6cf6d100df9d9)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f5817da0e1b50561cadc0df0ff5d6806e5110fd06d2b4bf889cd34b973bd2eef)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__5db6720972e0e9d7ef809d767399930de6893e992f047fe79b5292e5d6977a5a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="resetCrlContent")
    def reset_crl_content(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetCrlContent", []))

    @jsii.member(jsii_name="resetKmsKeyArn")
    def reset_kms_key_arn(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetKmsKeyArn", []))

    @builtins.property
    @jsii.member(jsii_name="caContentInput")
    def ca_content_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "caContentInput"))

    @builtins.property
    @jsii.member(jsii_name="crlContentInput")
    def crl_content_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "crlContentInput"))

    @builtins.property
    @jsii.member(jsii_name="kmsKeyArnInput")
    def kms_key_arn_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "kmsKeyArnInput"))

    @builtins.property
    @jsii.member(jsii_name="caContent")
    def ca_content(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "caContent"))

    @ca_content.setter
    def ca_content(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ad1de37aa3051e2bd7df301a05144c9c1aff77c1cfc1dd2e01cba0f7a3a94df2)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "caContent", value)

    @builtins.property
    @jsii.member(jsii_name="crlContent")
    def crl_content(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "crlContent"))

    @crl_content.setter
    def crl_content(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__57c8a1f5425f55759bdd3e47364f55b04fa5ddb71cbbb87a2090779d9f3851a4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "crlContent", value)

    @builtins.property
    @jsii.member(jsii_name="kmsKeyArn")
    def kms_key_arn(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "kmsKeyArn"))

    @kms_key_arn.setter
    def kms_key_arn(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0a73613617d4562d3d0528055db5e7cade0dc2f7258a156d7606ce2f211e6eeb)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "kmsKeyArn", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__35567ae0e874c43adfe6b4eefbe4cf46ca88495fdd1a288263fa598eb59717de)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfiguration",
    jsii_struct_bases=[],
    name_mapping={
        "private_network_configuration": "privateNetworkConfiguration",
        "public_network_configuration": "publicNetworkConfiguration",
    },
)
class MailmanagerIngressPointNetworkConfiguration:
    def __init__(
        self,
        *,
        private_network_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
        public_network_configuration: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration", typing.Dict[builtins.str, typing.Any]]]]] = None,
    ) -> None:
        '''
        :param private_network_configuration: private_network_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#private_network_configuration MailmanagerIngressPoint#private_network_configuration}
        :param public_network_configuration: public_network_configuration block. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#public_network_configuration MailmanagerIngressPoint#public_network_configuration}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__aa213649c5c0155c0ab8df1126c8a4cd4b144778e2978538fe442fde65dacdd5)
            check_type(argname="argument private_network_configuration", value=private_network_configuration, expected_type=type_hints["private_network_configuration"])
            check_type(argname="argument public_network_configuration", value=public_network_configuration, expected_type=type_hints["public_network_configuration"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if private_network_configuration is not None:
            self._values["private_network_configuration"] = private_network_configuration
        if public_network_configuration is not None:
            self._values["public_network_configuration"] = public_network_configuration

    @builtins.property
    def private_network_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]]:
        '''private_network_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#private_network_configuration MailmanagerIngressPoint#private_network_configuration}
        '''
        result = self._values.get("private_network_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]], result)

    @builtins.property
    def public_network_configuration(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]]:
        '''public_network_configuration block.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#public_network_configuration MailmanagerIngressPoint#public_network_configuration}
        '''
        result = self._values.get("public_network_configuration")
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointNetworkConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerIngressPointNetworkConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__e0f2d8503a36656fda1d3b3a0a0cd793928c936845955b78574bf73fbda5e09d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerIngressPointNetworkConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ce27904912882a00683c5fc45af3094b2cdb785ec051ede1fc1837ab60966596)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerIngressPointNetworkConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__557c52ace71bcfc6a14790b908c6bd41658548019981e237a74cac25821f9a1c)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerIngressPointNetworkConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__b62f14db0de4ed7a96499224e971643df703255cae18751c2579bbd289c29b83)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @jsii.member(jsii_name="putPrivateNetworkConfiguration")
    def put_private_network_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__8fca8a18a2374f80ea63a7c90173b5442b96da4b27149355aeade9718c2a96b4)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPrivateNetworkConfiguration", [value]))

    @jsii.member(jsii_name="putPublicNetworkConfiguration")
    def put_public_network_configuration(
        self,
        value: typing.Union["_cdktn_78ede62e.IResolvable", typing.Sequence[typing.Union["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration", typing.Dict[builtins.str, typing.Any]]]],
    ) -> None:
        '''
        :param value: -
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6da03a8302f17cc97d6295a98a0e7dd4e900711546c778e41b43e11c70656c09)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        return typing.cast(None, jsii.invoke(self, "putPublicNetworkConfiguration", [value]))

    @jsii.member(jsii_name="resetPrivateNetworkConfiguration")
    def reset_private_network_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPrivateNetworkConfiguration", []))

    @jsii.member(jsii_name="resetPublicNetworkConfiguration")
    def reset_public_network_configuration(self) -> None:
        return typing.cast(None, jsii.invoke(self, "resetPublicNetworkConfiguration", []))

    @builtins.property
    @jsii.member(jsii_name="privateNetworkConfiguration")
    def private_network_configuration(
        self,
    ) -> "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationList":
        return typing.cast("MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationList", jsii.get(self, "privateNetworkConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="publicNetworkConfiguration")
    def public_network_configuration(
        self,
    ) -> "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationList":
        return typing.cast("MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationList", jsii.get(self, "publicNetworkConfiguration"))

    @builtins.property
    @jsii.member(jsii_name="privateNetworkConfigurationInput")
    def private_network_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]], jsii.get(self, "privateNetworkConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="publicNetworkConfigurationInput")
    def public_network_configuration_input(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]], jsii.get(self, "publicNetworkConfigurationInput"))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__1b5a67d9e1cf2c70edd24e26bf09e2fafd77fe06e4946a8c2b8eca487437bafa)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration",
    jsii_struct_bases=[],
    name_mapping={"vpc_endpoint_id": "vpcEndpointId"},
)
class MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration:
    def __init__(self, *, vpc_endpoint_id: builtins.str) -> None:
        '''
        :param vpc_endpoint_id: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#vpc_endpoint_id MailmanagerIngressPoint#vpc_endpoint_id}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__3213213796234f05593ca3892c53a96f1b00a3ac1f745a3bc6e8055f281a9bae)
            check_type(argname="argument vpc_endpoint_id", value=vpc_endpoint_id, expected_type=type_hints["vpc_endpoint_id"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "vpc_endpoint_id": vpc_endpoint_id,
        }

    @builtins.property
    def vpc_endpoint_id(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#vpc_endpoint_id MailmanagerIngressPoint#vpc_endpoint_id}.'''
        result = self._values.get("vpc_endpoint_id")
        assert result is not None, "Required property 'vpc_endpoint_id' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__3c606d09fe67b04c789262a1ef64b5f8880e4d235eefe7602ef9531530762f0d)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6e8aa9b9fa8c314cfe4b1c0b5a2bbc4dc0382d11b5d2200c7554195c4fd22f68)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a4499ea45bd18db90941c8fc468b7083f177aeba995723acd94f9550214a3504)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__cf6ecca9678d44d96bbb180cf4d055d010d692c4dead9abbe5c8dff439c38df0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="vpcEndpointIdInput")
    def vpc_endpoint_id_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "vpcEndpointIdInput"))

    @builtins.property
    @jsii.member(jsii_name="vpcEndpointId")
    def vpc_endpoint_id(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "vpcEndpointId"))

    @vpc_endpoint_id.setter
    def vpc_endpoint_id(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__0ec6a7615efc39da9b08740be70bf2095d9ad1d6696b45a822501110f7f8cce8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "vpcEndpointId", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__947e02942b1f1d7f648005fdb6724eb7a6950334209e37be46c19d1115f01c41)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration",
    jsii_struct_bases=[],
    name_mapping={"ip_type": "ipType"},
)
class MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration:
    def __init__(self, *, ip_type: builtins.str) -> None:
        '''
        :param ip_type: Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#ip_type MailmanagerIngressPoint#ip_type}.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9643c71911e8b84ae55bf2b354bab4be013b1b322bc82a7a5805a592ccdda4ca)
            check_type(argname="argument ip_type", value=ip_type, expected_type=type_hints["ip_type"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "ip_type": ip_type,
        }

    @builtins.property
    def ip_type(self) -> builtins.str:
        '''Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#ip_type MailmanagerIngressPoint#ip_type}.'''
        result = self._values.get("ip_type")
        assert result is not None, "Required property 'ip_type' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationList(
    _cdktn_78ede62e.ComplexList,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationList",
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
            type_hints = cached_type_hints(_typecheckingstub__abaefcca6fc136126425f2475a5ce4a3a28b9d2c245662ca36420e20923fc65a)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument wraps_set", value=wraps_set, expected_type=type_hints["wraps_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, wraps_set])

    @jsii.member(jsii_name="get")
    def get(
        self,
        index: jsii.Number,
    ) -> "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationOutputReference":
        '''
        :param index: the index of the item to return.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__f2ec8e9920df9302f517b9af29406c35196c827b7b8b5b90d3d7114183e5b0ca)
            check_type(argname="argument index", value=index, expected_type=type_hints["index"])
        return typing.cast("MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationOutputReference", jsii.invoke(self, "get", [index]))

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", typing.List["MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__b394da804c8e1dfea8a52581b43755eacc6cc35891945d89f7eca424b50865cd)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


class MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__baac7fada0fb2c57109f45772bf60154b6760df0230ff9aaf6ef5e16e58d4ad0)
            check_type(argname="argument terraform_resource", value=terraform_resource, expected_type=type_hints["terraform_resource"])
            check_type(argname="argument terraform_attribute", value=terraform_attribute, expected_type=type_hints["terraform_attribute"])
            check_type(argname="argument complex_object_index", value=complex_object_index, expected_type=type_hints["complex_object_index"])
            check_type(argname="argument complex_object_is_from_set", value=complex_object_is_from_set, expected_type=type_hints["complex_object_is_from_set"])
        jsii.create(self.__class__, self, [terraform_resource, terraform_attribute, complex_object_index, complex_object_is_from_set])

    @builtins.property
    @jsii.member(jsii_name="ipTypeInput")
    def ip_type_input(self) -> typing.Optional[builtins.str]:
        return typing.cast(typing.Optional[builtins.str], jsii.get(self, "ipTypeInput"))

    @builtins.property
    @jsii.member(jsii_name="ipType")
    def ip_type(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "ipType"))

    @ip_type.setter
    def ip_type(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__97536cc4cef3193fcac2cad5fbfb9aae4595f79a1f00abf65b3a58e03ec55e17)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "ipType", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9127be0c9d6dd986987ac55677c1f40e3f7c9b789917eb8e3400ded62865ffe8)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


@jsii.data_type(
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointTimeouts",
    jsii_struct_bases=[],
    name_mapping={"create": "create", "delete": "delete", "update": "update"},
)
class MailmanagerIngressPointTimeouts:
    def __init__(
        self,
        *,
        create: typing.Optional[builtins.str] = None,
        delete: typing.Optional[builtins.str] = None,
        update: typing.Optional[builtins.str] = None,
    ) -> None:
        '''
        :param create: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#create MailmanagerIngressPoint#create}
        :param delete: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs. Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#delete MailmanagerIngressPoint#delete}
        :param update: A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#update MailmanagerIngressPoint#update}
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__6899a33a5a706de8c7d5927b0f052c2bd24c9e29ba186611c12e487a2ba2b2ab)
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

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#create MailmanagerIngressPoint#create}
        '''
        result = self._values.get("create")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def delete(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours). Setting a timeout for a Delete operation is only applicable if changes are saved into state before the destroy operation occurs.

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#delete MailmanagerIngressPoint#delete}
        '''
        result = self._values.get("delete")
        return typing.cast(typing.Optional[builtins.str], result)

    @builtins.property
    def update(self) -> typing.Optional[builtins.str]:
        '''A string that can be `parsed as a duration <https://pkg.go.dev/time#ParseDuration>`_ consisting of numbers and unit suffixes, such as "30s" or "2h45m". Valid time units are "s" (seconds), "m" (minutes), "h" (hours).

        Docs at Terraform Registry: {@link https://registry.terraform.io/providers/hashicorp/aws/6.74.0/docs/resources/mailmanager_ingress_point#update MailmanagerIngressPoint#update}
        '''
        result = self._values.get("update")
        return typing.cast(typing.Optional[builtins.str], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "MailmanagerIngressPointTimeouts(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


class MailmanagerIngressPointTimeoutsOutputReference(
    _cdktn_78ede62e.ComplexObject,
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.mailmanagerIngressPoint.MailmanagerIngressPointTimeoutsOutputReference",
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
            type_hints = cached_type_hints(_typecheckingstub__084388a25afc414bedf89ce6b4bc142a8a919b2dfa47344148f9a301ca9bb86f)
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
            type_hints = cached_type_hints(_typecheckingstub__c743bebfbb06b56f8f87a7171d1a9b2c0c1f0a32b05e42e1e52252ffff813cf1)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "create", value)

    @builtins.property
    @jsii.member(jsii_name="delete")
    def delete(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "delete"))

    @delete.setter
    def delete(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a26314d2f7c425ed07b9e30dc3b0a25ca947c15378d7603923dce651b59ce36b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "delete", value)

    @builtins.property
    @jsii.member(jsii_name="update")
    def update(self) -> builtins.str:
        return typing.cast(builtins.str, jsii.get(self, "update"))

    @update.setter
    def update(self, value: builtins.str) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__ec29a8ebf3d9671d6cb507d1efdc2d5595327a03df3eff90fa889b01abc3ca70)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "update", value)

    @builtins.property
    @jsii.member(jsii_name="internalValue")
    def internal_value(
        self,
    ) -> typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointTimeouts"]]:
        return typing.cast(typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointTimeouts"]], jsii.get(self, "internalValue"))

    @internal_value.setter
    def internal_value(
        self,
        value: typing.Optional[typing.Union["_cdktn_78ede62e.IResolvable", "MailmanagerIngressPointTimeouts"]],
    ) -> None:
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a3e90328d27d26a71cb4043ade53643fe0e5369d712ea77eecbea9601966e93b)
            check_type(argname="argument value", value=value, expected_type=type_hints["value"])
        jsii.set(self, "internalValue", value)


__all__ = [
    "MailmanagerIngressPoint",
    "MailmanagerIngressPointConfig",
    "MailmanagerIngressPointIngressPointConfiguration",
    "MailmanagerIngressPointIngressPointConfigurationList",
    "MailmanagerIngressPointIngressPointConfigurationOutputReference",
    "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration",
    "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationList",
    "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationOutputReference",
    "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore",
    "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreList",
    "MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStoreOutputReference",
    "MailmanagerIngressPointNetworkConfiguration",
    "MailmanagerIngressPointNetworkConfigurationList",
    "MailmanagerIngressPointNetworkConfigurationOutputReference",
    "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration",
    "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationList",
    "MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfigurationOutputReference",
    "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration",
    "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationList",
    "MailmanagerIngressPointNetworkConfigurationPublicNetworkConfigurationOutputReference",
    "MailmanagerIngressPointTimeouts",
    "MailmanagerIngressPointTimeoutsOutputReference",
]

publication.publish()

def _typecheckingstub__bdfa8cd0e978d078e976c74f200b8dee87d2f4108dee4e1d4a254cb5c1aa35ca(
    scope: _constructs_77d1e7e8.Construct,
    id: builtins.str,
    *,
    name: builtins.str,
    rule_set_id: builtins.str,
    traffic_policy_id: builtins.str,
    type: builtins.str,
    ingress_point_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointIngressPointConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    network_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointNetworkConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    status_to_update: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[MailmanagerIngressPointTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    tls_policy: typing.Optional[builtins.str] = None,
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

def _typecheckingstub__2d23cf5b2597289bc4e11d0a7a2d2c511b1eec971c3bef73b4cef005bb034f2d(
    scope: _constructs_77d1e7e8.Construct,
    import_to_id: builtins.str,
    import_from_id: builtins.str,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__76de0724eba64425212ce6f9af0270704bcc2b4509000547874fa4416c58561c(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointIngressPointConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1c204093628099c27bf711346ecfaf8564519530e427cea83470f626eee8153a(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointNetworkConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e1ce487f8bbbfd0ebaee68aa6081f4e16a71ee5ec53656eac85ce14acd5e6ecb(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c5297682a2b1b586ae5e277b366f23de4a9b57d78b83f02e04b70e930e2a9204(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0c7c4ffc1ff8534325d09d9d0bc2e95e96ea0b97fa29cc1ccda3423ff4472f9a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__604f427c0325c088f92e1c75dce56d3908a79eebddcd21cfde60e60f70bfccea(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8a9c43b49fda4f650fc5f6790319349a09a44be30809b522f5d77acac969524b(
    value: typing.Mapping[builtins.str, builtins.str],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0f77d986d22cd7ce22c2d1fcfe268ff63433f10cd5dffb64dca01f206195e299(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b9711633b8fb6cb6d8d2e8fa681b9e998d71f0c7dd61c613d969284f2ea95ab(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6a05805069eaf497fb1d308c9e4451de5216a955811cca83ae8fe8e546330c07(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__93acb4ade273a75b6dce409770522e082b6d8b40d2e6efce505dd8093372ce3d(
    *,
    connection: typing.Optional[typing.Union[typing.Union[_cdktn_78ede62e.SSHProvisionerConnection, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.WinrmProvisionerConnection, typing.Dict[builtins.str, typing.Any]]]] = None,
    count: typing.Optional[typing.Union[jsii.Number, _cdktn_78ede62e.TerraformCount]] = None,
    depends_on: typing.Optional[typing.Sequence[_cdktn_78ede62e.ITerraformDependable]] = None,
    for_each: typing.Optional[_cdktn_78ede62e.ITerraformIterator] = None,
    lifecycle: typing.Optional[typing.Union[_cdktn_78ede62e.TerraformResourceLifecycle, typing.Dict[builtins.str, typing.Any]]] = None,
    provider: typing.Optional[_cdktn_78ede62e.TerraformProvider] = None,
    provisioners: typing.Optional[typing.Sequence[typing.Union[typing.Union[_cdktn_78ede62e.FileProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.LocalExecProvisioner, typing.Dict[builtins.str, typing.Any]], typing.Union[_cdktn_78ede62e.RemoteExecProvisioner, typing.Dict[builtins.str, typing.Any]]]]] = None,
    name: builtins.str,
    rule_set_id: builtins.str,
    traffic_policy_id: builtins.str,
    type: builtins.str,
    ingress_point_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointIngressPointConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    network_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointNetworkConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    region: typing.Optional[builtins.str] = None,
    status_to_update: typing.Optional[builtins.str] = None,
    tags: typing.Optional[typing.Mapping[builtins.str, builtins.str]] = None,
    timeouts: typing.Optional[typing.Union[MailmanagerIngressPointTimeouts, typing.Dict[builtins.str, typing.Any]]] = None,
    tls_policy: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__19b327b9b6b1c6337b73271074264c216df1465720c0cc7040a1750f0339016b(
    *,
    secret_arn: typing.Optional[builtins.str] = None,
    smtp_password_wo: typing.Optional[builtins.str] = None,
    smtp_password_wo_version: typing.Optional[jsii.Number] = None,
    tls_auth_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a202a24ec7edb437fd6ad247bd8d5b9a67f8fec7e29b92e58d676c700c1bc562(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__d787894a758b28281c063c22bd4cd580106460a2b1cfa971169c03feae5714bd(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__be1803a989ef54f791a16ca5357a4c1170ae3109359c74c0ce688bbb9d534f27(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerIngressPointIngressPointConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3b14cd65b5baaa101b644de013e9168fa9c96c8fbdc9ee50eb51e211facf7449(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2d6c04c5d16a747135f53592ee80574078969c48ffb272f2f2cf383a0eda9507(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__2ee6eae96b9672f53d4c2f14cc979837ee44439e1cbd7a4cc2f32164ac51854f(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ebf8d11672e6f3107306293ef6d6dd950eb1ea9b8446342a82aa9ee4f62e358a(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5e26b07d5a11f8f2fe12a013ee9e0384dd9f7a43e37a2a9a79f243bbb2854caf(
    value: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9bba5ecb73121f37084379c2f6782b3f7d2e26a6d3bdc9aa02cdae1f5c433fdd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerIngressPointIngressPointConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f95559ccbe479bb9f19739e36eb0f5d102ffd2303cd83fe594306196e6f2f203(
    *,
    trust_store: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3a51cf613eb2f5f64acd635f96d187a450664fb1273396886f70cee701ac1602(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__66f5d67aa0d6f79bf176f85491ed3b8ef550f2a48579ed8971477aac9fe4ad1a(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ec5a8b2a10da2d4f76de91d214d7acd0abb03d57585704a63f80b6fc81c501cd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4dd4a33cbe7b57dd2d6b7ccd9ee5f269723b768baae5bbd0f35ac18f29001d7d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f3875354e0b1c40dbdf1626e4cb2b42b1f6a070082d655f88247ad529cc11655(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a50e4c773711769efc75891d80c233bcab71a70ce00d0db13779f6f9448db9ab(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerIngressPointIngressPointConfigurationTlsAuthConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__4bb7ba99fabe8f4eecab9b76a39fd22cce7497832a608cd21803d81e126e977a(
    *,
    ca_content: builtins.str,
    crl_content: typing.Optional[builtins.str] = None,
    kms_key_arn: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3000e74196450784729767d005081f5757afcc219cc32c9bf2e68a2041572af6(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ac8bbecdb76bf5f5e84df4800cc1414774ddca070a143eaad3b6cf6d100df9d9(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f5817da0e1b50561cadc0df0ff5d6806e5110fd06d2b4bf889cd34b973bd2eef(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__5db6720972e0e9d7ef809d767399930de6893e992f047fe79b5292e5d6977a5a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ad1de37aa3051e2bd7df301a05144c9c1aff77c1cfc1dd2e01cba0f7a3a94df2(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__57c8a1f5425f55759bdd3e47364f55b04fa5ddb71cbbb87a2090779d9f3851a4(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0a73613617d4562d3d0528055db5e7cade0dc2f7258a156d7606ce2f211e6eeb(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__35567ae0e874c43adfe6b4eefbe4cf46ca88495fdd1a288263fa598eb59717de(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerIngressPointIngressPointConfigurationTlsAuthConfigurationTrustStore]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__aa213649c5c0155c0ab8df1126c8a4cd4b144778e2978538fe442fde65dacdd5(
    *,
    private_network_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
    public_network_configuration: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration, typing.Dict[builtins.str, typing.Any]]]]] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__e0f2d8503a36656fda1d3b3a0a0cd793928c936845955b78574bf73fbda5e09d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ce27904912882a00683c5fc45af3094b2cdb785ec051ede1fc1837ab60966596(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__557c52ace71bcfc6a14790b908c6bd41658548019981e237a74cac25821f9a1c(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerIngressPointNetworkConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b62f14db0de4ed7a96499224e971643df703255cae18751c2579bbd289c29b83(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__8fca8a18a2374f80ea63a7c90173b5442b96da4b27149355aeade9718c2a96b4(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6da03a8302f17cc97d6295a98a0e7dd4e900711546c778e41b43e11c70656c09(
    value: typing.Union[_cdktn_78ede62e.IResolvable, typing.Sequence[typing.Union[MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration, typing.Dict[builtins.str, typing.Any]]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__1b5a67d9e1cf2c70edd24e26bf09e2fafd77fe06e4946a8c2b8eca487437bafa(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerIngressPointNetworkConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3213213796234f05593ca3892c53a96f1b00a3ac1f745a3bc6e8055f281a9bae(
    *,
    vpc_endpoint_id: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__3c606d09fe67b04c789262a1ef64b5f8880e4d235eefe7602ef9531530762f0d(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6e8aa9b9fa8c314cfe4b1c0b5a2bbc4dc0382d11b5d2200c7554195c4fd22f68(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a4499ea45bd18db90941c8fc468b7083f177aeba995723acd94f9550214a3504(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__cf6ecca9678d44d96bbb180cf4d055d010d692c4dead9abbe5c8dff439c38df0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__0ec6a7615efc39da9b08740be70bf2095d9ad1d6696b45a822501110f7f8cce8(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__947e02942b1f1d7f648005fdb6724eb7a6950334209e37be46c19d1115f01c41(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerIngressPointNetworkConfigurationPrivateNetworkConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9643c71911e8b84ae55bf2b354bab4be013b1b322bc82a7a5805a592ccdda4ca(
    *,
    ip_type: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__abaefcca6fc136126425f2475a5ce4a3a28b9d2c245662ca36420e20923fc65a(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    wraps_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__f2ec8e9920df9302f517b9af29406c35196c827b7b8b5b90d3d7114183e5b0ca(
    index: jsii.Number,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__b394da804c8e1dfea8a52581b43755eacc6cc35891945d89f7eca424b50865cd(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, typing.List[MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration]]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__baac7fada0fb2c57109f45772bf60154b6760df0230ff9aaf6ef5e16e58d4ad0(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
    complex_object_index: jsii.Number,
    complex_object_is_from_set: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__97536cc4cef3193fcac2cad5fbfb9aae4595f79a1f00abf65b3a58e03ec55e17(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9127be0c9d6dd986987ac55677c1f40e3f7c9b789917eb8e3400ded62865ffe8(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerIngressPointNetworkConfigurationPublicNetworkConfiguration]],
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__6899a33a5a706de8c7d5927b0f052c2bd24c9e29ba186611c12e487a2ba2b2ab(
    *,
    create: typing.Optional[builtins.str] = None,
    delete: typing.Optional[builtins.str] = None,
    update: typing.Optional[builtins.str] = None,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__084388a25afc414bedf89ce6b4bc142a8a919b2dfa47344148f9a301ca9bb86f(
    terraform_resource: _cdktn_78ede62e.IInterpolatingParent,
    terraform_attribute: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__c743bebfbb06b56f8f87a7171d1a9b2c0c1f0a32b05e42e1e52252ffff813cf1(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a26314d2f7c425ed07b9e30dc3b0a25ca947c15378d7603923dce651b59ce36b(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__ec29a8ebf3d9671d6cb507d1efdc2d5595327a03df3eff90fa889b01abc3ca70(
    value: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__a3e90328d27d26a71cb4043ade53643fe0e5369d712ea77eecbea9601966e93b(
    value: typing.Optional[typing.Union[_cdktn_78ede62e.IResolvable, MailmanagerIngressPointTimeouts]],
) -> None:
    """Type checking stubs"""
    pass
