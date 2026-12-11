# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later

"""The :func:`command` decorator of the high-level API."""

import contextlib
import functools
import inspect
from typing import Any

try:
    from docstring_parser import parse as parse_docstring
except ImportError:
    parse_docstring = None

from tango import CmdArgType
from tango._internal.instrumentation import _force_tracing, _forcefully_traced_method
from tango.device_server import get_worker
from tango.utils import get_attribute_type_format, parse_type_hint

from ._type_hints import __get_in_out_types_from_method_type_hints, from_typeformat_to_type


def __build_command_doc_in(f, dtype_in):
    if dtype_in not in {CmdArgType.DevVoid, None}:
        sig = inspect.signature(f)
        params = list(sig.parameters.values())

        param_name = params[1].name if len(params) > 1 else "arg"
        dtype_in_str = str(dtype_in)
        if not isinstance(dtype_in, str):
            with contextlib.suppress(Exception):
                dtype_in_str = dtype_in.__name__
        result = f":param {param_name}: (not documented)\n:type {param_name}: {dtype_in_str}"
    else:
        result = "No input parameter (DevVoid)"
    return result


def __build_command_doc_out(dtype_out):
    if dtype_out not in {CmdArgType.DevVoid, None}:
        dtype_out_str = str(dtype_out)
        if not isinstance(dtype_out, str):
            with contextlib.suppress(Exception):
                dtype_out_str = dtype_out.__name__
        result = f":return: (not documented)\n:rtype: {dtype_out_str}"
    else:
        result = "No output parameter (DevVoid)"
    return result


def __build_command_doc(name, doc_in, doc_out):
    doc = f"'{name}' TANGO command"
    if doc_in:
        doc += f"\n\n{doc_in}"
    if doc_out:
        doc += f"\n\n{doc_out}"
    return doc


class _DevVoidType:
    def __repr__(self):
        return "DevVoid"


# Default of dtype_in and dtype_out, meaning "not given, use the type hints"
_DevVoid = _DevVoidType()


