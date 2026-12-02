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
else:

    _cdktn_78ede62e = _LazyImport("cdktn")


class AwsProviderFunctions(
    metaclass=jsii.JSIIMeta,
    jsii_type="@cdktn/provider-aws.providerFunctions.AwsProviderFunctions",
):
    '''Provider-defined functions of the aws provider.'''

    def __init__(self, provider_local_name: builtins.str) -> None:
        '''
        :param provider_local_name: The local name of the provider in required_providers; defaults to the registry short name. Override when the provider is declared under a different local name — aliases do not change the namespace, local names do.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__701b6c35720f33150860c6f69bf9c97972d96729bf1e02b74a3fb55437706efc)
            check_type(argname="argument provider_local_name", value=provider_local_name, expected_type=type_hints["provider_local_name"])
        jsii.create(self.__class__, self, [provider_local_name])

    @jsii.member(jsii_name="arnBuild")
    def arn_build(
        self,
        partition: builtins.str,
        service: builtins.str,
        region: builtins.str,
        account_id: builtins.str,
        resource: builtins.str,
    ) -> builtins.str:
        '''Builds an ARN from its constituent parts.

        :param partition: - Partition in which the resource is located.
        :param service: - Service namespace.
        :param region: - Region code.
        :param account_id: - AWS account identifier.
        :param resource: - Resource section, typically composed of a resource type and identifier.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__00b4e777adef8e7ad2faf70f65c74922903ef5b7b20a72af1282aeb3051fdfa9)
            check_type(argname="argument partition", value=partition, expected_type=type_hints["partition"])
            check_type(argname="argument service", value=service, expected_type=type_hints["service"])
            check_type(argname="argument region", value=region, expected_type=type_hints["region"])
            check_type(argname="argument account_id", value=account_id, expected_type=type_hints["account_id"])
            check_type(argname="argument resource", value=resource, expected_type=type_hints["resource"])
        return typing.cast(builtins.str, jsii.invoke(self, "arnBuild", [partition, service, region, account_id, resource]))

    @jsii.member(jsii_name="arnParse")
    def arn_parse(self, arn: builtins.str) -> "_cdktn_78ede62e.IResolvable":
        '''Parses an ARN into its constituent parts.

        :param arn: - ARN (Amazon Resource Name) to parse.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__985cc44da5466799c6fdb3fb7ad0cdd2731db702854ab12aadd4af4f3de0e522)
            check_type(argname="argument arn", value=arn, expected_type=type_hints["arn"])
        return typing.cast("_cdktn_78ede62e.IResolvable", jsii.invoke(self, "arnParse", [arn]))

    @jsii.member(jsii_name="trimIamRolePath")
    def trim_iam_role_path(self, arn: builtins.str) -> builtins.str:
        '''Trims the path prefix from an IAM role Amazon Resource Name (ARN).

        This function can be used when services require role ARNs to be passed without a path.

        :param arn: - IAM role Amazon Resource Name (ARN).
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__23b084e308eb0756188941073eaac6ee532abd8eb33d003300b524285123581a)
            check_type(argname="argument arn", value=arn, expected_type=type_hints["arn"])
        return typing.cast(builtins.str, jsii.invoke(self, "trimIamRolePath", [arn]))

    @jsii.member(jsii_name="userAgent")
    def user_agent(
        self,
        product_name: builtins.str,
        product_version: builtins.str,
        comment: builtins.str,
    ) -> builtins.str:
        '''Formats a User-Agent product for use with the user_agent argument in the provider or provider_meta block.

        :param product_name: - Product name.
        :param product_version: - Product version.
        :param comment: - Comment describing any additional product details.
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__9c02d93b4e03d003fd8000ed2f75fa16f185d7746383d1b299f7263555b68566)
            check_type(argname="argument product_name", value=product_name, expected_type=type_hints["product_name"])
            check_type(argname="argument product_version", value=product_version, expected_type=type_hints["product_version"])
            check_type(argname="argument comment", value=comment, expected_type=type_hints["comment"])
        return typing.cast(builtins.str, jsii.invoke(self, "userAgent", [product_name, product_version, comment]))


__all__ = [
    "AwsProviderFunctions",
]

publication.publish()

def _typecheckingstub__701b6c35720f33150860c6f69bf9c97972d96729bf1e02b74a3fb55437706efc(
    provider_local_name: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__00b4e777adef8e7ad2faf70f65c74922903ef5b7b20a72af1282aeb3051fdfa9(
    partition: builtins.str,
    service: builtins.str,
    region: builtins.str,
    account_id: builtins.str,
    resource: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__985cc44da5466799c6fdb3fb7ad0cdd2731db702854ab12aadd4af4f3de0e522(
    arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__23b084e308eb0756188941073eaac6ee532abd8eb33d003300b524285123581a(
    arn: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__9c02d93b4e03d003fd8000ed2f75fa16f185d7746383d1b299f7263555b68566(
    product_name: builtins.str,
    product_version: builtins.str,
    comment: builtins.str,
) -> None:
    """Type checking stubs"""
    pass
