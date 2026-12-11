# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later

"""Resolve Tango data types from Python type hints."""

import inspect
import types

from tango import AttrDataFormat, AttrWriteType
from tango.utils import (
    get_attribute_type_format,
    get_tango_type_format,
    parse_type_hint,
    scalar_to_array_type,
)


def __get_in_out_types_from_method_type_hints(method):
    # If it's a bound method (has __func__), unwrap it,
    # otherwise signature will ignore self parameter
    func = method.__func__ if isinstance(method, types.MethodType) else method

    sig = inspect.signature(func)
    params = list(sig.parameters.values())

    first_arg_type = None
    # params[0] should be self and params[1] the command argument
    if len(params) > 1 and params[1].annotation is not inspect.Parameter.empty:
        first_arg_type = params[1].annotation

    # Check return annotation
    return_type = sig.return_annotation
    if return_type is inspect.Signature.empty:
        return_type = None

    return first_arg_type, return_type


def from_typeformat_to_type(dtype, dformat):
    if dformat == AttrDataFormat.SCALAR:
        return dtype
    elif dformat == AttrDataFormat.IMAGE:
        raise TypeError("Cannot translate IMAGE to tango type")
    return scalar_to_array_type(dtype)


def __get_attribute_type_from_hint(attribute, type_hint=None, device_klass=None):
    if not attribute.has_dtype_kword:
        if not type_hint:
            if attribute.attr_write in (AttrWriteType.READ, AttrWriteType.READ_WRITE):
                read_method = getattr(device_klass, attribute.read_method_name)
                type_hint = dict(read_method.__annotations__).get("return", None)
            if not type_hint and attribute.attr_write in (
                AttrWriteType.WRITE,
                AttrWriteType.READ_WRITE,
            ):
                write_method = getattr(device_klass, attribute.write_method_name)
                type_hints = dict(write_method.__annotations__)
                type_hints.pop("return", None)
                if type_hints:
                    type_hint = list(type_hints.values())[-1]

        if type_hint:
            dtype, dformat, max_x, max_y = parse_type_hint(type_hint, caller="attribute")
            if dformat is None:
                if attribute.attr_format not in [
                    AttrDataFormat.IMAGE,
                    AttrDataFormat.SPECTRUM,
                ]:
                    raise RuntimeError("For numpy.ndarrays AttrDataFormat has to be specified")
                dformat = attribute.attr_format

            dtype, dformat, enum_labels = get_attribute_type_format(dtype, dformat, None)
            attribute.attr_type = dtype
            attribute.attr_format = dformat
            if enum_labels:
                attribute.set_enum_labels_to_attr_prop(enum_labels)
            if not attribute.has_size_kword:
                if max_x:
                    attribute.dim_x = max_x
                if max_y:
                    attribute.dim_y = max_y


def __get_property_type_from_hint(property, type_hint):
    if property.dtype is None:
        dtype, _, _, _ = parse_type_hint(type_hint, caller="property")
        property.dtype = from_typeformat_to_type(*get_tango_type_format(dtype))