def command(
    f=None,
    dtype_in: Any = _DevVoid,
    dformat_in=None,
    doc_in="",
    dtype_out: Any = _DevVoid,
    dformat_out=None,
    doc_out="",
    display_level=None,
    polling_period=None,
    green_mode=True,
    fisallowed=None,
    cmd_green_mode=None,
    isallowed_green_mode=None,
):
    """
    Declares a new tango command in a :class:`Device`.
    To be used like a decorator in the methods you want to declare as
    tango commands. The following example declares commands:

        * `void TurnOn(void)`
        * `void Ramp(DevDouble current)`
        * `DevBool Pressurize(DevDouble pressure)`

    ::

        class PowerSupply(Device):

            @command
            def TurnOn(self):
                self.info_stream('Turning on the power supply')

            @command(dtype_in=float)
            def Ramp(self, current):
                self.info_stream('Ramping on %f...' % current)

            @command(dtype_in=float, doc_in='the pressure to be set',
                     dtype_out=bool, doc_out='True if it worked, False otherwise')
            def Pressurize(self, pressure):
                self.info_stream('Pressurizing to %f...' % pressure)
                return True

    .. note::
        avoid using *dformat* parameter. If you need a SPECTRUM
        attribute of say, boolean type, use instead ``dtype=(bool,)``.

    :param dtype_in:
        a :ref:`data type <pytango-hlapi-datatypes>` describing the
        type of parameter. Default is None meaning no parameter.

    :param dformat_in: parameter data format. Default is None.
    :type dformat_in: AttrDataFormat

    :param doc_in: parameter documentation
    :type doc_in: str

    :param dtype_out:
        a :ref:`data type <pytango-hlapi-datatypes>` describing the
        type of return value. Default is None meaning no return value.

    :param dformat_out: return value data format. Default is None.
    :type dformat_out: AttrDataFormat

    :param doc_out: return value documentation
    :type doc_out: str

    :param display_level: display level for the command (optional)
    :type display_level: DispLevel

    :param polling_period: polling period in milliseconds (optional)
    :type polling_period: int

    :param green_mode: DEPRECATED: green mode for command method. If True: run with green mode executor,
                       if False: run directly. See the green_mode parameter deprecation note below for more details.
    :type green_mode: bool

    :param fisallowed: is allowed method for command
    :type fisallowed: str or callable

    :param cmd_green_mode: green mode for command method. If True: run with green mode executor, if False: run directly
                           See the green_mode parameter deprecation note below for more details.
    :type cmd_green_mode: bool

    :param isallowed_green_mode: green mode for isallowed method. If True: run with green mode executor,
                                 if False: run directly.
                                 See the green_mode parameter deprecation note below for more details.
    :type isallowed_green_mode: bool

    .. versionadded:: 8.1.7
        added green_mode option

    .. versionadded:: 9.2.0
        added display_level and polling_period optional argument

    .. versionadded:: 9.4.0
        added fisallowed option

    .. versionadded:: 10.0.0
        added cmd_green_mode and isallowed_green_mode options

    .. versionchanged:: 10.0.0
        the way that the green_mode parameter is interpreted was changed
        to be consistent with the same parameter for attributes.
        Now it expects bool, which indicates, if methods should be run with executor
        (green_mode=True, default) or bypass it (green_mode=False)
        Before it was either green_mode=None - use executor or green_mode=GreenMode.Synchronous - bypass it.
        However, due python by default casts GreenMode.Synchronous (which is int value 0) to False bool,
        old code is automatically backward compatible.

    .. deprecated:: 10.0.0
         green_mode parameter is deprecated and may be removed in future.
         Use cmd_green_mode and isallowed_green_mode parameters instead.
         The new parameters match how attributes and pipes are defined, offer more flexibility, and are clearer.
         If you use both old green_mode, and new isallowed_green_mode and cmd_green_mode - the new ones take priority.

    """
    if f is None:
        return functools.partial(
            command,
            dtype_in=dtype_in,
            dformat_in=dformat_in,
            doc_in=doc_in,
            dtype_out=dtype_out,
            dformat_out=dformat_out,
            doc_out=doc_out,
            display_level=display_level,
            polling_period=polling_period,
            green_mode=green_mode,
            fisallowed=fisallowed,
            cmd_green_mode=cmd_green_mode,
            isallowed_green_mode=isallowed_green_mode,
        )
    name = f.__name__

    first_arg_type, return_type = __get_in_out_types_from_method_type_hints(f)

    if dtype_out is _DevVoid:
        if return_type is not None:
            dtype_out, dformat_out, _, _ = parse_type_hint(return_type, caller="command")
        else:
            dtype_out = None

    if dtype_in is _DevVoid:
        if first_arg_type is not None:
            dtype_in, dformat_in, _, _ = parse_type_hint(first_arg_type, caller="command")
        else:
            dtype_in = None

    dtype_in, format_in, _ = get_attribute_type_format(dtype_in, dformat_in, None)
    dtype_out, format_out, _ = get_attribute_type_format(dtype_out, dformat_out, None)

    if parse_docstring is not None and f.__doc__ is not None:
        try:
            parsed_doc = parse_docstring(f.__doc__)
            if doc_in == "" and len(parsed_doc.params) > 0:
                doc_in = (
                    f"{parsed_doc.params[0].arg_name} ({parsed_doc.params[0].type_name}):"
                    f" {parsed_doc.params[0].description}"
                )

            if doc_out == "" and parsed_doc.returns is not None:
                doc_out = f"returns ({parsed_doc.returns.type_name}): {parsed_doc.returns.description}"
        except Exception:
            pass

    if doc_in == "":
        doc_in = __build_command_doc_in(f, dtype_in)
    if doc_out == "":
        doc_out = __build_command_doc_out(dtype_out)

    din = [from_typeformat_to_type(dtype_in, format_in), doc_in]
    dout = [from_typeformat_to_type(dtype_out, format_out), doc_out]

    config_dict = {}
    if display_level is not None:
        config_dict["Display level"] = display_level
    if polling_period is not None:
        config_dict["Polling period"] = polling_period
    if fisallowed is not None:
        config_dict["Is allowed"] = fisallowed
    config_dict["Is allowed green_mode"] = isallowed_green_mode if isallowed_green_mode is not None else green_mode

    cmd_green_mode = cmd_green_mode if cmd_green_mode is not None else green_mode
    command_method = __get_wrapped_command_method(f, cmd_green_mode)
    command_method.__tango_command__ = name, [din, dout, config_dict]

    # try to create a minimalistic __doc__
    if command_method.__doc__ is None:
        try:
            command_method.__doc__ = __build_command_doc(name, doc_in, doc_out)
        except Exception:
            command_method.__doc__ = "TANGO command"

    return command_method


def __get_wrapped_command_method(cmd_method, cmd_green_mode):
    already_wrapped = hasattr(cmd_method, "__access_wrapped__")
    if already_wrapped:
        return cmd_method

    if cmd_green_mode:

        @functools.wraps(cmd_method)
        def wrapped_command_method(*args, **kwargs):
            return get_worker().execute(cmd_method, *args, **kwargs)

    else:
        wrapped_command_method = cmd_method

    if _force_tracing:
        wrapped_command_method = _forcefully_traced_method(wrapped_command_method)
    if wrapped_command_method is not cmd_method:
        wrapped_command_method.__access_wrapped__ = True
    return wrapped_command_method
