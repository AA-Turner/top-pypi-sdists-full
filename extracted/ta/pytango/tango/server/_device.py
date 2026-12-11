# SPDX-FileCopyrightText: All Contributors to the PyTango project
# SPDX-License-Identifier: LGPL-3.0-or-later

"""The :class:`Device` base class and its metaclass."""

from tango import AttrWriteType
from tango.device_server import LatestDeviceImpl

from ._attribute import attribute
from ._base_device import BaseDevice
from ._device_class import _init_tango_device_klass
from ._property import class_property, device_property


def is_tango_object(arg):
    """Return tango data if the argument is a tango object,
    False otherwise.
    """
    classes = attribute, device_property, class_property
    if isinstance(arg, classes):
        return arg
    try:
        return arg.__tango_command__
    except AttributeError:
        return False


def inheritance_patch(attrs):
    """Patch tango objects before they are processed by the metaclass."""
    for key, obj in attrs.items():
        if (
            isinstance(obj, attribute)
            and getattr(obj, "attr_write", None) == AttrWriteType.READ_WRITE
            and not getattr(obj, "fset", None)
        ):
            method_name = obj.write_method_name or "write_" + key
            obj.fset = attrs.get(method_name)


class DeviceMeta(type(LatestDeviceImpl)):
    """
    The :py:data:`metaclass` callable for :class:`Device`.

    This implementation of DeviceMeta makes device inheritance possible.
    """

    def __new__(metacls, name, bases, attrs):
        # Attribute dictionary
        dct = {}
        # Filter object from bases
        bases = tuple(base for base in bases if base is not object)
        # Set tango objects as attributes
        for base in reversed(bases):
            for key, value in base.__dict__.items():
                if is_tango_object(value):
                    dct[key] = value
        # Inheritance patch
        inheritance_patch(attrs)
        # Update attribute dictionary
        dct.update(attrs)
        # Create device class
        cls = type(LatestDeviceImpl).__new__(metacls, name, bases, dct)
        # Initialize device class, under the name declared in this class body, if any
        _init_tango_device_klass(cls, dct, tango_class_name=attrs.get("TangoClassName"))
        # Return device class
        return cls


class Device(BaseDevice, metaclass=DeviceMeta):
    """
    Device class for the high-level API.

    All device-specific classes should inherit from this class.
    """
