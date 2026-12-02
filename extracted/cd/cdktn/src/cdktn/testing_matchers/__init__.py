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


class AssertionReturn(
    metaclass=jsii.JSIIMeta,
    jsii_type="cdktn.testingMatchers.AssertionReturn",
):
    '''(experimental) The result of a testing matcher assertion.

    :stability: experimental
    '''

    def __init__(self, message: builtins.str, pass_: builtins.bool) -> None:
        '''
        :param message: -
        :param pass_: -

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__a4b8a71ebd90f537911e9295511532a80e77d980f89b41fa216ab92c2b7cd4cc)
            check_type(argname="argument message", value=message, expected_type=type_hints["message"])
            check_type(argname="argument pass_", value=pass_, expected_type=type_hints["pass_"])
        jsii.create(self.__class__, self, [message, pass_])

    @builtins.property
    @jsii.member(jsii_name="message")
    def message(self) -> builtins.str:
        '''
        :stability: experimental
        '''
        return typing.cast(builtins.str, jsii.get(self, "message"))

    @builtins.property
    @jsii.member(jsii_name="pass")
    def pass_(self) -> builtins.bool:
        '''
        :stability: experimental
        '''
        return typing.cast(builtins.bool, jsii.get(self, "pass"))


@jsii.data_type(
    jsii_type="cdktn.testingMatchers.TerraformConstructor",
    jsii_struct_bases=[],
    name_mapping={"tf_resource_type": "tfResourceType"},
)
class TerraformConstructor:
    def __init__(self, *, tf_resource_type: builtins.str) -> None:
        '''
        :param tf_resource_type: 

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__da81a9794f992f914e9f1bcbe907d3f1b7bd31484ee561f00afd7716bf30bd1a)
            check_type(argname="argument tf_resource_type", value=tf_resource_type, expected_type=type_hints["tf_resource_type"])
        self._values: typing.Dict[builtins.str, typing.Any] = {
            "tf_resource_type": tf_resource_type,
        }

    @builtins.property
    def tf_resource_type(self) -> builtins.str:
        '''
        :stability: experimental
        '''
        result = self._values.get("tf_resource_type")
        assert result is not None, "Required property 'tf_resource_type' is missing"
        return typing.cast(builtins.str, result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "TerraformConstructor(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


@jsii.data_type(
    jsii_type="cdktn.testingMatchers.ToPlanSuccessfullyOptions",
    jsii_struct_bases=[],
    name_mapping={"backend": "backend"},
)
class ToPlanSuccessfullyOptions:
    def __init__(self, *, backend: typing.Optional[builtins.bool] = None) -> None:
        '''
        :param backend: (experimental) Whether ``init``/``plan`` should use the stack's real backend. Disable this for stacks whose backend (e.g. s3, remote) is not reachable in the test environment and whose plan does not depend on existing state. Default: true

        :stability: experimental
        '''
        if __debug__:
            type_hints = cached_type_hints(_typecheckingstub__44808bbd31df1092b68dbb99469fe6dd492de72936319b197d3d36060f0ae90d)
            check_type(argname="argument backend", value=backend, expected_type=type_hints["backend"])
        self._values: typing.Dict[builtins.str, typing.Any] = {}
        if backend is not None:
            self._values["backend"] = backend

    @builtins.property
    def backend(self) -> typing.Optional[builtins.bool]:
        '''(experimental) Whether ``init``/``plan`` should use the stack's real backend.

        Disable this for stacks whose
        backend (e.g. s3, remote) is not reachable in the test environment and whose plan does not
        depend on existing state.

        :default: true

        :stability: experimental
        '''
        result = self._values.get("backend")
        return typing.cast(typing.Optional[builtins.bool], result)

    def __eq__(self, rhs: typing.Any) -> builtins.bool:
        return isinstance(rhs, self.__class__) and rhs._values == self._values

    def __ne__(self, rhs: typing.Any) -> builtins.bool:
        return not (rhs == self)

    def __repr__(self) -> str:
        return "ToPlanSuccessfullyOptions(%s)" % ", ".join(
            k + "=" + repr(v) for k, v in self._values.items()
        )


__all__ = [
    "AssertionReturn",
    "TerraformConstructor",
    "ToPlanSuccessfullyOptions",
]

publication.publish()

def _typecheckingstub__a4b8a71ebd90f537911e9295511532a80e77d980f89b41fa216ab92c2b7cd4cc(
    message: builtins.str,
    pass_: builtins.bool,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__da81a9794f992f914e9f1bcbe907d3f1b7bd31484ee561f00afd7716bf30bd1a(
    *,
    tf_resource_type: builtins.str,
) -> None:
    """Type checking stubs"""
    pass

def _typecheckingstub__44808bbd31df1092b68dbb99469fe6dd492de72936319b197d3d36060f0ae90d(
    *,
    backend: typing.Optional[builtins.bool] = None,
) -> None:
    """Type checking stubs"""
    pass
