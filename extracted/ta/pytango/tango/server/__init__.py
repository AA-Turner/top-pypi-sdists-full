# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later

"""Server helper classes for writing Tango device servers."""

# This module is a re-export facade: every import below exists to keep a name
# reachable as tango.server.<name>, so none of them is used here.
# ruff: noqa: F401

from tango.device_server import LatestDeviceImpl

from ._attribute import attribute
from ._base_device import BaseDevice
from ._command import _DevVoid, command
from ._device import Device, DeviceMeta, inheritance_patch, is_tango_object
from ._device_class import API_VERSION, _DeviceClass, _init_tango_device_klass
from ._property import _BaseProperty, class_property, device_property
from ._run import (
    __to_callback,
    _add_classes,
    _get_class_green_mode,
    _to_classes,
    run,
    server_run,
)
from ._type_hints import from_typeformat_to_type

__all__ = (
    "Device",
    "DeviceMeta",
    "LatestDeviceImpl",
    "Server",
    "attribute",
    "class_property",
    "command",
    "device_property",
    "run",
    "server_run",
)

# Avoid circular imports
from tango.tango_object import Server

# isort: split
# Re-exports kept for historical reasons: tango.server used to be a single
# module and these names were reachable through it. To be removed in 11.
from tango import (
    AttrDataFormat,
    AttrWriteType,
    CmdArgType,
    DevFailed,
    DevState,
    GreenMode,
    SerialModel,
)
from tango._internal.attribute_access import associate_device_attributes
from tango.asyncio_executor import AsyncioExecutor
from tango.attr_data import AttrData
from tango.constants import TELEMETRY_SUPPORTED, StatusNotSet
from tango.device_class import DeviceClass
from tango.device_server import get_worker, run_in_executor, set_worker
from tango.globals import cleanup_classes
from tango.green import get_executor, get_green_mode
from tango.pyutil import Util
from tango.telemetry import get_telemetry_tracer_provider_factory
from tango.utils import (
    get_attribute_type_format,
    get_tango_type_format,
    is_non_str_seq,
    is_pure_str,
    is_seq,
    parse_type_hint,
    scalar_to_array_type,
    set_complex_value,
)
